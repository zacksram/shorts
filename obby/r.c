// small box renderer: z-buffer, shadow map, 2x supersampling
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#define SM 2048
typedef struct{float x,y,z;}V;
static V v(float a,float b,float c){V r={a,b,c};return r;}
static V sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);} static V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
static V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);} static float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static V cr(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);} static V nrm(V a){return mul(a,1/sqrtf(dot(a,a)));}
static float h2(int a,int b){unsigned n=a*374761393u+b*668265263u;n=(n^(n>>13))*1274126177u;return ((n^(n>>16))&0xffff)/65535.f;}
static float cl(float a){return a<0?0:a>1?1:a;} static float mx(float a,float b,float t){return a+(b-a)*t;}
// box: cx cy cz hx hy hz yaw pitch r g b emis pattern
// env: skyTop3 skyBot3 lava3 lavaHot3 sunDir3 amb stars disc(dx,dy,dz,rad,r,g,b) lavaY fog
void render(unsigned char*out,int W,int H,const float*B,int n,const float*cam,const float*E,float T){
 int w=W*2,h=H*2; static float*zb=0,*fb=0,*sm=0; static int cap=0;
 if(cap<w*h){free(zb);free(fb);zb=malloc(4L*w*h);fb=malloc(12L*w*h);cap=w*h;} if(!sm)sm=malloc(4L*SM*SM);
 V eye=v(cam[0],cam[1],cam[2]),tg=v(cam[3],cam[4],cam[5]);float f=cam[6]*w;
 V F=nrm(sub(tg,eye)),R=nrm(cr(v(0,1,0),F)),U=cr(F,R);
 V S=nrm(v(E[12],E[13],E[14])),SR=nrm(cr(v(0,1,0),S)),SU=cr(S,SR); float amb=E[15],stars=E[16],ly=E[24],fog=E[25];
 V D=nrm(v(E[17],E[18],E[19])); float ss=SM/36.f; V sc=v(0,0,tg.z+4);
 for(int i=0;i<SM*SM;i++)sm[i]=-1e9;
 static const int FA[6][4]={{0,1,3,2},{4,6,7,5},{0,4,5,1},{2,3,7,6},{0,2,6,4},{1,5,7,3}};
 int nt=n*12; typedef struct{V p[3];V N;float uv[6];float hu,hv;int b,top;}Tr; Tr*tr=malloc(sizeof(Tr)*nt);int k=0;
 for(int i=0;i<n;i++){const float*b=B+i*13;V c[8];float cy=cosf(b[6]),sy=sinf(b[6]),cp=cosf(b[7]),sp=sinf(b[7]);
  for(int j=0;j<8;j++){float x=(j&1?1:-1)*b[3],y=(j&2?1:-1)*b[4],z=(j&4?1:-1)*b[5];float y2=y*cp-z*sp,z2=y*sp+z*cp;
   c[j]=v(b[0]+x*cy+z2*sy,b[1]+y2,b[2]-x*sy+z2*cy);}
  V ctr=v(b[0],b[1],b[2]);
  for(int q=0;q<6;q++){const int*a=FA[q];V N=nrm(cr(sub(c[a[1]],c[a[0]]),sub(c[a[3]],c[a[0]])));V m=mul(add(c[a[0]],c[a[2]]),.5f);if(dot(N,sub(m,ctr))<0)N=mul(N,-1);
   float hu=.5f*sqrtf(dot(sub(c[a[1]],c[a[0]]),sub(c[a[1]],c[a[0]]))),hv=.5f*sqrtf(dot(sub(c[a[3]],c[a[0]]),sub(c[a[3]],c[a[0]])));
   int id[2][3]={{0,1,2},{0,2,3}};float uu[4]={-1,1,1,-1},vv[4]={-1,-1,1,1};
   for(int t=0;t<2;t++){Tr*r=&tr[k++];for(int e=0;e<3;e++){r->p[e]=c[a[id[t][e]]];r->uv[e*2]=uu[id[t][e]]*hu;r->uv[e*2+1]=vv[id[t][e]]*hv;}r->N=N;r->hu=hu;r->hv=hv;r->b=i;r->top=(q==3);}}}
 for(int i=0;i<k;i++){float X[3],Y[3],Z[3];for(int e=0;e<3;e++){V d=sub(tr[i].p[e],sc);X[e]=dot(d,SR)*ss+SM/2;Y[e]=dot(d,SU)*ss+SM/2;Z[e]=dot(d,S);}
  float A=(X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]);if(fabsf(A)<1e-6)continue;
  int x0=fmaxf(0,fminf(X[0],fminf(X[1],X[2]))),x1=fminf(SM-1,fmaxf(X[0],fmaxf(X[1],X[2]))+1),y0=fmaxf(0,fminf(Y[0],fminf(Y[1],Y[2]))),y1=fminf(SM-1,fmaxf(Y[0],fmaxf(Y[1],Y[2]))+1);
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float a=((X[1]-x)*(Y[2]-y)-(X[2]-x)*(Y[1]-y))/A,b=((X[2]-x)*(Y[0]-y)-(X[0]-x)*(Y[2]-y))/A,c=1-a-b;if(a<0||b<0||c<0)continue;float z=a*Z[0]+b*Z[1]+c*Z[2];if(z>sm[y*SM+x])sm[y*SM+x]=z;}}
 #define SHD(P,o) ({V d_=sub(P,sc);float x_=dot(d_,SR)*ss+SM/2,y_=dot(d_,SU)*ss+SM/2,z_=dot(d_,S)+o;float s_=0;for(int a_=-1;a_<2;a_++)for(int b_=-1;b_<2;b_++){int X_=x_+a_*.9f,Y_=y_+b_*.9f;s_+=(X_<0||Y_<0||X_>=SM||Y_>=SM||sm[Y_*SM+X_]<z_)?1:0;}s_/9;})
 {int k0=k;Tr*nw=malloc(sizeof(Tr)*(k*2+2));int m=0;const float NP=.12f; // near-plane clip
 for(int i=0;i<k0;i++){Tr*r=&tr[i];float Z[3];int c_=0;for(int e=0;e<3;e++){Z[e]=dot(sub(r->p[e],eye),F);c_+=Z[e]>=NP;}
  if(!c_)continue;if(c_==3){nw[m++]=*r;continue;}
  V p[4];float q[4][2];int l=0;for(int e=0;e<3;e++){int g=(e+1)%3;if(Z[e]>=NP){p[l]=r->p[e];q[l][0]=r->uv[e*2];q[l][1]=r->uv[e*2+1];l++;}
   if((Z[e]>=NP)!=(Z[g]>=NP)){float t=(NP-Z[e])/(Z[g]-Z[e]);p[l]=add(r->p[e],mul(sub(r->p[g],r->p[e]),t));for(int j=0;j<2;j++)q[l][j]=mx(r->uv[e*2+j],r->uv[g*2+j],t);l++;}}
  for(int j=1;j+1<l;j++){Tr n_=*r;int id[3]={0,j,j+1};for(int e=0;e<3;e++){n_.p[e]=p[id[e]];n_.uv[e*2]=q[id[e]][0];n_.uv[e*2+1]=q[id[e]][1];}nw[m++]=n_;}}
 free(tr);tr=nw;k=m;}
 #pragma omp parallel for schedule(dynamic,32)
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){V d=nrm(add(F,add(mul(R,(x-w/2)/f),mul(U,-(y-h/2)/f))));float*o=fb+3*(y*w+x);
  float t=(d.y<-.001f)?(ly-eye.y)/d.y:1e9;float up=cl(d.y*1.7f+.12f);float s[3];for(int c=0;c<3;c++)s[c]=mx(E[3+c],E[c],up);
  if(stars>0&&d.y>-.05){int a=floorf(atan2f(d.x,d.z)*110),b=floorf(d.y*110);float r=h2(a,b);if(r>.988f){float fx=atan2f(d.x,d.z)*110-a-.5f,fy=d.y*110-b-.5f;float g=cl(1-(fx*fx+fy*fy)*14)*stars*(r-.985f)*66;for(int c=0;c<3;c++)s[c]+=g;}}
  float dd=dot(d,D),cr_=cosf(E[20]);if(dd>cr_)for(int c=0;c<3;c++)s[c]=E[21+c];else{float g=expf(-(cr_-dd)*22)*.35f;for(int c=0;c<3;c++)s[c]+=g*E[21+c];}
  if(t<400){V P=add(eye,mul(d,t));float cs=.8f;int a=floorf(P.x/cs),b=floorf(P.z/cs);float r=.5f+.5f*sinf(T*2.1f+h2(a,b)*6.28f+.35f*a);float fx=P.x/cs-a,fz=P.z/cs-b;float e=fminf(fminf(fx,1-fx),fminf(fz,1-fz));r=r*r*.85f+(e<.05f?.18f:0);
   float sh=.72f+.28f*SHD(P,.05f),fo=1-expf(-t*fog);for(int c=0;c<3;c++)o[c]=mx(mx(E[6+c],E[9+c],cl(r))*sh,s[c],fo);zb[y*w+x]=t*dot(d,F);}
  else{o[0]=s[0];o[1]=s[1];o[2]=s[2];zb[y*w+x]=1e8;}}
 #pragma omp parallel for schedule(static,1)
 for(int band=0;band<64;band++){int by0=h*band/64,by1=h*(band+1)/64;
 for(int i=0;i<k;i++){Tr*r=&tr[i];if(dot(r->N,sub(eye,r->p[0]))<=0)continue;float X[3],Y[3],Z[3];int bad=0;for(int e=0;e<3;e++){V d=sub(r->p[e],eye);Z[e]=dot(d,F);if(Z[e]<.05f){bad=1;break;}X[e]=w/2+f*dot(d,R)/Z[e];Y[e]=h/2-f*dot(d,U)/Z[e];}if(bad)continue;
  int y0=fmaxf(by0,floorf(fminf(Y[0],fminf(Y[1],Y[2])))),y1=fminf(by1-1,fmaxf(Y[0],fmaxf(Y[1],Y[2])));if(y0>y1)continue;int x0=fmaxf(0,fminf(X[0],fminf(X[1],X[2]))),x1=fminf(w-1,fmaxf(X[0],fmaxf(X[1],X[2])));
  float A=(X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]);if(fabsf(A)<1e-6)continue;const float*b=B+r->b*13;float nl=fmaxf(0,dot(r->N,S));float hemi=.75f+.25f*r->N.y;
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float a=((X[1]-x)*(Y[2]-y)-(X[2]-x)*(Y[1]-y))/A,q=((X[2]-x)*(Y[0]-y)-(X[0]-x)*(Y[2]-y))/A,c=1-a-q;if(a<0||q<0||c<0)continue;
   float iz=a/Z[0]+q/Z[1]+c/Z[2],z=1/iz;float*zz=&zb[y*w+x];if(z>=*zz)continue;*zz=z;a*=z/Z[0];q*=z/Z[1];c*=z/Z[2];
   V P=add(add(mul(r->p[0],a),mul(r->p[1],q)),mul(r->p[2],c));float u=a*r->uv[0]+q*r->uv[2]+c*r->uv[4],vv=a*r->uv[1]+q*r->uv[3]+c*r->uv[5];
   float ed=fminf(r->hu-fabsf(u),r->hv-fabsf(vv));float L=1;if(b[11]<.5f){L=amb*hemi;if(nl>0)L+=(1.12f-amb)*nl*SHD(P,.05f);}
   if(b[12]>.5f){if(ed<.05f)L*=1.16f;else if(r->top&&(((int)floorf(P.x/.6f)+(int)floorf(P.z/.6f))&1))L*=.93f;if(!r->top&&P.y<ly+1.4f)L*=1;}
   else if(ed<.014f)L*=1.12f;
   float bg=b[11]<.5f?cl((ly+1.7f-P.y)/1.7f)*.55f:0;float dist=z,fo=1-expf(-dist*fog);float*o=fb+3*(y*w+x);
   for(int e=0;e<3;e++)o[e]=mx(b[8+e]*L+bg*E[9+e]*.6f,E[3+e],fo);}}}
 free(tr);
 #pragma omp parallel for
 for(int y=0;y<H;y++)for(int x=0;x<W;x++)for(int c=0;c<3;c++){float s=0;for(int j=0;j<2;j++)for(int i=0;i<2;i++){float q=fb[3*((y*2+j)*w+x*2+i)+c];s+=q>1?1:q<0?0:q;}out[4*(y*W+x)+2-c]=(unsigned char)(s*63.75f+.5f);}
}

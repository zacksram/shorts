// small ray tracer: spheres, shells, discs, rings, boxes. 1 ray/pixel, then 4 more on edges.
#include <math.h>
#include <stdlib.h>
#include <omp.h>
typedef struct{float x,y,z;}V;
static inline V v(float a,float b,float c){V r={a,b,c};return r;}
static inline V sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);} static inline V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
static inline V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);} static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V cr(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);} static inline V nrm(V a){return mul(a,1/sqrtf(dot(a,a)));}
static inline float cl(float a){return a<0?0:a>1?1:a;} static inline V mixv(V a,V b,float t){return add(mul(a,1-t),mul(b,t));}
// object, 25 floats: type(0 box,1 sphere,2 tube) c3 A3 B3 C3 dims3 colA3 colB3 pattern alpha gloss
#define NF 25
typedef struct{int ty;V c,A,B,C,d,ca,cb;int pat;float al,gl,R;}O;
static O ob[600];static int N;
typedef struct{float t;V n,p;int i;}Hit; // n,p local
static int isect(const O*o,V ro,V rd,float tm,float*T,V*n,V*pl){
 V q=sub(ro,o->c);float qb=dot(q,rd),qc=dot(q,q)-o->R*o->R,rr=dot(rd,rd);if(qb*qb-rr*qc<0)return 0;if(qc>0&&qb>0)return 0;
 if(o->ty==1){float r=o->d.x,ds=qb*qb-(dot(q,q)-r*r);if(ds<0)return 0;ds=sqrtf(ds);float t=-qb-ds;if(t<tm)t=-qb+ds;if(t<tm)return 0;
  V p=add(q,mul(rd,t));*pl=v(dot(p,o->A)/r,dot(p,o->B)/r,dot(p,o->C)/r);*n=*pl;*T=t;return 1;}
 V a=v(dot(q,o->A),dot(q,o->B),dot(q,o->C)),b=v(dot(rd,o->A),dot(rd,o->B),dot(rd,o->C));
 if(o->ty==0){float t0=-1e9,t1=1e9;V n0=v(0,0,0),n1=n0;float A[3]={a.x,a.y,a.z},B[3]={b.x,b.y,b.z},D[3]={o->d.x,o->d.y,o->d.z};
  for(int k=0;k<3;k++){if(fabsf(B[k])<1e-7f){if(fabsf(A[k])>D[k])return 0;continue;}float u=(-D[k]-A[k])/B[k],w=(D[k]-A[k])/B[k],s=-1;if(u>w){float z=u;u=w;w=z;s=1;}
   V m=v(k==0?s:0,k==1?s:0,k==2?s:0);if(u>t0){t0=u;n0=m;}if(w<t1){t1=w;n1=mul(m,-1);}}
  if(t0>t1)return 0;float t=t0;*n=n0;if(t<tm){t=t1;*n=n1;}if(t<tm)return 0;*T=t;*pl=add(a,mul(b,t));return 1;}
 // tube along x: outer r d.x, inner d.y, half width d.z
 float best=1e9,ro_=o->d.x,ri=o->d.y,h=o->d.z,aa=b.y*b.y+b.z*b.z,bb=a.y*b.y+a.z*b.z,cc=a.y*a.y+a.z*a.z;
 for(int k=0;k<2;k++){float r=k?ri:ro_;if(r<=0)continue;float ds=bb*bb-aa*(cc-r*r);if(ds<0||aa<1e-9f)continue;ds=sqrtf(ds);for(int s=-1;s<2;s+=2){float t=(-bb+s*ds)/aa;if(t<tm||t>=best)continue;V p=add(a,mul(b,t));if(fabsf(p.x)>h)continue;best=t;*pl=p;*n=mul(v(0,p.y/r,p.z/r),k?-1:1);}}
 if(fabsf(b.x)>1e-7f)for(int s=-1;s<2;s+=2){float t=(s*h-a.x)/b.x;if(t<tm||t>=best)continue;V p=add(a,mul(b,t));float r2=p.y*p.y+p.z*p.z;if(r2>ro_*ro_||r2<ri*ri)continue;best=t;*pl=p;*n=v(s,0,0);}
 if(best>1e8)return 0;*T=best;return 1;}
static V S,sT,sB,gA,gB,sc;static float gy,fog,stars,amb;
static float shadow(V P){float L=1;for(int i=0;i<N&&L>.05f;i++){float t;V n,p;if(isect(&ob[i],P,S,.004f,&t,&n,&p)){float a=ob[i].al;if(a<1&&ob[i].pat==3&&(fabsf(p.x)<.13f||fabsf(p.y)<.13f))a=1;L*=1-a*.95f;}}return L;}
static float h2(int a,int b){unsigned n=a*374761393u+b*668265263u;n=(n^(n>>13))*1274126177u;return ((n^(n>>16))&0xffff)/65535.f;}
static V sky(V d){float u=cl(d.y*1.9f+.05f);V c=mixv(sB,sT,sqrtf(u));float g=dot(d,S);if(g>0)c=add(c,mul(sc,powf(g,40)*.35f));
 if(stars>0&&d.y>0){float X=atan2f(d.x,d.z)*80,Y=d.y*80;int a=floorf(X),b=floorf(Y);if(h2(a,b)>.965f){float x=X-a-.5f,y=Y-b-.5f;c=add(c,mul(v(1,1,1),cl(1-(x*x+y*y)*16)*stars));}}return c;}
static V albedo(const O*o,V p,V n,float*al){*al=o->al;V a=o->ca,b=o->cb;const float P=3.14159265f;
 switch(o->pat){
 case 1:{float g=atan2f(p.z,p.y)/P*3+12;if(fabsf(p.x)>.88f)return v(1,1,1);return ((int)g&1)?a:b;} // beach ball
 case 2:{if(fabsf(n.x)>.5f){float r=sqrtf(p.y*p.y+p.z*p.z)/o->d.x;if(r<.2f)return v(1,1,1);if(r>.88f&&o->d.y<=0)return b;float g=atan2f(p.z,p.y)/P*3+12;return((int)g&1)?a:b;}float g=atan2f(p.z,p.y)/P*6+24;return((int)g&1)?a:b;}
 case 3:if(fabsf(p.x)<.13f||fabsf(p.y)<.13f){*al=1;return a;}return b; // clear shell with two bands
 case 4:{int g=(int)floorf(p.x/.25f+100)+(int)floorf(p.z/.25f+100);return(g&1)?a:b;} // checker
 case 5:{float e=fminf(fminf(o->d.x-fabsf(p.x)+(fabsf(n.x)>.5f?9:0),o->d.y-fabsf(p.y)+(fabsf(n.y)>.5f?9:0)),o->d.z-fabsf(p.z)+(fabsf(n.z)>.5f?9:0));if(e<.03f){*al=.95f;return b;}return a;} // ice
 case 6:{float m=p.z-floorf(p.z);return m<.05f?b:a;} // lane with metre marks
 }return a;}
static V trace(V ro,V rd,const int*ls,int nl,int*id){
 V col=v(0,0,0);float tr=1,tm=.02f;*id=-1;
 for(int lay=0;lay<7&&tr>.03f;lay++){float bt=1e9;int bi=-1;V bn,bp;for(int j=0;j<nl;j++){float t;V n,p;if(isect(&ob[ls[j]],ro,rd,tm,&t,&n,&p)&&t<bt){bt=t;bi=ls[j];bn=n;bp=p;}}
  float tg=rd.y<-1e-4f?(gy-ro.y)/rd.y:1e9;V k=sky(rd);
  if(tg<bt&&tg<300&&tg>tm){V P=add(ro,mul(rd,tg));int q=((int)floorf(P.x/1.5f)+(int)floorf(P.z/1.5f))&1;V c=q?gA:gB;float s=P.x*P.x+P.z*P.z<900?shadow(P):1;c=mul(c,amb+(1.05f-amb)*S.y*s);
   col=add(col,mul(mixv(c,k,1-expf(-tg*fog)),tr));if(!lay)*id=1000+q+(s<.5f)*2;return col;}
  if(bi<0){col=add(col,mul(k,tr));return col;}
  const O*o=&ob[bi];if(!lay)*id=bi;float al;V a=albedo(o,bp,bn,&al);V n=add(add(mul(o->A,bn.x),mul(o->B,bn.y)),mul(o->C,bn.z));if(dot(n,rd)>0)n=mul(n,-1);
  V P=add(ro,mul(rd,bt));float nd=dot(n,S),sh=nd>0?shadow(add(P,mul(n,.004f))):0;float L=amb*(.8f+.2f*n.y)+(1.1f-amb)*(nd>0?nd:0)*sh;V c=mul(a,L);
  V h=nrm(sub(S,rd));float sp=powf(cl(dot(n,h)),70)*o->gl*(sh>.3f);float fr=powf(1-cl(-dot(n,rd)),3)*o->gl;c=add(mixv(c,k,fr*.45f),v(sp,sp,sp));if(al<1)al=cl(al+fr*.5f+sp);
  c=mixv(c,k,1-expf(-bt*fog));col=add(col,mul(c,tr*al));tr*=1-al;tm=bt+.0015f;}
 return col;}
void render(unsigned char*out,int W,int H,const float*B,int n,const float*cam,const float*E){
 N=n;for(int i=0;i<n;i++){const float*b=B+i*NF;O*o=&ob[i];o->ty=b[0];o->c=v(b[1],b[2],b[3]);o->A=v(b[4],b[5],b[6]);o->B=v(b[7],b[8],b[9]);o->C=v(b[10],b[11],b[12]);o->d=v(b[13],b[14],b[15]);o->ca=v(b[16],b[17],b[18]);o->cb=v(b[19],b[20],b[21]);o->pat=b[22];o->al=b[23];o->gl=b[24];
  o->R=1.001f*(o->ty==0?sqrtf(dot(o->d,o->d)):o->ty==1?o->d.x:sqrtf(o->d.x*o->d.x+o->d.z*o->d.z));}
 sT=v(E[0],E[1],E[2]);sB=v(E[3],E[4],E[5]);gA=v(E[6],E[7],E[8]);gB=v(E[9],E[10],E[11]);S=nrm(v(E[12],E[13],E[14]));sc=v(E[15],E[16],E[17]);gy=E[18];fog=E[19];stars=E[20];amb=E[21];
 V eye=v(cam[0],cam[1],cam[2]);V F=nrm(sub(v(cam[3],cam[4],cam[5]),eye)),R=nrm(cr(v(0,1,0),F)),U=cr(F,R);float f=cam[6]*W;
 static V*fb=0;static int*ib=0;if(!fb){fb=malloc(sizeof(V)*W*H);ib=malloc(4*W*H);}
 const int TS=24;int tx=(W+TS-1)/TS,ty=(H+TS-1)/TS;
 #define RAY(X,Y) nrm(add(F,add(mul(R,((X)-W/2)/f),mul(U,-((Y)-H/2)/f))))
 for(int pass=0;pass<2;pass++){
 #pragma omp parallel for schedule(dynamic,4)
 for(int tt=0;tt<tx*ty;tt++){int x0=tt%tx*TS,y0=tt/tx*TS;int ls[600],nl=0;V c=RAY(x0+TS/2.f,y0+TS/2.f);float hal=TS*.75f/f;
  for(int i=0;i<N;i++){V q=sub(ob[i].c,eye);float D=sqrtf(dot(q,q)),r=ob[i].R;if(D<=r){ls[nl++]=i;continue;}float an=acosf(fmaxf(-1,fminf(1,dot(q,c)/D)));if(an<asinf(r/D)+hal)ls[nl++]=i;}
  for(int y=y0;y<y0+TS&&y<H;y++)for(int x=x0;x<x0+TS&&x<W;x++){int k=y*W+x;
   if(!pass){fb[k]=trace(eye,RAY(x+.5f,y+.5f),ls,nl,&ib[k]);continue;}
   int e=0;for(int j=0;j<4&&!e;j++){int X=x+(j==0)-(j==1),Y=y+(j==2)-(j==3);if(X<0||Y<0||X>=W||Y>=H)continue;int q=Y*W+X;V d=sub(fb[q],fb[k]);e=ib[q]!=ib[k]||fabsf(d.x)+fabsf(d.y)+fabsf(d.z)>.09f;}
   V s=fb[k];if(e){int d;s=v(0,0,0);static const float J[5][2]={{.1,.3},{.7,.1},{.9,.7},{.3,.9},{.5,.5}};for(int j=0;j<5;j++){V z=trace(eye,RAY(x+J[j][0],y+J[j][1]),ls,nl,&d);s=add(s,v(cl(z.x),cl(z.y),cl(z.z)));}s=mul(s,.2f);}
   unsigned char*o=out+4*k;o[2]=cl(s.x)*255+.5f;o[1]=cl(s.y)*255+.5f;o[0]=cl(s.z)*255+.5f;}}}
}

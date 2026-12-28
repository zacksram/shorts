import json,math,sys,subprocess,ctypes,random,os
import numpy as np, cairocffi as cairo, soundfile as sf
W,H,FPS=1080,1920,30
lib=ctypes.CDLL("./rt.so");fp=ctypes.POINTER(ctypes.c_float)
c=lambda h:[int(h[i:i+2],16)/255 for i in (0,2,4)]
G=9.81;TH=math.radians(10);LEN=8.0;R=.35;KN=8.3;FLOOR=.45
OFF=R*math.tan(TH/2)
# k = I/(m r^2); None-friction block slides (k=0)
RC={"ball":dict(n="SOLID BALL",k=2/5,col="ff4f6d",b="ffd23f"),
"heavy":dict(n="10x HEAVIER",k=2/5,col="5b3df5",b="ff9f1c"),
"hollow":dict(n="HOLLOW BALL",k=2/3,col="12c2b0",b="b9fff5"),
"disc":dict(n="SOLID DISC",k=1/2,col="8a4bff",b="ffb3f0"),
"ring":dict(n="THIN RING",k=1.0,col="ff8a1f",b="fff1c9"),
"ice":dict(n="MAGIC ICE",k=0.0,col="8fdcff",b="ffffff")}
acc=lambda k:G*math.sin(TH)/(1+RC[k]["k"])
tfin=lambda k:math.sqrt(2*LEN/acc(k))
def spos(k,t):
    if t<=0:return 0.
    a=acc(k);se=KN-OFF;te=math.sqrt(2*se/a)
    return .5*a*t*t if t<te else se+a*te*(t-te)
V_=json.load(open("v.json"))
# timeline
st={};seg=[];t=0.0
def say(k,at):st[k]=at;return at+V_[k][1]
e=say("hook",.1);seg.append(("hook",0,e+.18));t=e+.18
RD={"r1":(["ball","hollow"],.1,"ball"),"r2":(["disc","ring"],.1,"disc"),"r3":(["ball","heavy"],.1,None),"r4":(["ring","hollow","ice","ball","disc"],.9,"ice")}
def rnd(r):
    global t
    ks,t0,w=RD[r];ea=say(r+"a",t+.08);f=min(tfin(k) for k in ks)
    eb=say(r+"b",max(ea+.12,t+t0+f+.06));end=max(eb+.15,t+t0+max(tfin(k) for k in ks)+.5);seg.append((r,t,end));t=end
rnd("r1");rnd("r2");e=say("why",t+.08);seg.append(("why",t,e+.18));t=e+.18;rnd("r3");rnd("r4")
e=say("end",t+.08);DUR=round((e+.12)*FPS)/FPS;seg.append(("end",t,DUR))
P={ # sky top, sky bot, grass a/b, sun, laneA, laneB, rail, stars, amb
"hook":dict(t="ff7aa8",b="ffe3b8",g="7bd66b",h="6ccb62",la="fff6ea",lb="ffd9e4",r="ff5d8f",st=0,am=.55,sun=(-.5,.8,-.45)),
"r1":dict(t="3fc7c9",b="e6fff2",g="8fdc6a",h="80d060",la="ffffff",lb="d5f5ef",r="ff7a59",st=0,am=.55,sun=(.5,.85,-.4)),
"r2":dict(t="ff9a5a",b="ffe9c4",g="f0b35c",h="e6a650",la="fff3dc",lb="ffe0b5",r="7a4be0",st=0,am=.55,sun=(-.6,.75,-.35)),
"why":dict(t="8a7bff",b="f3dcff",g="b79bf0",h="aa8ee8",la="ffffff",lb="eadfff",r="ff5da2",st=0,am=.6,sun=(.45,.9,-.15)),
"r3":dict(t="1a1650",b="6a3fa0",g="2f6f7a",h="2a646f",la="d9d4ff",lb="b9b0f0",r="00d5c4",st=1,am=.5,sun=(-.45,.85,-.4)),
"r4":dict(t="2f8bff",b="d6f1ff",g="74d36a",h="66c65f",la="fffbe8",lb="ffeeb0",r="ff4f6d",st=0,am=.55,sun=(.55,.85,-.45))}
P["end"]=P["hook"]
Dv=np.array([0,-math.sin(TH),-math.cos(TH)]);Nv=np.array([0,math.cos(TH),-math.sin(TH)]);Xv=np.array([1.,0,0])
KP=np.array([0,FLOOR,0]) # knee, z=0
def path(s,h):
    """point at downhill distance s, height h above the track, with frame (D,N)"""
    if s<KN-h*math.tan(TH/2)+1e-9:return KP+Dv*(s-KN)+Nv*h,Dv,Nv
    return KP+np.array([0,h,-(s-KN)]),np.array([0,0,-1.]),np.array([0,1.,0])
I3=(np.array([1.,0,0]),np.array([0,1.,0]),np.array([0,0,1.]))
def ob(o,ty,p,M,d,a,b=None,pat=0,al=1,gl=.15):o.append([ty,*p,*M[0],*M[1],*M[2],*d,*c(a),*c(b or a),pat,al,gl])
def roller(o,k,x,s):
    r=RC[k]
    if k=="ice":
        p,D,N=path(s,.3);ob(o,0,p+Xv*x,(Xv,N,D),(.3,.3,.3),r["col"],r["b"],5,.62,1);return p
    p,D,N=path(s,R);ph=s/R;B=math.cos(ph)*N+math.sin(ph)*D;C=-math.sin(ph)*N+math.cos(ph)*D;M=(Xv,B,C);q=p+Xv*x
    if k in("ball","heavy"):ob(o,1,q,M,(R,0,0),r["col"],r["b"],1,1,.8)
    if k=="hollow":ob(o,1,q,M,(R,0,0),r["col"],r["b"],3,.28,.9)
    if k=="disc":ob(o,2,q,M,(R,0,.13),r["col"],r["b"],2,1,.5)
    if k=="ring":ob(o,2,q,M,(R,.318,.13),r["col"],r["b"],2,1,.5)
    return p
LW=.95
def world(o,pal,n,gate,seed):
    w=n*LW/2
    for i in range(n):
        x=(i-(n-1)/2)*LW;m="la" if i%2==0 else "lb"
        p=KP+Dv*((-1.3-KN)/2)-Nv*.08;L=(KN+1.3)/2
        ob(o,0,p+Xv*x,(Xv,Nv,Dv),(LW/2,.08,L),pal[m],pal["r"],0)
        ob(o,0,KP+np.array([x,-.08,-10]),I3,(LW/2,.08,10),pal[m],pal["r"],0)
    for i in range(n+1):
        x=(i-n/2)*LW;e=i in(0,n);h=.13 if e else .05;q=.05 if e else .022
        ob(o,0,KP+Dv*((-1.3-KN)/2)+Nv*(h-.08)+Xv*x,(Xv,Nv,Dv),(q,h+.08,(KN+1.3)/2),pal["r"])
        ob(o,0,KP+np.array([x,h-.08,-10]),I3,(q,h+.08,10),pal["r"])
    for j in range(1,8): # metre lines
        ob(o,0,KP+Dv*(j-KN)+Nv*.002,(Xv,Nv,Dv),(w-.05,.004,.018),pal["r"])
    for j in range(1,18):ob(o,0,KP+np.array([0,.002,-j]),I3,(w-.05,.004,.018),pal['r'])
    ob(o,0,KP+Dv*(8-KN)+Nv*.003,(Xv,Nv,Dv),(w-.05,.005,.25),"15182a","ffffff",4) # finish checker
    ob(o,0,KP+Dv*(R+.06-KN)+Nv*(.2+gate*1.0),(Xv,Nv,Dv),(w,.08,.03),"ffd23f") if gate<1 else None
    for q in(-1,1):
        for s in(R+.06,8.0):
            p=KP+Dv*(s-KN)+Xv*q*(w+.12);ob(o,2,p+np.array([0,.45,0]),(I3[1],I3[0],I3[2]),(.055,0,.95),"ffffff");ob(o,1,p+np.array([0,1.45,0]),I3,(.12,0,0),pal["r"],gl=.6)
    for s in(-.9,1.8,4.5): # trestles
        p=KP+Dv*(s-KN);
        for q in(-1,1):ob(o,0,np.array([q*w*.85,p[1]/2-.08,p[2]]),I3,(.07,p[1]/2-.08,.07),pal["r"])
    r=random.Random(seed)
    for i in range(9): # round hills
        x=r.choice([-1,1])*r.uniform(9,30);z=r.uniform(22,48);ra=r.uniform(6,11);ob(o,1,(x,-ra*.55,z),I3,(ra,0,0),pal["h"],gl=0)
    for i in range(18): # lollipop trees
        q=-1 if i%2 else 1;x=q*(w+r.uniform(1.6,8));z=r.uniform(-1,22);h=r.uniform(.5,1.1);ra=r.uniform(.45,.85)
        ob(o,2,(x,h/2,z),(I3[1],I3[0],I3[2]),(.09,0,h/2),"8a5a3c");ob(o,1,(x,h+ra*.75,z),I3,(ra,0,0),r.choice([pal["r"],pal["g"],"ffd23f" if pal["st"]==0 else "8a6bff"]),gl=.25)
    for i in range(12):
        q=-1 if i%2 else 1;x=q*(w+r.uniform(3.4,9));z=r.uniform(-20,-2);h=r.uniform(.5,1.0);ra=r.uniform(.45,.8)
        ob(o,2,(x,h/2,z),(I3[1],I3[0],I3[2]),(.09,0,h/2),"8a5a3c");ob(o,1,(x,h+ra*.75,z),I3,(ra,0,0),pal["r"] if i%3 else pal["g"],gl=.25)
    if 0:
        for i in range(8):
            x,y,z=r.uniform(-30,30),r.uniform(13,22),r.uniform(40,60)
            for j in range(4):ob(o,1,(x+j*2.1,y+(.6 if j in(1,2) else 0),z),I3,(1.9 if j in(1,2) else 1.3,0,0),"ffffff",gl=0)
def draw(o,cam,pal):
    s=pal["sun"];env=[*c(pal["t"]),*c(pal["b"]),*c(pal["g"]),*c(pal["h"]),*s,1,.95,.8,0,.011,pal["st"],pal["am"]]
    b=np.array(o,np.float32);cm=np.array(cam,np.float32);en=np.array(env,np.float32);out=np.zeros((H,W,4),np.uint8)
    lib.render(out.ctypes.data_as(ctypes.c_void_p),W,H,b.ctypes.data_as(fp),len(b),cm.ctypes.data_as(fp),en.ctypes.data_as(fp));return out
def proj(cam,p):
    e=np.array(cam[:3]);F=np.array(cam[3:6])-e;F/=np.linalg.norm(F);Rr=np.cross([0,1,0],F);Rr/=np.linalg.norm(Rr);U=np.cross(F,Rr);d=np.array(p)-e;z=d@F
    return (W/2+cam[6]*W*(d@Rr)/z,H/2-cam[6]*W*(d@U)/z,z)
ez=lambda u:1-(1-min(1,max(0,u)))**3
sm=lambda u:(lambda q:q*q*(3-2*q))(min(1,max(0,u)))
FONT="Poppins"
def tw(x,s,size):x.select_font_face(FONT,0,1);x.set_font_size(size);return x.text_extents(s)[4]
def txt(x,s,cx,y,size,col="FFFFFF",ol=.16,al="c",a=1):
    w=tw(x,s,size);x.move_to(cx-(w/2 if al=="c" else w if al=="r" else 0),y)
    if ol>0:x.text_path(s);x.set_line_join(cairo.LINE_JOIN_ROUND);x.set_source_rgba(.07,.05,.16,a);x.set_line_width(size*ol*2);x.stroke_preserve()
    else:x.text_path(s)
    x.set_source_rgba(*c(col),a);x.fill()
def pill(x,X,Y,w,h,r,col,a):
    x.new_sub_path();x.arc(X+w-r,Y+r,r,-1.5708,0);x.arc(X+w-r,Y+h-r,r,0,1.5708);x.arc(X+r,Y+h-r,r,1.5708,3.1416);x.arc(X+r,Y+r,r,3.1416,4.7124);x.close_path();x.set_source_rgba(*c(col),a);x.fill()
caps=[]
for k,(s,d) in V_.items():
    ws=s.split();wt=[len(w)+2+(4 if w[-1] in".?!" else 2 if w[-1]=="," else 0) for w in ws];tot=sum(wt);q=st[k];cur=[]
    for i,(w,z) in enumerate(zip(ws,wt)):
        u=d*z/tot;cur.append((w,q,q+u));q+=u
        if len(cur)==3 or w[-1] in".,?!" or i==len(ws)-1:caps.append(cur);cur=[]
WIN={"r1":("SOLID WINS!","ff8ba0"),"r2":("DISC WINS!","d9b8ff"),"r3":("PERFECT TIE!","7dffb0"),"r4":("ICE WINS!","a8e8ff")}
HOOK=["ball","hollow","disc","ring"]
def frame(i):
    t=i/FPS;k,a,b=next(s for s in reversed(seg) if t>=s[1]-1e-6);lt=t-a;pal=P[k];o=[];tags=[];replay=False
    if k in("hook","end"):
        ks=HOOK;ht=t if k=="hook" else t-DUR # one continuous shot across the loop point
        rt=max(0,ht)*.6;world(o,pal,4,ez(ht/.35) if ht>0 else 0,3);S=[spos(q,rt) for q in ks]
        for j,q in enumerate(ks):
            bob=0;roller(o,q,(j-1.5)*LW,S[j])
        m=.5*(max(S)+min(S));tp,_,_=path(m+.1,.2);an=.42+ht*.035
        cam=(math.sin(an)*5.6,tp[1]+2.6+.1*max(S),tp[2]-math.cos(an)*(5.6+.35*max(S)),0,tp[1]+.1,tp[2]+.2,1.25)
    elif k=="why":
        ks=["ring","ball"];rt=lt*.6;world(o,pal,2,1,5);S=[spos(q,rt) for q in ks]
        X=[LW/2,-LW/2]
        for j,q in enumerate(ks):roller(o,q,X[j],S[j])
        m=.5*(S[0]+S[1])+.0;tp,_,_=path(m,.35);z=1+.17*(S[1]-S[0])
        cam=(3.6*z,tp[1]+1.35*z,tp[2]-1.5*z,0,tp[1]-.05,tp[2],1.15)
        for j,q in enumerate(ks):
            p,_,N=path(S[j],R);tags.append((q,p+np.array([X[j],R+.12,0]),1))
    else:
        ks,t0,w=RD[k];rt=lt-t0;n=len(ks);world(o,pal,n,ez(rt/.3) if rt>0 else 0,{"r1":11,"r2":12,"r3":13,"r4":14}[k]);S=[spos(q,rt) for q in ks]
        for j,q in enumerate(ks):
            p=roller(o,q,(j-(n-1)/2)*LW,S[j])
            if n==2:tags.append((q,p+np.array([(j-.5)*LW,R+.16,0]),1))
        # camera is a pure function of the ideal race, so it is smooth; it stops at the finish line
        cs=lambda s:7.9-math.log1p(math.exp((7.9-s)*3))/3 if s<14 else 7.9
        A=cs(max(S));B=cs(min(S));m=.5*A+.5*B+math.log1p(math.exp(min(60,(min(S)-8.6)*3)))/3;tp,_,_=path(m,.2);z={2:1.,5:1.55}[n]*(1+.075*(A-B))
        q={"r1":1,"r2":-1,"r3":1,"r4":-1}[k];side={"r1":2.3,"r2":2.9,"r3":1.6,"r4":1.9}[k]
        cam=(q*side*z,tp[1]+2.75*z,tp[2]-4.7*z,0,tp[1]+(.1 if n==2 else -.1),tp[2]+.15,1.25)
        if k=="r4" and rt>4.55: # slow-motion replay following the winner
            o=[];rr=1.35+(rt-4.55)*.6;world(o,pal,n,1,14)
            for j,q in enumerate(ks):roller(o,q,(j-(n-1)/2)*LW,spos(q,rr))
            tp,_,_=path(spos("ice",rr)-.35,.3);cam=(2.6,tp[1]+1.7,tp[2]-4.3,.1,tp[1]+.15,tp[2],1.2);replay=True
    img=draw(o,cam,pal);sfc=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H,img.reshape(-1).data,W*4);x=cairo.Context(sfc)
    txt(x,"SAME SIZE, SAME HILL",540,235,80);txt(x,"WHO WINS?",540,340,100,"FFE14D")
    for q,p,al in tags:
        X,Y,z=proj(cam,p)
        if z<1.6 or Y>1290 or X<30 or X>W-30:continue
        s=RC[q]["n"] if k!="r3" else ("NORMAL" if q=="ball" else "10x HEAVIER");sz=34;w_=tw(x,s,sz);X=min(W-40-w_/2-18,max(40+w_/2+18,X));
        pill(x,X-w_/2-18,Y-62,w_+36,52,20,"120C28",.8);txt(x,s,X,Y-24,sz,"FFFFFF",0)
    if k in RD:
        ks,t0,w=RD[k];rt=lt-t0;p=ez(lt/.3);n=len(ks);x.save();x.translate(50-(1-p)*600,400);h=74+n*52
        pill(x,0,0,470,h,28,"120C28",.8);txt(x,"RACE %s"%k[1] if k!="r4" else "FINAL RACE",28,50,34,"FFE14D",0,"l")
        for j,q in enumerate(sorted(ks,key=lambda q:(tfin(q),q)) if k=="r4" and rt>tfin("ring") else ks):
            y=96+j*52;x.arc(42,y-11,13,0,6.3);x.set_source_rgb(*c(RC[q]["col"]));x.fill();f=rt>=tfin(q)
            nm=RC[q]["n"] if k!="r3" else ("NORMAL" if q=="ball" else "10x HEAVIER")
            txt(x,nm,68,y,31,"FFFFFF",0,"l");txt(x,"%.2f s"%(min(max(rt,0),tfin(q))),444,y,31,"7DFFB0" if f else "CFC8EA",0,"r")
        x.restore()
        tf=min(tfin(q) for q in ks);u=rt-tf
        if u>0 and not replay:
            s,co=WIN[k];z=.6+.4*ez(u/.18);txt(x,s,540,(720 if k!="r4" else 850),112*z,co)
    if replay:pill(x,560,400,440,64,24,'120C28',.8);txt(x,'SLOW-MOTION REPLAY',780,444,33,'FFE14D',0)
    if k=="why":
        p=ez((lt-.2)/.4);x.save();x.translate(50-(1-p)*1100,400);pill(x,0,0,980,300,28,"120C28",.82);txt(x,"WHERE THE ENERGY GOES",28,52,34,"FFE14D",0,"l");txt(x,"slow motion",952,52,28,"CFC8EA",0,"r")
        g=ez((lt-.9)/.9)
        for j,q in enumerate(("ball","ring")):
            kk=RC[q]["k"];sp=kk/(1+kk);y=84+j*104;txt(x,RC[q]["n"],28,y+28,30,"FFFFFF",0,"l");X0,BW=28,924;yb=y+38
            pill(x,X0,yb,BW,44,14,"3A3358",1);m=(1-sp)*BW*g;s_=sp*BW*g
            if g>.05:
                pill(x,X0,yb,max(30,m-4),44,14,"3DDC84",1);pill(x,X0+m,yb,max(30,s_),44,14,"FF7AB8",1)
                if g>.9:txt(x,"SPEED %d%%"%round(100*(1-sp)),X0+m/2,yb+33,29,"10231A",0);txt(x,"SPIN %d%%"%round(100*sp),X0+m+s_/2,yb+33,29,"33101F",0)
        x.restore()
    if k=="end":txt(x,"PICK YOUR RACER",540,560,76,"7DFFB0")
    for g in caps:
        if g[0][1]-.03<=t<g[-1][2]+.05:
            x.select_font_face(FONT,0,1);x.set_font_size(74);ad=[tw(x,q[0].upper(),74) for q in g];sp=22;tot=sum(ad)+sp*(len(g)-1);sc=min(1,860/tot);X=540-tot*sc/2
            for (w_,s0,s1),q in zip(g,ad):txt(x,w_.upper(),X,1395,74*sc,"FFE14D" if s0<=t<s1 else "FFFFFF",.15,"l");X+=(q+sp)*sc
            break
    pill(x,50,1500,800,104,24,"120C28",.76)
    txt(x,"Shape matters. Extra weight doesn't.",78,1546,34,"7DFFB0",0,"l")
    txt(x,"8 meter hill, 10° slope, rolling without slipping, no air drag",78,1584,23.5,"FFFFFF",0,"l")
    sfc.flush();return img
def audio():
    sr=44100;n=round(DUR*sr);vo=np.zeros(n)
    for k in V_:
        v,s0=sf.read(f"v_{k}.wav");v=np.interp(np.arange(int(len(v)*sr/s0))*s0/sr,np.arange(len(v)),v);i=int(st[k]*sr);e=min(n-i,len(v));vo[i:i+e]+=v[:e]
    vo*=.8/np.abs(vo).max();fx=np.zeros(n+3*sr);rng=np.random.default_rng(4);T=lambda d:np.arange(int(d*sr))/sr
    def add(t,s,g):
        i=int(max(0,t)*sr)
        if i<n:fx[i:i+len(s)]+=s*g
    tone=lambda f,d:np.sin(2*np.pi*f*T(d))*np.exp(-T(d)*5/d)*np.minimum(1,T(d)*300)
    z=rng.normal(size=n);fr=np.fft.rfftfreq(n,1/sr);Z=np.fft.rfft(z);rum=np.fft.irfft(Z*np.exp(-((np.log(np.maximum(fr,1)/210))/.7)**2),n);rum/=np.abs(rum).max()
    en=np.zeros(n);tt=np.arange(n)/sr
    for k,a,b in seg:
        t0=RD[k][1] if k in RD else 0;rate=1 if k in RD else .6
        if k=="end":continue
        m=(tt>=a)&(tt<b);lead=min(tfin(q) for q in (RD[k][0] if k in RD else HOOK));u=np.clip((tt[m]-a-t0)*rate/lead,0,1);fade=np.clip((b-tt[m])/.25,0,1)
        en[m]=u*fade*(.5 if k in("hook","why") else 1)
        if a>0:
            q=T(.3);add(a-.1,np.convolve(rng.normal(size=len(q)),np.ones(10)/10,"same")*np.sin(np.pi*q/.3)**2,.15)
        if k in RD:
            for f in(523,784):add(a+t0,tone(f,.25),.07)
            for q in RD[k][0]:add(a+t0+tfin(q),tone(1318,.3),.08)
            for j,f in enumerate((523,659,784,1047)):add(a+t0+lead+.05+j*.08,tone(f,.35),.07)
    add(0,tone(784,.25),.06);fx[:n]+=rum*en*.16
    subprocess.check_call([sys.executable,"music.py",str(DUR),"20261229","music.wav"]);mu,_=sf.read("music.wav");mu=mu[:n]
    if len(mu)<n:mu=np.pad(mu,((0,n-len(mu)),(0,0)))
    r=lambda q:np.sqrt((q[np.abs(q)>.01]**2).mean());mu=mu*(r(vo)/r(mu)*10**(-15/20))
    sf.write("mix.wav",np.clip(mu+(vo+fx[:n])[:,None],-1,1),sr)
if __name__=="__main__":
    if sys.argv[1]=="s":
        for q in sys.argv[2:]:cairo.ImageSurface(cairo.FORMAT_RGB24,W,H,frame(int(float(q)*FPS)).reshape(-1).data,W*4).write_to_png("st_%s.png"%q)
    elif sys.argv[1]=="info":
        for s in seg:print(s[0],round(s[1],2),round(s[2],2))
        print("DUR",DUR);print({q:(round(acc(q),4),round(tfin(q),3)) for q in RC})
        print("ball-hollow",tfin("hollow")-tfin("ball"),"disc-ring",tfin("ring")-tfin("disc"),"spin share",{q:RC[q]["k"]/(1+RC[q]["k"]) for q in RC})
        # independent check: integrate force + torque with friction (time step sim)
        for q in RC:
            K=RC[q]["k"];m=1. if q!="heavy" else 10.;v=s=t_=om=0;dt=1e-5
            f=m*G*math.sin(TH)*K/(1+K)
            while s<LEN:v+=(m*G*math.sin(TH)-f)/m*dt;om+=(f*R/(K*m*R*R) if K else 0)*dt;s+=v*dt;t_+=dt
            E=.5*m*v*v+.5*K*m*R*R*om*om;print(q,"sim t",round(t_,3),"slip",round(v-om*R,5) if K else "slides","energy ratio",round(E/(m*G*LEN*math.sin(TH)),4),"mu needed",round(f/(m*G*math.cos(TH)),3))
    else:
        audio();NF=round(DUR*FPS)
        p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr0","-s","1080x1920","-r","30","-i","-","-i","mix.wav","-c:v","libx264","-preset","medium","-crf","20","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5,aresample=48000","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest","tmp.mp4"],stdin=subprocess.PIPE)
        for i in range(NF):p.stdin.write(frame(i).tobytes())
        p.stdin.close();assert p.wait()==0;os.replace("tmp.mp4","out.mp4")

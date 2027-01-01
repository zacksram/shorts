import json,math,sys,subprocess,ctypes,random
import numpy as np, cairocffi as cairo, soundfile as sf
W,H,FPS=1080,1920,30
lib=ctypes.CDLL("./r.so"); fp=ctypes.POINTER(ctypes.c_float)
J=json.load(open("tl.json"));TL={k:(s,a,b) for k,s,a,b in J["tl"]};DUR=round(J["dur"]*FPS)/FPS
c=lambda h:[int(h[i:i+2],16)/255 for i in (0,2,4)]
G=9.81;V=4.0;FT=.3048;EDGE=15*FT;LY=-2.3;PUSH=.8;TP=2*PUSH/V   # 4 m/s = 8.95 mph; pusher accelerates evenly over 0.8 m
MR,MC=40.,10.;VC=(MR+MC)*V/MC;ZT=1.9;SLOW=.12            # robot, crate; crate speed that leaves the robot at rest = 20 m/s
TH={
"rubber":dict(n="RUBBER",mu=.8,top="1f9e9a",bot="d9f7d0",a="ef5a5a",b="8c2f45",st=0,disc=((-.4,.45,-1),.07,"fff6c8"),tag="FF8F8F",grip="0.8"),
"wood":dict(n="WOOD",mu=.4,top="e0764a",bot="ffe2b0",a="d9a066",b="7b4a2c",st=0,disc=((.3,.4,-1),.09,"fff1dc"),tag="FFC48A",grip="0.4"),
"tile":dict(n="SOAPY TILE",mu=.2,top="2f6fe0",bot="c8ecff",a="8fd6ee",b="2f6f9c",st=0,disc=((-.35,.5,-1),.06,"ffffff"),tag="8FE3FF",grip="0.2"),
"ice":dict(n="ICE",mu=.05,top="0a1838",bot="3f7fb8",a="dff6ff",b="6fb3d9",st=.6,disc=((.35,.42,-1),.07,"f2fbff"),tag="DFF6FF",grip="0.05"),
"zero":dict(n="ZERO",mu=0.,top="0d0524",bot="5a2390",a="3a2a78",b="241548",st=1,disc=((-.3,.4,-1),.12,"ff9be0"),tag="D9A6FF",grip="0")}
TH["trick"]=TH["zero"]
order=["rubber","wood","tile","ice","zero"];lev=order+["trick"]
side=dict(rubber=-1,wood=1,tile=-1,ice=1,zero=-1,trick=1)
segs=[("hook",0,TL["rubber"][1]-.12)]
for i,k in enumerate(lev):segs.append((k,TL[k][1]-.12,TL[(lev+["end"])[i+1]][1]-.12))
segs.append(("end",TL["end"][1]-.12,DUR))
LAUNCH=dict(rubber=[1.75],wood=[1.6],tile=[1.15],ice=[1.1],zero=[1.15],trick=[1.35])
ev=[];F={};nf=0
def state(k,u):
    """exact motion, u = physical seconds after the push starts"""
    mu=TH[k]["mu"];r=dict(y=0.,stop=False,off=False,splash=False,crate=None,thrown=False,tsp=None)
    if u<0:return dict(r,z=-PUSH,v=0.,ph="wait")
    if u<TP:a=V/TP;return dict(r,z=-PUSH+a*u*u/2,v=a*u,ph="push")
    w=u-TP
    if k=="trick":
        tt=ZT/V
        if w<tt:return dict(r,z=V*w,v=V,ph="slide")
        q=w-tt;return dict(r,z=ZT,v=0.,ph="slide",stop=True,thrown=True,crate=(ZT+.62+VC*q,.62-G*q*q/2))
    ts=V/(mu*G) if mu else 1e9
    z=V*w-mu*G*w*w/2 if w<ts else V*V/(2*mu*G);v=max(0,V-mu*G*w) if w<ts else 0.
    if z<=EDGE:return dict(r,z=z,v=v,ph="slide",stop=w>=ts)
    ve=math.sqrt(V*V-2*mu*G*EDGE);te=(V-ve)/(mu*G) if mu else EDGE/V;q=w-te;y=-G*q*q/2;tf=math.sqrt(2*-LY/G)
    return dict(r,z=EDGE+ve*q,v=ve,y=y,off=True,ph="fall",splash=q>=tf,tsp=TP+te+tf,zs=EDGE+ve*tf)
for k,a,b in segs:
    if k not in TH:continue
    fr=[];LA=LAUNCH[k];seen=set()
    for n in range(round(a*FPS),round(b*FPS)+2):
        t=n/FPS;lt=t-a;j=max([i for i,q in enumerate(LA) if lt>=q-.35],default=0);u=lt-LA[j]
        slow=False
        if k=="trick":
            ut=TP+ZT/V
            if u>ut:
                slow=(u-ut)<2.3;u=ut+min(u-ut,2.3)*SLOW+max(0,u-ut-2.3)
        f=state(k,u);f.update(j=j,u=u,t=t,slow=slow,hold=k=="trick")
        def once(n_,c_,T_=t):
            if c_ and (j,n_) not in seen:seen.add((j,n_));ev.append((T_,n_));return True
        once("push",u>=0);once("slide:%g"%TH[k]["mu"],f["ph"]=="slide")
        if once("splash",f["splash"]):nf+=1
        if once("win",f["stop"] and not slow):f["w0"]=t
        if once("throw",f["thrown"]):pass
        f["won"]=(j,"win") in seen;f["tw"]=next((e[0] for e in reversed(ev) if e[1]=="win"),0) if f["won"] else 0
        f["ts_"]=next((e[0] for e in reversed(ev) if e[1]=="splash" and e[0]>a),None) if any(x[1]=="splash" for x in seen) else None
        if f["ts_"] is not None and j>0 and (j,"splash") not in seen:f["ts_"]=f["ts_"]
        f["D"]=nf;fr.append(f)
    F[k]=fr
def box(o,x,y,z,hx,hy,hz,col,yaw=0,pit=0,em=0,pat=0):o.append([x,y,z,hx,hy,hz,yaw,pit,*(c(col) if isinstance(col,str) else col),em,pat])
def bix(o,x,y,z,yaw,ph,air,sq,lean=0,arms=None,walk=True):
    # original character: a squat orange robot cube with visor, fins and a battery pack
    cy,sy=math.cos(yaw),math.sin(yaw);cl_,sl=math.cos(lean),math.sin(lean)
    def b(lx,ly,lz,hx,hy,hz,col,pit=0,em=0):
        ly,lz=ly*cl_-lz*sl,ly*sl+lz*cl_;box(o,x+lx*cy+lz*sy,y+ly,z-lx*sy+lz*cy,hx,hy,hz,col,yaw,pit+lean,em)
    s=1-.22*sq;sw=math.sin(ph*17)*.75 if walk else 0
    bob=abs(math.sin(ph*17))*.05 if walk else 0
    for q in(-1,1):
        a=sw*q
        b(q*.17,.13,math.sin(a)*.14,.09,.14,.11,"2b3350",-a)
        b(q*.17,.04,math.sin(a)*.24+.03,.1,.045,.15,"ffffff",-a*.6)
    h=.62*s+bob
    b(0,h,0,.36,.34*s,.3,"ff7a1a")
    b(0,h+.36*s,0,.31,.035,.25,"ffb066")
    b(0,h+.06,.305,.29,.17*s,.03,"141a2e")
    for q in(-1,1):b(q*.13,h+.07,.335,.055,.085*s,.012,"5ff2ff",0,1)
    b(0,h-.03,-.36,.2,.2*s,.08,"2b3350");b(0,h-.03,-.445,.1,.1*s,.01,"5ff2ff",0,1)
    for q in(-1,1):
        if arms=="up":b(q*.46,h+.3,0,.07,.22,.09,"d95f0c",.35*math.sin(ph*17+q))
        elif arms=="fwd":b(q*.44,h-.02,.24,.07,.09,.24,"d95f0c")
        else:b(q*.44,h-.02,0,.07,.09,.2,"d95f0c",sw*-q*.9)
    b(.18,h+.5*s,-.08,.02,.14,.02,"2b3350");b(.18,h+.66*s,-.08,.055,.055,.055,"5ff2ff",0,1)
def crate(o,x,y,z,pit=0):
    box(o,x,y,z,.25,.25,.25,"c98a3c",0,pit)
    for q in(-1,1):box(o,x+q*.235,y,z,.03,.27,.27,"7a4a1c",0,pit)
def world(o,key,t,scroll=None):
    th=TH[key];A,B=c(th["a"]),c(th["b"]);z0=-2.6 if scroll is None else -14;z1=EDGE if scroll is None else 12;w=1.25
    zc,hz=(z0+z1)/2,(z1-z0)/2
    box(o,0,-.14,zc,w,.14,hz,A,pat=0);box(o,0,-.62,zc,w-.06,.34,hz-.06,B,pat=1);box(o,0,-2.0,zc,w*.55,1.1,hz*.75,[q*.8 for q in B],pat=1)
    off=(scroll or 0);n0,n1=math.floor((z0-off)/.5),math.ceil((z1-off)/.5)
    up=lambda x,za,zb,hx,col,h=.006,em=0:(lambda p,q:q>p and box(o,x,h/2,(p+q)/2,hx,h/2,(q-p)/2,col,em=em))(max(za,z0),min(zb,z1))
    for i in range(n0,n1):   # floor surface: rubber studs, planks, tiles, ice streaks, neon grid
        q=i*.5+off
        if key=="rubber":
            for j in range(5):
                if z0<q+.1 and q+.4<z1:up(-1+j*.5,q+.13,q+.37,.12,"d94848",.03)
        elif key=="wood":
            for j in range(4):
                if (i+j*2)%4==0:up(-.94+j*.625,q+.01,q+1.97,.3,["c98d52","e3b27a","d39a5e","bd8149"][(i//4+j)%4])
        elif key=="tile":
            for j in range(5):
                if (i+j)%2:up(-1+j*.5,q,q+.5,.25,"e9fbff")
        elif key=="ice":
            r=random.Random(i);x_=r.uniform(-.9,.9)
            up(x_,q,q+r.uniform(.2,.9),.02,"ffffff");up(-x_*.7,q,q+.3,.07,"b9e6f7")
        else:up(0,q,q+.03,1.25,"b25cff",.006,1)
    if key in("zero","trick"):
        for j in range(6):up(-1.23+j*.492,z0,z1,.014,"b25cff",.006,1)
    if key=="tile":
        r=random.Random(3)
        for i in range(26):
            z=r.uniform(-1,EDGE-.2);rr=r.uniform(.03,.07);box(o,r.choice([-1,1])*r.uniform(.75,1.15),rr+.02*math.sin(t*3+i),z,rr,rr,rr,"ffffff",i,i)
    if scroll is None:
        for ft in(5,10):up(0,ft*FT-.03,ft*FT+.03,1.25,"ffffff",.012,.0)
        for j in range(10):box(o,-1.125+j*.25,.01,EDGE-.09,.125,.012,.09,"ffd23c" if j%2 else "1b1b24")
        box(o,0,.45,-2.3,1.1,.45,.3,"2b3350");box(o,0,.95,-2.3,1.15,.06,.34,"ffd23c")
        for q in(-1,1):box(o,q*1.02,1.35,-2.3,.07,.45,.07,"ffffff")
        box(o,0,1.85,-2.3,1.12,.1,.1,"ffd23c",em=.0)
    rnd=random.Random(key if key!="trick" else "zero")
    for i in range(54):
        x=rnd.choice([-1,1])*rnd.uniform(3.9,15);zz=rnd.uniform(-34,3);hh=rnd.uniform(.5,3.6)*(.6+abs(x)/12);ww=rnd.uniform(.5,1.5)
        if scroll is not None:zz=(zz+34+scroll)%40-34
        m=rnd.uniform(.72,.95);box(o,x,LY-.2+hh/2,zz,ww,hh/2,ww,[q*m for q in B],pat=1);box(o,x,LY-.2+hh+.1,zz,ww+.04,.1,ww+.04,[q*m for q in A],pat=1)
def env(th,k):
    d,r,co=th["disc"]
    return [*c(th["top"]),*c(th["bot"]),*c("d9388f"),*c("ff9ad0"),-.5 if side.get(k,1)>0 else .5,.95,.55,.55,th["st"],*d,r,*c(co),LY,.012]
def proj(cam,p):
    e=np.array(cam[:3]);F_=np.array(cam[3:6])-e;F_=F_/np.linalg.norm(F_);R=np.cross([0,1,0],F_);R/=np.linalg.norm(R);U=np.cross(F_,R);d=np.array(p)-e;z=d@F_
    return (W/2+cam[6]*W*(d@R)/z,H/2-cam[6]*W*(d@U)/z) if z>.1 else None
def draw3d(o,cam,e,t):
    b=np.array(o,dtype=np.float32);cm=np.array(cam,dtype=np.float32);en=np.array(e,dtype=np.float32);out=np.zeros((H,W,4),np.uint8)
    lib.render(out.ctypes.data_as(ctypes.c_void_p),W,H,b.ctypes.data_as(fp),len(b),cm.ctypes.data_as(fp),en.ctypes.data_as(fp),ctypes.c_float(t));return out
ez=lambda u:1-(1-min(1,max(0,u)))**3
def txt(x,s,cx,y,size,col="FFFFFF",ol=.16,font="Poppins",al="c",a=1):
    x.select_font_face(font,cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD);x.set_font_size(size);e=x.text_extents(s)
    px=cx-(e[4]/2 if al=="c" else e[4] if al=="r" else 0);x.move_to(px,y);x.text_path(s);x.set_line_join(cairo.LINE_JOIN_ROUND)
    x.set_source_rgba(.03,.04,.08,a);x.set_line_width(size*ol*2);x.stroke_preserve();x.set_source_rgba(*c(col),a);x.fill();return e[4]
def pill(x,X,Y,w,h,r,col,a):
    x.new_sub_path();x.arc(X+w-r,Y+r,r,-1.5708,0);x.arc(X+w-r,Y+h-r,r,0,1.5708);x.arc(X+r,Y+h-r,r,1.5708,3.1416);x.arc(X+r,Y+r,r,3.1416,4.7124);x.close_path();x.set_source_rgba(*c(col),a);x.fill()
caps=[]
for k,s,a,b in J["tl"]:
    ws=s.split();wt=[len(w)+2+(4 if w[-1] in".?" else 2 if w[-1]=="," else 0) for w in ws];tot=sum(wt);t=a;cur=[]
    for i,(w,q) in enumerate(zip(ws,wt)):
        d=(b-a)*q/tot;cur.append((w,t,t+d));t+=d
        if len(cur)==3 or w[-1] in".,?" or i==len(ws)-1:caps.append(cur);cur=[]
def frame(i):
    t=i/FPS;k,a,b=next(s for s in reversed(segs) if t>=s[1]-1e-6);o=[];lt=t-a;f=None
    if k in("hook","end"):
        # both ends share one continuous endless slide, so the Short loops cleanly
        ct=(t if k=="hook" else t-DUR);idx=math.floor(ct/.78)%5;key=order[idx];th=TH[key]
        world(o,key,t,-V*ct)
        wob=math.sin(ct*7);bix(o,.25*math.sin(ct*1.9),0,1.2,.22*wob,ct*.9,False,0,-.28+.1*math.sin(ct*5),"up",False)
        an=ct*.1;cam=(1.7*math.cos(an),1.75,5.6,0,.55,.9,1.25)
    else:
        key=k;th=TH[k];n=min(round(t*FPS)-round(a*FPS),len(F[k])-1);f=F[k][n];world(o,k,t)
        z=f["z"];y=f["y"];pz=min(z,0)-.62
        box(o,0,.5,pz,.42,.34,.07,"ffd23c");box(o,0,.5,(pz-2.3)/2,.09,.09,max(.02,(pz+2.3)/2),"c9cede")
        if not f["splash"]:
            if f["won"]:
                d=t-f["tw"];hop=abs(math.sin(d*7))*.24 if d<1.6 else 0
                bix(o,0,hop,z,0,d*.8,False,0,0,"up",False)
            elif f["ph"]=="wait":bix(o,0,0,z,0,0,False,.15*max(0,1+f["u"]/.35),0,"fwd" if f["hold"] else None,False)
            elif f["ph"]=="fall":bix(o,0,y,z,0,t*1.5,False,0,.9*min(1,-y/1.5),"up",False)
            elif f["slow"]:bix(o,0,0,z,0,0,False,0,0,"fwd",False)
            else:bix(o,0,0,z,0,t*1.2,False,0,-.3*min(1,f["v"]/2) if f["ph"]=="slide" else -.1,"fwd" if f["hold"] else "up",False)
        if f["hold"] and not f["won"]:
            if f["crate"]:crate(o,0,f["crate"][1],f["crate"][0])
            else:crate(o,0,.62,z+.62)
        if f["ts_"] is not None and t-f["ts_"]<.9:
            u=t-f["ts_"];r=random.Random(int(f["ts_"]*100));zs=state(k,9)["zs"]
            for q in range(30):
                an=r.uniform(0,6.28);sp=r.uniform(.5,1.9);vy=r.uniform(3,6.2);yy=LY+vy*u-9*u*u
                if yy>LY-.1:box(o,math.cos(an)*sp*u,yy,zs+math.sin(an)*sp*u,.1,.1,.1,r.choice(["ffc2e4","ff6fb8","ffffff"]),an,u*5,.6)
        sd=side[k];zo=ez((t-f["tw"])/1.2)*.9 if f["won"] else 0;dr=.25*math.sin(lt*.5)
        te=(f["tsp"]-.69) if f["tsp"] else 9e9;w_=min(1,max(0,(f["u"]-te+.25)/.8));w_=w_*w_*(3-2*w_)
        cam=(sd*(3.1+dr-1.3*w_),3.7-zo*.8+.6*w_,10.6-zo*1.6+1.7*w_,0,-.05+zo*.2-1.75*w_,1.9+1.5*w_,1.34)
    img=draw3d(o,cam,env(th,k),t)
    sfc=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H,img.reshape(-1).data,W*4);x=cairo.Context(sfc)
    txt(x,"SAME PUSH,",540,235,92);txt(x,"SLIPPERIER FLOORS",540,335,84,"FFD93B")
    if f:
        sd=side[k]
        for ft in(5,10,15):
            p=proj(cam,(sd*1.3,0,ft*FT))
            if p and not((f["won"] and ft==15) or (f["splash"] and ft==5)):txt(x,"%d ft"%ft,p[0]+(14 if sd<0 else -14)*(-1 if sd*(p[0]-proj(cam,(0,0,ft*FT))[0])<0 else 1)*sd,p[1]+10,34,"FFFFFF",.16,al="l" if p[0]>proj(cam,(0,0,ft*FT))[0] else "r")
        p=ez(lt/.35) if k!="trick" else 1;w=360;x.save();x.translate(60-(1-p)*500,410)
        pill(x,0,0,w,302,28,"0B1020",.78)
        txt(x,"LEVEL %d"%(5 if k=="trick" else order.index(k)+1)+(" / 5"),30,52,34,"B8C2E0",0,al="l")
        x.select_font_face("Poppins",0,1);x.set_font_size(58);tw=x.text_extents(th["n"])[4];txt(x,th["n"],28,112,min(58,58*300/tw),th["tag"],0,al="l")
        txt(x,"GRIP "+th["grip"],30,166,34,"FFFFFF",0,al="l")
        txt(x,"SPEED %d mph"%round(f["v"]*2.23694),30,218,34,"FFD93B",0,al="l")
        txt(x,"SLID %.1f ft"%(max(0,min(f["z"],EDGE))/FT),30,270,34,"5FF2FF",0,al="l");x.restore()
        pu=max(0,1-(t-f["ts_"])*3) if f["ts_"] is not None else 0
        pill(x,760,410,260,96,28,"0B1020",.78);txt(x,"FAILS %d"%f["D"],890,474,42+14*pu,"FF8AC6" if pu>0 else "FFFFFF",0)
        if f["slow"]:
            txt(x,"SLOW-MO",890,570,42,"FFD93B",.14)
            q=f["crate"];pc=proj(cam,(0,q[1]+.45,q[0]));pr=proj(cam,(0,1.75,f["z"]))
            if pc and 100<pc[0]<900 and 480<pc[1]<1250 and q[0]>4.0:txt(x,"45 mph",pc[0],pc[1],46,"FFD93B")
            txt(x,"0 mph!",pr[0],pr[1],50,"5BE36A")
        if f["won"]:txt(x,"STOPPED!",540,1290,104*ez((t-f["tw"])*4+.01),"5BE36A")
        elif f["splash"]:txt(x,"SPLASH!",540,800,112,"FF8AC6")
    elif k=="end":txt(x,"TRY AGAIN?",540,560,72,"5FF2FF")
    # captions
    for g in caps:
        if g[0][1]-.03<=t<g[-1][2]+.05:
            x.select_font_face("Poppins",0,1);x.set_font_size(74);ad=[x.text_extents(w[0].upper())[4] for w in g];sp=22;tot=sum(ad)+sp*(len(g)-1);sc=min(1,900/tot);X=540-tot*sc/2
            for (w,s0,s1),q in zip(g,ad):
                on=s0<=t<s1;txt(x,w.upper(),X,1395,74*sc,"FFD93B" if on else "FFFFFF",.15,al="l");X+=(q+sp)*sc
            break
    pill(x,50,1500,800,104,24,"0B1020",.72)
    txt(x,"50 kg × 4 m/s = 10 kg × 20 m/s" if k=="trick" else "Slide = speed² ÷ (2 × grip × gravity)",80,1545,33,"5FF2FF",0,al="l");txt(x,"The 10 kg crate carries away all of the 40 kg robot's motion" if k=="trick" else "Typical grip numbers. Real floors vary, and none has zero friction.",80,1584,21.5,"FFFFFF",0,al="l")
    sfc.flush();return img
def audio():
    v,sr=sf.read("voice.wav");n=int(DUR*sr);m=np.zeros(n);v=v[:n];m[:len(v)]=v*(.9/np.abs(v).max());fx=np.zeros(n+sr*2);rng=np.random.default_rng(1)
    T=lambda d:np.arange(int(d*sr))/sr
    def add(t,s,g):
        i=int(t*sr)
        if 0<=i<n:fx[i:i+len(s)]+=s*g
    def tone(f0,f1,d,sq=.3):
        t=T(d);ph=2*np.pi*np.cumsum(f0+(f1-f0)*t/d)/sr;return (np.sin(ph)+sq*np.sign(np.sin(ph)))*np.exp(-t*4/d)*np.minimum(1,t*300)
    for t,e in ev:
        if e=="push":add(t,tone(140,420,.3),.16)
        if e=="throw":add(t,tone(700,180,.5,.1),.2)
        if e.startswith("slide"):
            mu=float(e[6:]);d=min(V/(mu*G),1.15) if mu else 1.1;q=T(d);z=rng.normal(size=len(q));w_=int(3+10*(1-mu));z=np.convolve(z,np.ones(w_)/w_,"same")
            add(t,z*(1-q/d)*np.minimum(1,q*60),.05+.25*mu)
        if e=="splash":
            q=T(.55);z=rng.normal(size=len(q));z=np.convolve(z,np.ones(14)/14,"same");add(t,z*np.exp(-q*7),.55);add(t,tone(300,70,.4),.13)
        if e=="win":
            for j,f in enumerate((523,659,784,1047)):add(t+j*.09,tone(f,f,.28,.15),.12)
    for k,a,b in segs:
        q=T(.32);z=np.convolve(rng.normal(size=len(q)),np.ones(6)/6,"same");add(a-.1 if a>.2 else 0,z*np.sin(np.pi*q/.32)**2,.22)
    m+=fx[:n];mu_,ms=sf.read("music.wav");mu_=mu_.mean(1);mu_=np.interp(np.arange(n)/sr,np.arange(len(mu_))/ms,mu_)
    vr=np.sqrt(np.mean(v[np.abs(v)>.01]**2))*(.9/np.abs(v).max());mu_*=vr*10**(-15/20)/np.sqrt(np.mean(mu_**2));m+=mu_
    sf.write("mix.wav",m/max(1,np.abs(m).max()),sr)
if __name__=="__main__":
    if sys.argv[1]=="s":
        for q in sys.argv[2:]:cairo.ImageSurface(cairo.FORMAT_RGB24,W,H,frame(int(float(q)*FPS)).reshape(-1).data,W*4).write_to_png("st_%s.png"%q)
        print([(round(t,2),e) for t,e in ev],DUR)
    else:
        audio();N=round(DUR*FPS)
        p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr0","-s","1080x1920","-r","30","-i","-","-i","mix.wav","-c:v","libx264","-preset","medium","-crf","20","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5,aresample=48000","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest","tmp.mp4"],stdin=subprocess.PIPE)
        for i in range(N):p.stdin.write(frame(i).tobytes())
        p.stdin.close();assert p.wait()==0
        import os;os.replace("tmp.mp4","out.mp4")

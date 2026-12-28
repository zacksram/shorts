import json,math,sys,subprocess,ctypes,random
import numpy as np, cairocffi as cairo, soundfile as sf
W,H,FPS=1080,1920,30
lib=ctypes.CDLL("./r.so"); fp=ctypes.POINTER(ctypes.c_float)
J=json.load(open("tl.json"));TL={k:(s,a,b) for k,s,a,b in J["tl"]};DUR=round(J["dur"]*FPS)/FPS
c=lambda h:[int(h[i:i+2],16)/255 for i in (0,2,4)]
V0=3.13;RUN=4.0;S=2.4;P=4.4;LY=-2.3
# name g skyTop skyBot plat1 plat2 stars disc(dir,rad,col) label height
TH={
"earth":dict(n="EARTH",g=9.8,top="3b8ee8",bot="bfe3ff",a="58b947",b="7a5236",st=0,disc=((-.5,.5,1),.07,"fff6c8"),hud="20 in",mul="1x",fin=3,tag="5BE36A"),
"moon":dict(n="THE MOON",g=1.62,top="05070f",bot="161a2b",a="b9bcc6",b="767a88",st=1,disc=((.62,.2,1),.13,"4d9bea"),hud="118 in",mul="0.17x",fin=3,tag="C9D2EA"),
"mars":dict(n="MARS",g=3.71,top="b5623c",bot="f0b98a",a="d4683a",b="7d3420",st=0,disc=((.3,.4,1),.045,"fff1dc"),hud="52 in",mul="0.38x",fin=4,tag="FF9560"),
"jupiter":dict(n="JUPITER",g=24.8,top="8a5a3c",bot="f0d2a6",a="e8c08c",b="a8714a",st=0,disc=((.35,.42,1),.05,"fff6e0"),hud="8 in",mul="2.5x",fin=3,tag="FFD79A"),
"sun":dict(n="THE SUN",g=274,top="c23a00",bot="ffb52e",a="ffe27a",b="d97a12",st=0,disc=((0,.75,1),.3,"fff3b0"),hud="0.7 in",mul="28x",fin=3,tag="FFE45C")}
order=["earth","moon","mars","jupiter","sun"]
segs=[("hook",0,TL["earth"][1]-.12)]
for i,k in enumerate(order):
    nx=(order+["end"])[i+1]; segs.append((k,TL[k][1]-.12,TL[nx][1]-.12))
segs.append(("end",TL["end"][1]-.12,DUR))
ev=[]  # sound events
def sim(k,t0,t1):
    g=TH[k]["g"];fin=TH[k]["fin"];last=fin*P
    runup={"earth":.42,"moon":1.35,"mars":.6,"jupiter":1.0,"sun":1.05}[k]
    x=dict(z=-RUN*runup,y=0.,vy=0.,air=False,dead=0,win=False,ph=0.,sq=0.,deaths=0,peak=0.,sp=None,air_t=0.,jumped=False,spin=0.)
    fr=[];dt=1/240;t=t0;n=0
    while t<t1-1e-6 or len(fr)<round(t1*FPS)-round(t0*FPS):
        if n%8==0: fr.append(dict(x,t=t))
        n+=1;t+=dt;x["sq"]*=.97
        if x["dead"]>0:
            x["dead"]-=dt
            if x["dead"]<=0: x.update(z=-RUN*.75 if k!="moon" else -RUN*.6,y=0.,vy=0.,air=False,dead=0,jumped=False);ev.append((t,"spawn"))
            continue
        if x["win"]:
            x["ph"]+=dt
            if x["z"]<last-S*.45:x["z"]+=RUN*dt*.8
            continue
        x["z"]+=RUN*dt
        if not x["air"]:
            x["ph"]+=dt
            i=max(0,math.ceil((x["z"]-.02)/P))
            if i==fin and x["z"]>last-S+.4: x["win"]=True;ev.append((t,"win"));continue
            if x["z"]>=i*P-.05: x.update(air=True,vy=V0,peak=0.,air_t=0.,jumped=True);ev.append((t,"jump"))
        else:
            x["vy"]-=g*dt;x["y"]+=x["vy"]*dt;x["air_t"]+=dt;x["peak"]=max(x["peak"],x["y"])
            if x["y"]<=0 and x["vy"]<0:
                i=math.ceil(x["z"]/P);on=x["z"]<=0 or (i<=fin and i*P-S<=x["z"]<=i*P)
                if on and x["y"]>-.4: x.update(air=False,y=0.,vy=0.,sq=1.);ev.append((t,"land"))
                if x["y"]<LY-.3:
                    x["deaths"]+=1;x["dead"]=.95 if k!="moon" else 1.3;x["sp"]=(t,x["z"]);ev.append((t,"splash"))
    return fr
F={};nd=0;allf=[]
for k,a,b in segs:
    if k in TH:
        fr=sim(k,a,b)
        for f in fr:f["D"]=nd+f["deaths"]
        nd+=fr[-1]["deaths"]
        F[k]=fr
def box(o,x,y,z,hx,hy,hz,col,yaw=0,pit=0,em=0,pat=0):o.append([x,y,z,hx,hy,hz,yaw,pit,*(c(col) if isinstance(col,str) else col),em,pat])
def bix(o,x,y,z,yaw,ph,air,sq,dead=False,look=0):
    # original character: a squat orange robot cube with visor, fins and a battery pack
    cy,sy=math.cos(yaw),math.sin(yaw)
    def b(lx,ly,lz,hx,hy,hz,col,pit=0,em=0):box(o,x+lx*cy+lz*sy,y+ly,z-lx*sy+lz*cy,hx,hy,hz,col,yaw,pit,em)
    s=1-.22*sq;sw=math.sin(ph*17)*.75 if not air else .55
    bob=abs(math.sin(ph*17))*.05 if not air else 0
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
        a=(-1.9 if air else sw*-q*.9);b(q*.44,h-.02+(.12 if air else 0),0,.07,.09,.2,"d95f0c",a)
    b(.18,h+.5*s,-.08,.02,.14,.02,"2b3350");b(.18,h+.66*s,-.08,.055,.055,.055,"5ff2ff",0,1)
def world(o,th,fin,t):
    A,B=c(th["a"]),c(th["b"])
    def plat(z0,z1,w=1.25):
        zc,hz=(z0+z1)/2,(z1-z0)/2
        box(o,0,-.14,zc,w,.14,hz,A,pat=1);box(o,0,-.62,zc,w-.06,.34,hz-.06,B,pat=1);box(o,0,-2.0,zc,w*.55,1.1,hz*.55,[q*.8 for q in B],pat=1)
    plat(-9,0)
    for i in range(1,fin+1):plat(i*P-S,i*P)
    z=fin*P-S*.4
    for q in(-1,1):box(o,q*1.12,.85,z,.07,.85,.07,"ffffff")
    for i in range(10):box(o,-1.08+i*.24,1.62,z,.12,.09,.04,"111111" if i%2 else "ffffff");box(o,-1.08+i*.24,1.8,z,.12,.09,.04,"ffffff" if i%2 else "111111")
    rnd=random.Random(th["n"])
    for i in range(46):
        x=rnd.choice([-1,1])*rnd.uniform(4.2,15);zz=rnd.uniform(-6,38);hh=rnd.uniform(.5,3.4)*(.6+abs(x)/14);w=rnd.uniform(.5,1.5)
        m=rnd.uniform(.72,.95);box(o,x,LY-.2+hh/2,zz,w,hh/2,w,[q*m for q in B],pat=1);box(o,x,LY-.2+hh+.1,zz,w+.04,.1,w+.04,[q*m for q in A],pat=1)
def env(th,k):
    d,r,co=th["disc"];lv=(c("d83a08"),c("ffb01f")) if k!="sun" else (c("ff8a10"),c("fff2a0"))
    if k=="moon":sun=(-.55,.75,-.45)
    else:sun=(-.6,.95,-.35)
    return [*c(th["top"]),*c(th["bot"]),*lv[0],*lv[1],*sun,.42 if k=="moon" else .52,th["st"],*d,r,*c(co),LY,.006 if k=="moon" else .012]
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
    t=i/FPS;k,a,b=next(s for s in reversed(segs) if t>=s[1]-1e-6);o=[];lt=t-a
    if k in("hook","end"):
        # both ends share one continuous planet-cycling shot so the Short loops cleanly
        ct=(t if k=="hook" else t-DUR);idx=math.floor(ct/.62)%5;key=order[idx];th=TH[key]
        world(o,th,3,t);pj=(ct/.62)%1;hgt={"earth":.5,"moon":1.15,"mars":.85,"jupiter":.2,"sun":.02}[key]
        y=hgt*4*pj*(1-pj);bix(o,0,y,-1.0,math.pi+.25*math.sin(ct*2),0,y>.03,max(0,1-pj*6)*.8)
        an=ct*.12;cam=(1.5*math.sin(an)+1.1,1.9,-5.8,0,.62,-.8,1.2);f=None
    else:
        th=TH[k];f=F[k][min(round(t*FPS)-round(a*FPS),len(F[k])-1)]
        world(o,th,th["fin"],t)
        z=f["z"];y=f["y"]
        if not f["dead"]:
            wy=math.pi*ez((t-0)*0) if not f["win"] else math.pi*.85
            hop=abs(math.sin(f["ph"]*9))*.22 if f["win"] else 0
            bix(o,0,y+hop,z,wy,0 if f["win"] else f["ph"],f["air"] or hop>.05,f["sq"])
        if f["sp"] and t-f["sp"][0]<.9:
            u=t-f["sp"][0];r=random.Random(int(f["sp"][0]*100))
            for q in range(26):
                an=r.uniform(0,6.28);sp=r.uniform(.6,2.4);vy=r.uniform(3,6.5);yy=LY+vy*u-9*u*u
                if yy>LY-.1:box(o,math.cos(an)*sp*u,yy,f["sp"][1]+math.sin(an)*sp*u,.09,.09,.09,r.choice(["ffd23c","ff7a1a","ff4a10"]),an,u*5,1)
        # smooth follow camera
        fr=F[k];n=min(round(t*FPS)-round(a*FPS),len(fr)-1);zs=[fr[max(0,n-j)] for j in range(8)]
        zc=sum(q["z"] for q in zs)/8;yc=sum(max(q["y"],-.5) for q in zs)/8
        near={"sun":.72,"jupiter":.86}.get(k,1.);zo=1.35 if k=="moon" and f["air"] else 1
        cam=(3.5*near,1.3+2.3*near+yc*.7,zc-6.2*near,0,.35+yc*.8,zc+1.4*near,1.22)
    img=draw3d(o,cam,env(th,k if k in TH else key),t)
    sfc=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H,img.reshape(-1).data,W*4);x=cairo.Context(sfc)
    # headline
    txt(x,"SAME JUMP,",540,235,92);txt(x,"DIFFERENT PLANETS",540,335,84,"FFD93B")
    if f:
        p=ez(lt/.35);w=360;x.save();x.translate(60-(1-p)*500,410)
        pill(x,0,0,w,250,28,"0B1020",.78)
        txt(x,"LEVEL %d"%(order.index(k)+1),30,52,34,"B8C2E0",0,al="l")
        x.select_font_face("Poppins",0,1);x.set_font_size(58);tw=x.text_extents(th["n"])[4];txt(x,th["n"],28,112,min(58,58*300/tw),th["tag"],0,al="l")
        txt(x,"GRAVITY "+th["mul"],30,166,34,"FFFFFF",0,al="l")
        txt(x,"JUMP "+(th["hud"] if f["jumped"] or f["deaths"] or f["win"] else "?"),30,218,34,"5FF2FF",0,al="l");x.restore()
        pu=0
        if f["sp"]:pu=max(0,1-(t-f["sp"][0])*3)
        pill(x,760,410,260,96,28,"0B1020",.78);txt(x,"FAILS %d"%f["D"],890,474,42+14*pu,"FF5A4A" if pu>0 else "FFFFFF",0)
        if k=="moon" and f["air"] and f["y"]>0:txt(x,"%.1f s in the air"%f["air_t"],890,570,32,"C9D2EA",.14)
        if f["win"]:txt(x,"CLEARED!",540,775,120*ez((lt-0)*1),"5BE36A")
        elif f["dead"]:txt(x,"MISSED IT!" if k=="moon" else "SPLASH!",540,775,112,"FF5A4A")
    elif k=="end":txt(x,"PICK YOUR PLANET",540,560,72,"5FF2FF")
    # captions
    for g in caps:
        if g[0][1]-.03<=t<g[-1][2]+.05:
            x.select_font_face("Poppins",0,1);x.set_font_size(74);ad=[x.text_extents(w[0].upper())[4] for w in g];sp=22;tot=sum(ad)+sp*(len(g)-1);sc=min(1,900/tot);X=540-tot*sc/2
            for (w,s0,s1),q in zip(g,ad):
                on=s0<=t<s1;txt(x,w.upper(),X,1395,74*sc,"FFD93B" if on else "FFFFFF",.15,al="l");X+=(q+sp)*sc
            break
    pill(x,50,1500,800,104,24,"0B1020",.72)
    txt(x,"Jump height = speed² ÷ (2 × gravity)",80,1545,33,"5FF2FF",0,al="l");txt(x,"Jupiter and the Sun have no solid ground, so we gave them some",80,1584,22.5,"FFFFFF",0,al="l")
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
        if e=="jump":add(t,tone(320,760,.17),.13)
        if e=="land":add(t,tone(170,70,.1,0),.3)
        if e=="spawn":add(t,tone(500,900,.12,0),.1)
        if e=="splash":
            q=T(.55);z=rng.normal(size=len(q));z=np.convolve(z,np.ones(14)/14,"same");add(t,z*np.exp(-q*7),.55);add(t,tone(300,70,.4),.13)
        if e=="win":
            for j,f in enumerate((523,659,784,1047)):add(t+j*.09,tone(f,f,.28,.15),.12)
    for k,a,b in segs:
        q=T(.32);z=np.convolve(rng.normal(size=len(q)),np.ones(6)/6,"same");add(a-.1 if a>.2 else 0,z*np.sin(np.pi*q/.32)**2,.22)
    m+=fx[:n];sf.write("mix.wav",np.clip(m,-1,1),sr)
if __name__=="__main__":
    if sys.argv[1]=="s":
        for q in sys.argv[2:]:cairo.ImageSurface(cairo.FORMAT_RGB24,W,H,frame(int(float(q)*FPS)).reshape(-1).data,W*4).write_to_png("st_%s.png"%q)
        print([(round(t,2),e) for t,e in ev],DUR)
    else:
        audio();N=round(DUR*FPS)
        p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr0","-s","1080x1920","-r","30","-i","-","-i","mix.wav","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5,aresample=48000","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest","tmp.mp4"],stdin=subprocess.PIPE)
        for i in range(N):p.stdin.write(frame(i).tobytes())
        p.stdin.close();assert p.wait()==0
        import os;os.replace("tmp.mp4","Same Jump Different Planets - Short.mp4")

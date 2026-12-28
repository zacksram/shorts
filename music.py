"""Original background music, generated from scratch (no samples, no copyright).
usage: python3 music.py SECONDS SEED out.wav     then mix it about 15 dB under the narration"""
import sys,random,numpy as np,soundfile as sf
SR=44100
def make(dur,seed):
    r=random.Random(seed);n=int(dur*SR);out=np.zeros((n+SR*3,2));bpm=r.choice([84,92,100,108]);beat=60/bpm
    root=r.choice([45,47,48,50,52]);prog=r.choice([[0,5,3,4],[0,3,5,4],[5,3,0,4],[0,4,5,3]]);sc=[0,2,4,5,7,9,11]
    deg=lambda d:root+12*(d//7)+sc[d%7];hz=lambda m:440*2**((m-69)/12)
    def add(t,s,pan):
        i=int(t*SR)
        if i<n:e=min(len(s),len(out)-i);out[i:i+e,0]+=s[:e]*(1-pan);out[i:i+e,1]+=s[:e]*pan
    def pluck(f,d,g):t=np.arange(int(d*SR))/SR;return g*np.exp(-t*5)*np.minimum(1,t*400)*(np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t)*np.exp(-t*6))
    def pad(f,d,g):
        t=np.arange(int(d*SR))/SR;e=np.minimum(1,t/.5)*np.minimum(1,(d-t)/.6);return g*e*(np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*1.004*t)+.2*np.sin(4*np.pi*f*t))
    pat=[r.choice([0,2,4,7,9]) for _ in range(8)];mask=[r.random()<.78 for _ in range(8)];mask[0]=True
    t=0;bar=0
    while t<dur:
        c=prog[bar%4]
        for j in (0,2,4):add(t,pad(hz(deg(c+j)+12),4*beat+.5,.10),.35+.1*j)
        add(t,pad(hz(deg(c)),4*beat+.3,.16),.5)
        for i in range(8):
            if mask[i]:add(t+i*beat/2,pluck(hz(deg(c+pat[i])+24),.9,.13),.3+.4*(i%2))
        for b in range(4):
            q=np.arange(int(.16*SR))/SR
            if b%2==0:add(t+b*beat,.28*np.exp(-q*24)*np.sin(2*np.pi*(48*q+30*(1-np.exp(-q*30))/30)),.5)
        t+=4*beat;bar+=1
    out=out[:n];k=min(n,int(.6*SR));out[-k:]*=np.linspace(1,0,k)[:,None];return out/np.abs(out).max()*.8
if __name__=="__main__":sf.write(sys.argv[3],make(float(sys.argv[1]),int(sys.argv[2])),SR)

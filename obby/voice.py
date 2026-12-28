import sys; from kokoro_onnx import Kokoro; import numpy as np, json, soundfile as sf
K=Kokoro("tts/model.onnx","tts/voices.bin")
L=[("hook","This obby has one rule. Every level, gravity changes."),
("earth","Level one, Earth. You jump about twenty inches, and barely clear the gap."),
("moon","Level two, the Moon. Same jump, but one sixth the gravity. You float for almost four seconds, and fly right past the finish."),
("mars","Level three, Mars. You skip every other platform. Easy win."),
("jupiter","Level four, Jupiter. Two and a half times Earth's gravity. You hop eight inches, and drop straight in the lava."),
("sun","Final level, the Sun. Twenty eight times Earth's gravity. Your best jump? Less than one inch."),
("end","So which planet are you picking? And remember,")]
out=[];tl=[];t=0.12
buf=[np.zeros(int(24000*t),dtype=np.float32)]
for k,s in L:
    a,sr=K.create(s,voice="am_puck",speed=1.12,lang="en-us")
    nz=np.where(np.abs(a)>.01)[0];a=a[max(0,nz[0]-400):nz[-1]+1200].astype(np.float32)
    g={"hook":.25,"end":.05,"mars":1.9}.get(k,.45)
    tl.append((k,s,round(t,3),round(t+len(a)/sr,3)));buf+=[a,np.zeros(int(sr*g),dtype=np.float32)];t+=len(a)/sr+g
sf.write("voice.wav",np.concatenate(buf),24000);json.dump({"tl":tl,"dur":t},open("tl.json","w"))
for x in tl:print(x)
print(t)

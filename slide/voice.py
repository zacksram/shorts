import sys; from kokoro_onnx import Kokoro; import numpy as np, json, soundfile as sf
K=Kokoro("tts/model.onnx","tts/voices.bin")
L=[("hook","Every level, the floor gets slipperier. Can this robot stop before the edge?"),
("rubber","Level one, rubber. Same push every time, nine miles an hour. It stops in three feet. Easy!"),
("wood","Level two, smooth wood. Half the grip, so it slides twice as far. Almost seven feet."),
("tile","Level three, soapy tile. Thirteen feet, and the edge is at fifteen. So close!"),
("ice","Level four, ice. Now it needs over fifty feet to stop. Splash!"),
("zero","Final level, zero friction. Brakes do nothing. You would slide forever."),
("trick","Unless, you throw something! Toss a heavy crate forward, and the push back stops you cold."),
("end","Want to go again? Careful, because")]
out=[];tl=[];t=0.12
buf=[np.zeros(int(24000*t),dtype=np.float32)]
for k,s in L:
    a,sr=K.create(s,voice="af_heart",speed=1.1,lang="en-us")
    nz=np.where(np.abs(a)>.01)[0];a=a[max(0,nz[0]-400):nz[-1]+1200].astype(np.float32)
    g={"hook":.25,"end":.05,"trick":.7}.get(k,.45)
    tl.append((k,s,round(t,3),round(t+len(a)/sr,3)));buf+=[a,np.zeros(int(sr*g),dtype=np.float32)];t+=len(a)/sr+g
sf.write("voice.wav",np.concatenate(buf),24000);json.dump({"tl":tl,"dur":t},open("tl.json","w"))
for x in tl:print(x)
print(t)

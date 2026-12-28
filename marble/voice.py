import json,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
K=Kokoro("tts/model.onnx","tts/voices.bin")
L=[("hook","Same size. Same weight. Same hill. So why does one always win?"),
("r1a","Solid ball, against hollow ball."),("r1b","Solid wins, by a third of a second."),
("r2a","Solid disc, against a thin ring."),("r2b","The disc wins, by even more."),
("why","Here's the secret. The ring keeps its weight at the edge, so half its energy goes into spinning, not speed."),
("r3a","What if one ball is ten times heavier?"),("r3b","Perfect tie! Extra weight doesn't help."),
("r4a","Final race. Everybody, plus a magic ice block with zero friction."),("r4b","Ice wins! It never spins, so it all goes into speed."),
("end","So, who did you pick? Remember,")]
o={}
for k,s in L:
    a,sr=K.create(s,voice="af_bella",speed=1.12,lang="en-us")
    nz=np.where(np.abs(a)>.01)[0];a=a[max(0,nz[0]-300):nz[-1]+1000].astype(np.float32)
    sf.write(f"v_{k}.wav",a,sr);o[k]=(s,len(a)/sr);print(k,round(len(a)/sr,2))
json.dump(o,open("v.json","w"))

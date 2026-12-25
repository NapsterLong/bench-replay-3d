import numpy as np, json
from scipy.fft import rfft,irfft,next_fast_len
from scipy import signal
m=json.load(open('cache/probe.json'))
def loada(k):
 s=np.fromfile('cache/'+k+'.raw',np.float32)
 delta=float(m[k]['streams'][1].get('start_time',0))
 return np.pad(s,(max(0,int(delta*16000)),0))
def phat(a,b,lim=None):
 n=next_fast_len(len(a)+len(b)-1)
 s=rfft(b,n)*rfft(a,n).conj()
 s[:int(n*.012)]=0
 c=irfft(s/(abs(s)+1.e-5)**.88,n)
 if lim:c[lim:-lim]=0
 ix=np.argmax(abs(c))
 mx=c[ix]
 score=abs(mx)/np.std(c)
 c[max(ix-120,0):ix+121]=0
 return (ix if ix<len(b) else ix-n)/16000,round(float(score),2),round(float(mx/max(abs(c))),2)
out={}
for k in m:
 if k[0]=='2':continue
 a,b=loada(k),loada('2'+k[1:])
 off,pk,r=phat(a,b)
 oo=[]
 for i in range(max(0,-round(off*16000)), min(len(a),len(b)-round(off*16000))-55000,70000):
  j=i+round(off*16000)
  shift,s,h=phat(a[i:i+64000],b[j:j+64000],3200)
  oo.append([round(i/16000+2,3),round(shift*1000,1),round(s/5,1),h])
 print(k,'dt',round(off,5),'pk',pk,r,'local',oo)
 out[k[1:]]={'audio':off,'pk':pk,'ratio':r,'windows':oo}
json.dump(out,open('cache/audio.json','w'),ensure_ascii=False)

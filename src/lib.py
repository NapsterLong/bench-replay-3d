from bench_config import value as _param
import json,numpy as np, pathlib, os, sys, mmap
from pathlib import Path
names = _param('lib', 'names')
codes=['z','c']
pairs=[c+str(n) for n in range(1,6) for c in codes]
def cname(id):return names[codes.index(id[0])]+id[1]
def keyname(k):return k[-1]+cname(k)
def cam(k):
 if k[1]=='1':return ['A','B'][int(k[-1])-1]
 if k[1]=='2':return ['D','E'][int(k[-1])-1]
 return ('G' if k[:2]=='c3' else 'F') if k[-1]=='1' else ('J' if k[1]=='3' else 'K' if k[1]=='4' else 'L')
def typ(k):
 return ['a','b'][int(k[-1])-1] if k[1] in '12' else ['b','f'][int(k[-1])-1]
def dump(d,p):
 def default(v):return v.item() if isinstance(v,np.generic) else v.tolist()
 Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=1,default=default,allow_nan=False))
def read(p):return json.load(open(p))
class Video:
 def __init__(self,k):
  self.k=k;self.file='cache/'+keyname(k)
  with np.load(self.file+'.npz') as f:self.ts=f['times'];self.pos=f['pos']
  self.n=len(self.ts);self.dur=self.ts[-1]
  self.buf=None
 def frame(self,t):return int(np.abs(self.ts-t).argmin())
 def raw(self,i):
  if self.buf is None:
   with open(self.file+'.mjpeg','rb') as fh:self.buf=mmap.mmap(fh.fileno(),0,access=mmap.ACCESS_READ)
  return self.buf[self.pos[i]:self.pos[i+1]]
 def get(self,i,gray=False):
  import cv2
  return cv2.imdecode(np.frombuffer(self.raw(i),np.uint8),0 if gray else 1)
 def at(self,t,gray=False):return self.get(self.frame(t),gray)
 def __del__(self):
  if getattr(self,'buf',None) is not None:self.buf.close()
def aud(p):return read("cache/audio.json")[cname(p)]['audio']
def sheet(rows,name,cols=2,pad=0):
 import cv2
 w=max(i.shape[1] for i in rows)
 h=max(i.shape[0] for i in rows)
 out=np.zeros((((len(rows)+cols-1)//cols)*(h+pad),cols*(w+pad),3),np.uint8)
 for j,im in enumerate(rows):
  y,x=j//cols*(h+pad),j%cols*(w+pad)
  out[y:y+im.shape[0],x:x+im.shape[1]]=im
 cv2.imwrite('review/'+name+'.jpg',out,[cv2.IMWRITE_JPEG_QUALITY,96])
def drawgrid(im,step=50,off=0):
 import cv2
 a=im.copy()
 for x in range(0,im.shape[1],step):
  cv2.line(a,(x,0),(x,len(im)),(180,220,255),1)
  for y in range(0,len(im),250):
   cv2.putText(im,str(x),(x,y+11),0,.39,(50,180,255),1,cv2.LINE_AA)
 for y in range(0,len(im),step):
  cv2.line(a,(0,y),(im.shape[1],y),(180,220,255),1)
  for x in range(0,im.shape[1],350):
   cv2.putText(im,str(y+off),(x+4,y),0,.39,(20,160,255),1,cv2.LINE_AA)
 return cv2.addWeighted(a,.22,im,.78,0)
# Inspection windows on view 1 timeline; optimized boundaries from later tracking
windows = _param('lib', 'windows')
def wrange(k,add=0):
 s,e=windows[k[:2]];delta=aud(k[:2]) if k[2]=='2' else 0.
 return s+delta-add,e+delta+add

from bench_config import value as _param
from lib import *
import cv2
from scipy.ndimage import gaussian_filter1d,median_filter
from scipy import signal
import time
cv2.setNumThreads(1)
# Coordinates on 720x1280 PTS-preserving proxies. Selected representative frames and point windows.
# markers = cap, center of plate in B2 and F; templates chosen independently for each angle
frontSeeds = _param('track', 'frontSeeds')
sideSeeds = _param('track', 'sideSeeds')
def seed(k):
 p=k[:2]
 if typ(k)=='f':
  n=0 if p[1]=='3' else 56
  return ([150+n,458,368+n,770],frontSeeds[p],(46,47))
 if k[-2:]=='22':
  return ([15,466,217,843],sideSeeds[p],(47,56))
 if typ(k)=="a":
  return ([30 if p=="c1" else 160,448,693,1170],None,(0,0))
 if k[1]=='1':
  return ([0,398,198,860],None,(0,0))
 return ([0,304,280,834],None,(0,0))
def ellipse(t):
 if t=='a':cfg=[(20,19,.0),(22,21,.0),(21,18,.3),(21,18,-.3)]
 elif t=='b1':cfg=[(6.6,9.7,-.24),(7.4,9.9,.04),(8.3,11.6,.2),(6.3,10,.32)]
 else:cfg=[(9,12,.1),(9.4,12.7,-.36),(10.6,13.1,.35),(9.9,13,-.11)]
 out=[]
 for rx,ry,th in cfg:
  w=int(1.4*max(rx,ry))+2
  yy,xx=np.mgrid[-w:w+1,-w:w+1]
  dx=xx*np.cos(th)+yy*np.sin(th);dy=yy*np.cos(th)-xx*np.sin(th)
  r=np.sqrt((dx/rx)**2+(dy/ry)**2)
  d=.52+.44*np.exp(-((r-1.12)/.115)**2)-.51/(1+np.exp((r-.98)*30))
  out.append((d*255).astype('uint8'))
 return out
def filt(im):
 return cv2.addWeighted(im,1.5,cv2.GaussianBlur(im,(19,19),5),-.95,35)
def find(k):
 v=Video(k);rect,refs,sz=seed(k)
 a,b=wrange(k)
 ii=np.arange(v.frame(a),v.frame(b)+1,1 if k[2]=='1' else 2)
 t0=time.time()
 scl=.55 if typ(k)=='a' else .76 if refs is None else .45
 if refs is None:ts=ellipse('a' if typ(k)=='a' else 'b1' if k[1]=='1' else 'b')
 else:
  ts=[]
  for t,x,y in refs:
   ph=v.at(t+aud(k[:2]),True)
   ts.append(filt(ph)[y-sz[1]:y+sz[1]+1,x-sz[0]:x+sz[0]+1])
 mini=[]
 for temp in ts:
  h,w=temp.shape
  mini.append(cv2.resize(temp,(int(w*scl/2)*2+1,int(h*scl/2)*2+1),interpolation=cv2.INTER_AREA))
 candidates=[]
 x0,y0,x1,y1=rect
 for i in ii:
  im=v.get(i,True)
  if refs:im[y0-15:y1+15,:min(720,x1+18)]=filt(im[y0-15:y1+15,:min(720,x1+18)])
  crop=im[y0:y1,x0:x1]
  if x0==0:crop=cv2.copyMakeBorder(crop,0,0,18,0,cv2.BORDER_REPLICATE)
  tiny=cv2.resize(crop,None,fx=scl,fy=scl,interpolation=cv2.INTER_AREA)
  heat=np.full(tiny.shape,-1.0,np.float32)
  for temp in mini:
   ry,rx=np.array(temp.shape)//2
   cc=cv2.matchTemplate(tiny,temp,5)
   block=heat[ry:-ry,rx:-rx]
   np.maximum(block,cc,out=block)
  choices=[]
  for j in range(4):
   _,score,_,(x,y)=cv2.minMaxLoc(heat)
   choices.append([x0+(x+.5)/scl-.5-(18 if x0==0 else 0),y0+(y+.5)/scl-.5,score])
   radius=round((26 if refs else 18)*scl)
   heat[max(y-radius,0):y+radius+1,max(x-radius,0):x+radius+1]=-1
  candidates.append(choices)
 candidates=np.asarray(candidates)
 path=bestpath(candidates, 31 if typ(k)=='a' else 17)
 path,fmask=cleanup(path,typ(k)=='a',refs is not None)
 np.savez('cache/track'+k+'.npz',ind=ii,t=v.ts[ii],raw=candidates,xy=path,ok=fmask)
 print(k,len(ii),round(time.time()-t0,2),'s  valid',round(fmask.mean(),3),'range',np.round(np.percentile(path,[0,50,100],axis=0),1).tolist(),flush=True)
def bestpath(c,scale):
 n,j=c.shape[:2];bp=np.zeros((n,j),int)
 prev=0
 for i in range(n):
  if i>0:
   d=np.linalg.norm(c[i,None,:,:2]-c[i-1,:,None,:2],axis=-1)
   cost=prev[:,None]-np.minimum((d/scale)**1.65*.105,.48)
   bp[i]=np.argmax(cost,axis=0)
   prev=cost.max(axis=0)
  prev=prev+c[i,:,2]
 ids=np.zeros(n,int);ids[-1]=np.argmax(prev)
 for i in range(n-1,0,-1):ids[i-1]=bp[i,ids[i]]
 return c[np.arange(n),ids]
def cleanup(path,isa,refs):
 minsc=.62 if isa else .48 if not refs else .28
 ok=path[:,2]>minsc
 ix=np.arange(len(path))
 for thresh in [60,30,15,10]:
  xy=np.array([np.interp(ix,ix[ok],u[ok]) for u in path[:,:2].T]).T
  med=median_filter(xy,size=(5,1),mode='nearest')
  ok=ok&(np.linalg.norm(med-xy,axis=1)<thresh*(1.65 if isa else 1))
 speed=np.r_[0,np.linalg.norm(np.diff(xy,axis=0),axis=1)]
 breaks=np.where((speed> (40 if isa else 24)))[0]
 for ix1,ix2 in zip(breaks[:-1],breaks[1:]):
  if ix2-ix1<15:ok[ix1:ix2]=False
 for j in range(2):path[:,j]=np.interp(ix,ix[ok],path[ok,j])
 return path,ok
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(3) as ex:list(ex.map(find,sys.argv[1:] or [p+cam for p in ['z3','c3','z1','c1','z2','c2','z4','c4','z5','c5'] for cam in '12']))

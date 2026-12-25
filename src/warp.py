from refine import *
from scene import tr
from scipy.spatial.transform import Rotation
from functools import lru_cache
def transform(H,pts):
 xx=np.asarray(pts)
 H=np.asarray(H).reshape((-1,)+(1,)*(xx.ndim-2)+(3,3))
 v=(H[...,:2]@xx[...,None])[...,0]+H[...,2]
 return v[...,:2]/v[...,2:]
@lru_cache(None)
def motion(k):
 w=np.load('cache/motion'+k+'.npz')
 return w['t'],w['mat']
def warp(k,t,pts,inverse=False,raw=False):
 if k[1] not in '12' or k[-1]!='2' or raw:return pts
 tt,mat=motion(k); H=interp(tt,mat,t)
 if inverse:H=np.linalg.inv(H)
 return transform(H,pts)
def motiontrack(k):
 p=k[:2];start,end=clips[p];dt=aud(p)
 cam=cams()[k];f=cam[6]
 K=np.array([[f,0,360.],[0,f,640.],[0,0,1.]])
 inv=np.linalg.inv(K)
 file=Video(k)
 img=file.at(tr[p]+dt,True)
 mask=np.zeros_like(img);mask[32:1240,20:700]=1
 # reject athlete, bar sweep, feet, and traffic, keep supports to fit camera rotation
 mask[457:768,0:529]=0;mask[586:1099,340:670]=0
 mask[287:620,173:534]=0
 corners=cv2.goodFeaturesToTrack(img,620,.0055,12,mask=mask,blockSize=7)
 times=np.arange(start+dt-1.05,end+dt+.62,.115)
 report=[]
 def pts(x):return np.column_stack([x,np.ones(len(x))])@inv.T
 for tt in times:
  nextim=file.at(tt,True)
  q,st,e=cv2.calcOpticalFlowPyrLK(img,nextim,corners,None,winSize=(31,31),maxLevel=3)
  v=(st[:,0]>0)&(e[:,0]<11.)
  if v.sum()<16:continue
  x=corners[v,0].astype(float);y=q[v,0].astype(float)
  # Homography with robust support, then estimate rotation in normalised coordinates
  M,ok=cv2.findHomography(x,y,cv2.USAC_MAGSAC,2.,maxIters=800,confidence=.998)
  if ok is None or ok.sum()<12:continue
  xx=pts(x);yy=pts(y)
  xx/=np.linalg.norm(xx,axis=1,keepdims=True);yy/=np.linalg.norm(yy,axis=1,keepdims=True)
  wt=ok.ravel().astype(float)
  for i in range(3):
   A,B,C=np.linalg.svd((yy.T*wt)@xx)
   R=A@np.diag([1,1,np.linalg.det(A@C)])@C
   H=K@R@inv;H/=H[2,2]
   pr=transform(H,x)
   err=np.linalg.norm(pr-y,axis=1)
   wt=1/(1+(err/1.8)**2)**1.5
  # allow a modest residual 2D translation/scale if image stabilisation applies a crop
  good=err<3.5
  if good.sum()<10:continue
  corr,valid=cv2.estimateAffinePartial2D(pr[good],y[good],ransacReprojThreshold=1.4)
  if corr is not None and valid.sum()>23:
   aff=np.vstack([corr,[0,0,1.]])
   H=(.6*np.eye(3)+.4*aff)@H
  newerr=np.linalg.norm(transform(H,x)-y,axis=1)
  if newerr[good].size<20:continue
  report.append((tt,H,np.median(newerr[good]),int(good.sum()),np.median(np.linalg.norm(x[good]-y[good],axis=1))))
 t=np.array([el[0] for el in report])
 H=np.array([el[1] for el in report]);hh=H.copy()
 disp=transform(H,np.tile([360.,640.],(len(t),1)))-[360,640]
 dd=np.linalg.norm(disp-median_filter(disp,(7,1)),axis=-1)
 sel=(dd<3.5)&(np.abs(disp[:,0])<32)&(np.abs(disp[:,1])<34)
 H=interp(t[sel],H[sel],times)
 H=gf(median_filter(H,(3,1,1),mode='nearest'),.85,axis=0)
 dd=transform(H,np.tile([360.,640.],(len(H),1)))-[360,640]
 np.savez('cache/motion'+k+'.npz',t=times,mat=H,stabilized=dd,resid=np.array([el[2:] for el in report]))
 print(k,len(t),len(times),round(np.median([el[2] for el in report]),2),np.round(dd[::55],1).tolist(),flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(3) as ex:list(ex.map(motiontrack,['z12','c12','z22','c22']))

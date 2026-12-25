from warp import *
from camera_obs import obs
from functools import lru_cache
def depth(a,P):return np.asarray(P)@unpack(a)[0][2]+a[5]
def jac(f,u,z):
 x0=(u-[360,640])/f
 x,y=x0[...,0],x0[...,1]
 a0=np.ones_like(x);b0=x*0.;iz=1/z
 return f*np.stack([np.stack([iz,b0,-x*iz,-x*y,1+x*x,-y],-1),np.stack([b0,iz,-y*iz,-1-y*y,x*y,x],-1)],-2)
def estimate(k):
 p=k[:2];start,end=clips[p];dt=aud(p)
 a=cams()[k];f=a[6];file=Video(k);img=file.at(tr[p]+dt,True)
 mask=np.zeros_like(img)
 mask[40:440,12:705]=1;mask[1000:1255,12:705]=1
 if p=='c2':mask[1140:1255,93:620]=0
 cols=[obs[k][key] for key in ['bolt','pin','pt','foot','tip','pf']]
 for x,y in cols:cv2.circle(mask,(x,y),45,1,-1)
 corners=cv2.goodFeaturesToTrack(img,690,.004,13,mask=mask,blockSize=7)
 u=corners[:,0].astype(float)
 y=u[:,1];x=u[:,0];C=center(a);rr=ray(a,u)
 z=np.where(y>850,(-.94-C[1])/rr[:,1],(2.8-C[1])/rr[:,1])
 z=np.clip(z,1.1,15.)
 z=depth(a,C+rr*z[:,None])
 z=np.where(((x<40)|(x>590))&(y<490),3.3,z)
 world=read('cache/scene.json')
 for tag in ['foot','bolt','pin','pt','pf','tip']:
  b=obs[k][tag];Q=np.array(world['pt' if tag=='pf' else tag])
  if tag=='pf':Q[0]*=-1
  z=np.where(np.linalg.norm(u-b,axis=1)<46,depth(a,Q),z)
 J=jac(f,u,z)
 tt=np.arange(start+dt-.92,end+dt+.56,.08)
 prior=np.diag(1./np.array([.012,.06,.013,.015,.016,.010])**2)
 results=[]
 for t0 in tt:
  target=file.at(t0,True)
  dst,st,err=cv2.calcOpticalFlowPyrLK(img,target,corners,None,winSize=(25,25),maxLevel=3)
  move=dst[:,0]-u
  sel=(st[:,0]>0)&(err[:,0]<14.)&(np.linalg.norm(move,axis=1)<45)
  X=J[sel].reshape(-1,6);b=move[sel].ravel()
  wt=1./np.sqrt(1.+(err[sel,0]/7)**2)
  v0=wt.copy();beta=np.zeros(6)
  for th in [8,3.,1.7,1.15,1.,1.,.95]:
   W=X.T*np.repeat(wt,2)
   beta=np.linalg.solve(W@X+prior*2.,W@b)
   res=np.linalg.norm((X@beta-b).reshape(-1,2),axis=1)
   wt=v0/(1.+(res/th)**2)
  results.append((t0,beta,np.median(res),np.sum(res<2.),np.median(np.linalg.norm(move[sel],axis=1))))
 T=np.array([l[0] for l in results]);betas=np.array([l[1] for l in results]);stats=np.array([l[2:] for l in results])
 valid=(stats[:,1]>30)&(np.abs(betas[:,1])<.075)
 best=gf(median_filter(interp(T[valid],betas[valid],T),(5,1),mode='nearest'),1.15,axis=0)
 np.savez('cache/extrinsic'+k+'.npz',t=T,bt=best,stats=stats)
 print(k,'med',np.median(stats,axis=0).round(2),'valid',valid.sum(),len(T),'mm/mrad',np.round(best[::80]*1000,1),flush=True)
@lru_cache(None)
def loadmotion(k):
 p=np.load('cache/extrinsic'+k+'.npz')
 return p['t'],p['bt']
def adjustcam(k,a,t,uv,z=None,inverse=False):
 if k[1] not in '12' or k[2]!='2':return uv
 tt,bt=loadmotion(k)
 b=interp(tt,bt,t)
 if z is None:z=np.full(uv.shape[:-1],a[5])
 b=b.reshape((len(b),)+(1,)*(uv.ndim-2)+(6,1))
 return uv+(jac(a[6],uv,z)@b)[...,0]*(-1 if inverse else 1)
def pjtime(k,a,t,P):
 return adjustcam(k,a,t,pj(a,P),depth(a,P))
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(3) as ex:list(ex.map(estimate,['z12','c12','z22','c22']))

from bench_config import time_mask as _mask, value as _param
from barfit import *
from warp import warp
from bodydata import load
def fixed(k):
 t,f=cleanfeatures(k)
 f[:,:,:2]=warp(k,t,f[:,:,:2],True)
 return t,f
def linear(k,D,t,sh):
 L=linefeatures(k,t,sh)
 front=typ(k)=='f'
 points=np.stack([L[:,0:2],L[:,0:2]+L[:,2:4]*80],axis=1)
 points=warp(k,t+(sh if k[-1]=='2' else 0),points,True)
 dx,dy=(points[:,1]-points[:,0]).T
 N=unit(np.stack([-dy,dx],axis=-1))
 score=np.clip((L[:,4]-(200 if front else 82))/(230 if front else 138),0.,1.)
 score[_mask(t,_param('barfit','excluded').get(k,[]))]=0
 # top specular ridge tends to lie above shaft midline
 offset=1.12 if front else 1.05
 point=points[:,0]+offset*N
 xp=np.array([.235,-.235] if front else [.18,-.18])
 wt=score[:,None,None]*np.ones((1,2,1))/(1.10 if front else 1.7)
 return (D[k],xp,point[:,None,:],wt,N)
def make(p,D=None,shift=None,style='full',smooth=1.,pen=(.039,1.,1.,.046,.053),data=None):
 D=D or cams();sh=sync(p) if shift is None else shift
 t,S=load(p,'bar0')
 data=data or (fixed(p+'1'),fixed(p+'2'))
 bn=bund(p,D,t,sh,data,'mid')
 if style=='full':
  for j in '12':
   if typ(p+j)!='a':bn.append(linear(p+j,D,t,sh))
 s=fit(S,bn,smooth=smooth,prior=pen)
 return t,s,bn
def calcerr(s,b):
 a,x,xy,w,*L=b
 diff=xy-project(a,s,x)
 if L:return np.sum(diff*L[0][:,None,:],axis=-1)
 return np.linalg.norm(diff,axis=-1)
if __name__=='__main__':
 D=cams()
 for p in pairs:
  t,s,bn=make(p,D)
  print(p,'pos',np.round(np.percentile(s,[1,99],axis=0),3).ravel(),'rackend',s[-1].round(3),'top',np.round(np.max(abs(np.diff(s,axis=0))*30,0),2))
  err(s,bn[:2])
  for b in bn[2:]:
   dist=calcerr(s,b);v=b[3][...,0]>.1;print('line',np.percentile(dist[v],[2,50,98]).round(1))
  np.savez('cache/bar2'+p+'.npz',t=t,s=s)

from dynbar import *
from movecam import adjustcam,depth,pjtime
from functools import lru_cache
from scipy.ndimage import gaussian_filter1d
# Refine clip margins after inspecting first and last contacts with rack
from bench_config import section as _section, time_mask as _time_mask
_config = _section('bar3')
span = {**clips, **_config["span"]}

def grid(p):
 a,b=span[p]
 return a+np.arange(round((b-a)*30)+1)/30.
def deskew(k,t,sh,D,s):
 a=D[k]
 f=cleanfeatures(k)
 if k[1] in '12' and k[2]=='2':
  x,sigma=barobs(k)
  wa=interp(t+sh,s,f[0])
  q=poseof(wa,np.asarray(x))
  f[1][:,:,:2]=adjustcam(k,a,f[0],f[1][:,:,:2],depth(a,q),True)
 return f
def straight(k,D,t,sh,S):
 L=linefeatures(k,t,sh)
 front=typ(k)=='f'
 pp=np.array([.23,-.23])
 a=D[k]
 tx=t+(sh if k[-1]=='2' else 0)
 P=poseof(S,pp)
 press=pjtime(k,a,tx,P)
 press[:,:,1]=L[:,1,None]+L[:,3,None]/L[:,2,None]*(press[:,:,0]-L[:,0,None])
 points=adjustcam(k,a,tx,press,depth(a,P),True)
 dx,dy=(points[:,1]-points[:,0]).T
 N=unit(np.stack([-dy,dx],axis=-1))
 z=np.clip((L[:,4]-(190 if front else 92))/(230 if front else 138),0.,1.)
 z[_time_mask(t,_config['shaft'].get(k, []))]=0
 err=np.abs(np.sum((pj(a,P)-points)*N[:,None,:],axis=2)).mean(1)
 z[(err>22)&(z<.68)]=0
 offset=1.1 if front else 1.1
 points=points+offset*N[:,None,:]
 wt=z[:,None,None]*np.ones((1,2,1))/(1.14 if front else 1.86)
 return (a,pp,points,wt,N)
def rackextra(p,t,s):
 # When a passerby covers one view, do not let a false detection override the visible view.
 # Apply weak leveling during the short re-rack interval only.
 x=np.zeros((len(t),3,2));w=np.zeros_like(x);y0=.0716 if p[0]=='c' else 0.
 if p not in _config["rack"]:return []
 a0,b=_config["rack"][p]
 # Pseudo-observation uses a weak planar estimate of rod at this point, constrained by the visible side
 a=cams()[p+'1'];ax=nominal(p+'1')
 xplus=capdev(pj(a,s[:,:3]+axis(s)*ax),a,ax)
 xplus[:,0]=0
 # orthographic constraint, using translation in local camera space with large depth
 ortho=np.array([0.,0.,0.,0.,0.,1000.,1000.,0.])
 x=pj(ortho,xplus[:,None,:]+np.array([[-1.1,0,0],[0,0,0],[1.1,0,0]]))
 factor=np.clip((t-a0)*7,0.,1.)
 w[:,:,:]=factor[:,None,None]/.04
 # Only static after settling on the hooks.
 plank=np.c_[s[:,0]*0.,s[:,0]*0.+y0,s[:,0]*0.]
 ortho2=np.array([np.pi/2,0,0,0,0,1000.,1000.,0.])
 x2=pj(ortho2,plank[:,None,:]+np.array([[-1.1,0,0],[0,0,0],[1.1,0,0]]))
 w2=np.clip((t-b)*6,0,1)[:,None,None]*np.ones_like(w)/.014
 return [(ortho,np.array([-1.1,0,1.1]),x,w),(ortho2,np.array([-1.1,0,1.1]),x2,w2)]
def configure(p,D,t,s0,sh,style='full'):
 data=(deskew(p+'1',t,sh,D,s0),deskew(p+'2',t,sh,D,s0))
 bn=bund(p,D,t,sh,data,'mid')
 for j in '12':
  k=p+j; a,x,xy,w=bn[int(j)-1]
  for lo,hi,feature,factor in _config['masks'].get(k,[]):
   which=slice(None) if feature is None else feature
   w[_time_mask(t,[(lo,hi)]),which,:]*=factor
  if typ(k)=='b':
   # Lower weight for foreshortened far hub while retaining its independent lateral coordinate.
   w[:,2,1]*=.86
   if k[1]=='1':w[:,1,:]*=.72
   if k=='z12':w[:,0,:]*=.85
  if typ(k)!='a' and style=='full':bn.append(straight(k,D,t,sh,s0))
 return bn+rackextra(p,t,s0)
def runfinal(p,D=None,delta=0,style='full',smooth=1.,s0=None):
 D=D or cams();t=grid(p);sh=sync(p)+delta
 if s0 is None:
  t0,W=load(p,'bar2')
  s0=interp(t0,W,t)
 bn=configure(p,D,t,s0,sh,style)
 s=fit(s0,bn,prior=(.028,1.,1.,.04,.047),smooth=smooth)
 return t,s,bn
def report(p,D,t,s,bn):
 print(p,'n=',len(t),'start',np.round(s[0],3),'end',np.round(s[-1],3),'X range',np.round(np.percentile(s[:,0],[1,99]),3),'tilt extrema',np.round(np.percentile(s[:,3:],[1,99],axis=0)*57.3,1).ravel())
 err(s,bn[:2])
 for b in bn[2:]:
  if len(b)==4:continue
  dist=calcerr(s,b);v=b[3][...,0]>.1;print('line',np.percentile(dist[v],[2,50,98]).round(1))
def run():
 D=cams()
 for p in pairs:
  t,s,bn=runfinal(p,D)
  report(p,D,t,s,bn)
  np.savez('cache/bar3'+p+'.npz',t=t,s=s)
if __name__=='__main__':run()

from feature import *
from scipy.linalg import solveh_banded
from scipy.signal import find_peaks
from scipy.optimize import minimize_scalar
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-9)
def axis(s):return unit(np.concatenate((np.ones((*s.shape[:-1],1)),s[...,3:5]),axis=-1))
def poseof(s,x):
 return s[...,None,:3]+axis(s)[...,None,:]*np.asarray(x)[...,None]
def barobs(k):
 # dist along rigid rod, uncertainty in pixels conditional on seeing the feature
 if typ(k)=='a':return [-1.1,0,0],[1.55,999.,999.]
 if typ(k)=='f':return [1.1,.689,0],[2.5,3.9,999.]
 return [1.1,.721 if k[1]=='2' else .711,-.683],[999. if k[1]=='2' else 1.75,2.85 if k[1]=='2' else 3.6,3.25]
def cleanfeatures(k):
 d=np.load('cache/feat'+k+'.npz')
 t=d['t'];f=d['obs'].copy()
 xcoord,sigmas=barobs(k)
 arr=f.copy()
 for j,sigma in enumerate(sigmas):
  if sigma>100:continue
  xy=f[:,j,:2];q=f[:,j,2]
  thresh=.42 if j!=2 else .33
  if j==1 and k[1]=='1':thresh=.30
  if j==0 and typ(k)=='a':thresh=.62
  mask=(q>thresh)&(xy[:,0]>1)&(xy[:,0]<719)&(xy[:,1]>255)&(xy[:,1]<1200)
  if mask.sum()==0:continue
  maxerr=(16 if j==0 and typ(k)=='a' else 8)
  for t0 in [2.,1.,.62]:
   v=interp(t[mask],xy[mask],t)
   err=np.linalg.norm(v-median_filter(v,(5,1),mode='nearest'),axis=-1)
   mask &= err<maxerr*t0
  if j==0 and typ(k)=='b':
   tc,c,ok=precompute(k);mask &= ok
  from bench_config import value
  if k in value('other','clean'):
   lo,hi=value('other','clean')[k]
   mask&=(t<lo)|(t>hi)
  # Check against tentative cap in projection, eliminate false maxima on obstruction.
  if j==0 and typ(k)=='f':
   tc,c,ok=precompute(k)
   mask&= (np.linalg.norm(xy-c,axis=1)<17)| (q>.57)
  xy2=interp(t[mask],xy[mask],t)
  arr[:,j,:2]=gf(xy2,.6 if j==0 else .85,axis=0)
  arr[:,j,2]=np.clip(q/.68,.34,1.)*mask
 return t,arr
def shiftfit(p,D,aa,bb):
 t,A=aa;u,B=bb
 a,b=D[p+'1'],D[p+'2']
 jj=1 if p[1]=='2' else 0
 y=capdev(A[:,0,:2],a,nominal(p+'1'))[:,1]
 z=capdev(B[:,jj,:2],b,nominal(p+'2'))[:,1]
 if p[1] in '12':
  # estimate the left end independently from the far/near disk on the oblique camera;
  # use only for the temporal cue
  z=capdev(B[:,2,:2],b,-.683)[:,1]
  jj=2
 ty,tz=gf(y,2.0,order=1)*30,gf(z,2.0,order=1)*30
 valid1=(gf((A[:,0,2]>.2)*1.,3)>.89)&(np.abs(ty)<1.6)
 valid2=(gf((B[:,jj,2]>.2)*1.,3)>.89)&(np.abs(tz)<1.6)
 lo,hi=clips[p]
 def score(d,low=lo+.75,high=hi-.6):
  mask=valid1&(t>low)&(t<high)&(np.interp(t+d,u,valid2*1.,left=0.,right=0.)>.95)
  if mask.sum()<30:return 0
  t1=ty[mask];t2=np.interp(t[mask]+d,u,tz)
  # robust normalization to reduce the influence of occlusions
  return np.corrcoef(np.clip(t1,-.8,.8),np.clip(t2,-.8,.8))[0,1]
 def best(a,b):
  dd=aud(p)+np.arange(-.24,.091,.002)
  s=np.array([score(v,a,b) for v in dd])
  ii=np.argmax(s)
  return round(float(dd[ii]),6),round(float(s[ii]),4)
 mid=(lo+hi)/2
 q=[best(lo+.6,hi-.65),best(lo+.6,mid),best(mid,hi-.65)]
 return q
def project(a,s,x,jac=False):
 Q=poseof(s,x);R,t,f,r=unpack(a)
 z=Q@R.T+t;uv=z[...,:2]/z[...,2:]
 sc=(1.+np.sum(uv**2,axis=-1,keepdims=True)*r)
 xy=f*uv*sc+[360.,640.]
 if not jac:return xy
 G=R[:2,:]-uv[...,None]*R[2,:]
 G=(G*sc[...,None]+(2*r*uv[...,None])*(uv[...,None]*G).sum(axis=-2,keepdims=True))*(f/z[...,2:,None])
 u=axis(s)
 ds=(np.eye(3)[None,:,:]-u[:,:,None]*u[:,None,:])[:,:,1:]*u[:,0:1,None]
 G=np.concatenate([G,(G@ds[:,None])*np.asarray(x)[None,:,None,None]],axis=3)
 return xy,G
def bandSolve(H,step,s,pen1,pen2):
 n,m=s.shape
 mat=np.zeros((2*m+1,n*m))
 for j in range(m):
  mat[j].reshape(n,m)[:,:m-j]=np.diagonal(H,offset=j,axis1=-2,axis2=-1)
 b=step.copy()
 for pens,T in [(np.asarray(pen1)**2,[-1,1]),(np.asarray(pen2)**2,[1,-2,1])]:
  n0=n-len(T)+1
  delta=sum(c*s[j:j+n0] for j,c in enumerate(T))*pens
  for j,c in enumerate(T):
   b[j:j+n0]-=c*delta
   for l in range(j,len(T)):mat[(l-j)*m].reshape(n,m)[j:j+n0]+=c*T[l]*pens
 return solveh_banded(mat,b.ravel(),lower=True,overwrite_ab=True,overwrite_b=True,check_finite=False).reshape(n,m)
def compose(p,D,t,shift,aa,bb,extra=None):
 bundles=[]
 for j,(tt,xx) in enumerate([aa,bb]):
  k=p+str(j+1);a=D[k];tx=t+(shift if j==1 else 0)
  f=interp(tt,xx,tx)
  x,sig=barobs(k)
  weight=f[:,:,2:]/np.array(sig)[None,:,None]
  weight[:,np.array(sig)>100]=0.
  weight=np.broadcast_to(weight,f[:,:,:2].shape).copy()
  if typ(k)=='b':weight[:,2,0]*=.87
  bundles.append((a,np.array(x),f[:,:,:2],weight))
 if extra is not None:bundles.extend(extra)
 return bundles
def fit(s0,bundles,prior=(.052,1.,1.,.044,.06),smooth=1.,steps=12,robust=True,full=False):
 n=len(s0)
 s=s0.copy()
 for it in range(steps):
  H=np.zeros((n,5,5));b=np.zeros((n,5))
  cost=[]
  for a,x,xy,w,*nrm in bundles:
   pred,G=project(a,s,x,True)
   err=(xy-pred)
   if nrm:
    N=nrm[0][:,None,:]
    err=np.sum(err*N,axis=2,keepdims=True)
    G=np.sum(G*N[...,None],axis=2,keepdims=True)
   GN=G.reshape(n,-1,5)
   rw=w*w
   thr=2.2 if it>2 else 4.3
   if robust:
    rw/=np.sqrt(1+(err*w/thr)**2)
   W=GN.transpose(0,2,1)*rw.reshape(n,1,-1)
   H+=W@GN
   b+=(W@err.reshape(n,-1,1))[:,:,0]
   cost.append(err)
  H+=np.diag(1./np.array(prior)**2)
  b-=s/(np.array(prior)**2)
  dx=bandSolve(H,b,s,np.array([210,27,75,195,208])*smooth,np.array([600,185,305,630,660])*smooth)
  s+=dx
  if np.max(np.abs(dx))<.000012:break
 return (s,cost) if full else s
def sample(p,shift,D=None,data=None,extra=None,**kwargs):
 D=D or cams()
 aa,bb=data or (cleanfeatures(p+'1'),cleanfeatures(p+'2'))
 t0,t1=clips[p];t=t0+np.arange(round((t1-t0)*30)+1)/30.
 tu,m,u=startpose(p,D)
 s=interp(tu,np.c_[m,u[:,1:]],t)
 bn=compose(p,D,t,shift,aa,bb,extra)
 return t,fit(s,bn,**kwargs),bn
def err(s,bn):
 for a,x,xy,w in bn:
  dd=np.linalg.norm(xy-project(a,s,x),axis=-1)
  print('  ',['%d:%0.1f,%0.1f,%0.1f(%d)'%(i,*np.percentile(dd[v,i],[50,90,99]),(dd[v,i]>20).sum()) for i,v in enumerate((w[:,:,0]>0).T) if np.any(v)])
def test():
 D=cams();dct={}
 for p in pairs:
  aa,bb=cleanfeatures(p+'1'),cleanfeatures(p+'2')
  q=shiftfit(p,D,aa,bb);dt=q[0][0]
  dct[p]=dict(log=q,dt=dt,audio=aud(p))
  t,S,B=sample(p,dt,D,(aa,bb))
  np.savez('cache/bar0'+p+'.npz',t=t,s=S)
  bot=find_peaks(-S[:,1],distance=45,prominence=.12)[0]
  print(p,'diff',round(dt-aud(p),4),'corr',q[0][1],'halves',np.round([q[1][0]-dt,q[2][0]-dt],4),len(bot),'t',t[bot].round(1),'minmax',np.round(np.percentile(S,[1,99],axis=0),3).ravel(),'acc',np.max(np.abs(np.diff(S,n=2,axis=0)),axis=0).round(4),flush=True)
  err(S,B)
 dump(dct,'cache/timing.json')
if __name__=='__main__':test()

"""Additional check from plate rim gradients, independent of the templates on the interior of the disc."""
from bar3 import *
from bodycheck import poseview
from scipy.ndimage import gaussian_filter1d
def rings(k,D,t,S):
 a=D[k];p=k[:2];sub=typ(k)
 tx=t+(sync(p) if k[-1]=='2' else 0)
 sign=-1. if sub=='a' else 1.
 xm=.705 if p[1]!='2' else .71
 wd=.011 if p[1]!='2' else .021
 xs=np.array([sign*xm,-sign*xm])
 NN=80
 phi=np.arange(NN)/NN*2*np.pi
 unitv=np.column_stack([np.cos(phi),np.sin(phi)])
 u=axis(S)
 v=unit(np.cross(u,[0.,0.,1.]))
 z=np.cross(v,u)
 rad=.1517*(v[:,None,:]*np.sin(phi)[None,:,None]+z[:,None,:]*np.cos(phi)[None,:,None])
 xyz=poseof(S,xs)
 center2=pjtime(k,a,tx,xyz)
 # The projected perimeter of the full plate is the outer envelope of the front and rear circles.
 pt=xyz[:,:,None,None,:]+rad[:,None,None,:,:]+(wd*u[:,None,None,None,:])*np.array([-1.,1.])[None,None,:,None,None]
 p2=pjtime(k,a,tx,pt)
 # support functions along 80 image normals
 r=np.einsum('nspkd,kd->nspk',p2[:,:,:,:1,:],unitv) if False else None
 # sample analytic conic from local orthogonal basis and choose supporting ray
 centered=p2-center2[:,:,None,None,:]
 s1=centered[...,0,:];s2=centered[...,NN//4,:]
 dot1=s1@unitv.T;dot2=s2@unitv.T
 headings=np.arctan2(dot2,dot1)
 # Use all sampled circle values for exact support without a fragile weak perspective assumption
 out=[]
 for idx in range(0,len(p2),100):
  C=centered[idx:idx+100]
  c=C.reshape(len(C),2,-1,2)
  d0=c@unitv.T
  sel=np.argmax(d0,axis=2)
  q=np.take_along_axis(c,sel[...,None],axis=2)
  out.append(q)
 Q=np.concatenate(out)
 pt2=Q+center2[:,:,None,:]
 return xs,unitv,center2,pt2
def pr(k):
 p=k[:2];D=cams();t,S,X=poseview(p,'final')
 v=Video(k);tq=t+(sync(p) if k[-1]=='2' else 0)
 xs,N,O,Q=rings(k,D,t,S)
 zvals=np.arange(-19,19.1,.75,dtype=np.float32)
 allvals=[]
 for i,t0 in enumerate(tq):
  im=v.at(t0,True)
  mp=Q[i,:,:,None,:]+zvals[:,None]*N[None,:,None,:]
  samples=cv2.remap(im,mp.reshape(len(xs)*len(N),-1,2).astype('float32'),None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
  allvals.append(samples.reshape(len(xs),len(N),-1))
 np.savez('cache/contour'+k+'.npz',t=t,raw=allvals,x=xs,obs=O,z=zvals)
 print(k,flush=True)
def fitcirc(k):
 d=np.load('cache/contour'+k+'.npz')
 raw=d['raw'].astype('float32')
 zs=d['z'][1:-1]
 N=raw.shape[2];phi=np.arange(N)/N*2*np.pi
 dx=np.cos(phi);dy=np.sin(phi)
 mat=np.stack([dx,dy,np.ones_like(dx)],-1)
 # Seek consistent radial shifts: edge gradient support and narrow light rim
 A=abs(raw[...,2:]-raw[...,:-2])
 crisp=raw[...,1:-1]-.5*(raw[...,2:]+raw[...,:-2])
 score=(np.minimum(A,125.)+.60*np.clip(crisp,0.,110))
 score*=1./(24.+np.max(score,axis=-1,keepdims=True))
 # Robust alignment by annealed mean shift in a local displacement search
 b=np.zeros((*raw.shape[:2],3))
 for h in [9.,8.,7.,6.,5.,4.,3.5,3.1,2.7,2.3,2.,1.9,1.85]:
  res=zs-np.einsum('ndi,ki->ndk',b,mat).astype('float32')[...,None]
  wt=score*np.exp(-.5*(res/h)**2)
  idx=np.argmax(wt,axis=-1)
  strength=np.take_along_axis(wt,idx[...,None],axis=-1)[...,0]
  w=np.clip((strength-.28)/.53,0.,1.)**1.7
  H=mat.T@(w[...,None]*mat)+np.diag([.28,.28,.68])
  rhs=(w*zs[idx])@mat
  b=np.linalg.solve(H,rhs[...,None])[...,0]
 # Estimate support on opposed parts of the circumference
 C=np.sqrt(np.maximum(0.,np.linalg.det(H)))**(2/3)
 return b,C
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(3) as pool:list(pool.map(pr,[p+j for p in pairs for j in '12']))

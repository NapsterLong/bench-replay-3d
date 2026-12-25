"""Final comparison, strengthen the alternative optical cue only where a single disc contour is separable."""
from compare_rim import *
from fitbody import optical,parameters
from consistency import angles,rep_bounds
from scipy.ndimage import median_filter

def discsolve(p,D,s0,t,dt=0.):
 B=configure(p,D,t,s0,sync(p)+dt)
 if p[1] in '12':return s0.copy() if dt==0. else fit(s0,B,prior=(.028,1.,1.,.04,.047))
 # Body-side and foot-end arrangement. The same sleeve shows on both cameras.
 # The fitted shift and support scores come from the independent rim pass around the previous solution.
 other=[]
 for j in '12':
  k=p+j;a=D[k]
  adj=np.load('cache/rim'+k+'.npz')
  xs=np.asarray([.705,-.705])
  disp=adj['shift'];Q=adj['weight']
  # Reject ambiguous or incompatible radii. We do not model the dark cover of the opposite plate in F.
  wt=np.clip((Q-8.)/10.,0.,1.)*np.clip((6.-np.abs(disp[:,:,2]))/3.,0.,1.)
  if j=='2':wt[:,1]=0.
  wt*=visweight(k,t)[:,None]
  correction=gf(median_filter(disp[:,:,:2],(3,1,1),mode='nearest'),1.2,axis=0)
  goal=pj(a,poseof(s0,xs))+correction
  if j=='2' and dt:
   goal=interp(t,goal,t+dt);wt=interp(t,wt,t+dt)
  wt/=np.array([2.75,4.2])
  other.append((a,xs,goal,wt[:,:,None]*np.ones((1,1,2))))
 # Suppress strong interior correlation inconsistent with the rigid rod.
 for b in B[:2]:
  if len(b[1])<3:continue
  err=np.linalg.norm(project(b[0],s0,b[1])-b[2],axis=-1)
  b[3][:,2]*=np.clip(13./np.maximum(1.,err[:,2,None])-.35,.15,1.)
  if typ(p+('1' if b is B[0] else '2'))=='f':
   b[3][:,0]*=np.where(err[:,0,None]>12.,.26,1.)
 return fit(s0,B+other,prior=(.028,1.,1.,.04,.047),smooth=1.13)
def discpose(p):
 t,s,x=poseview(p,'final')
 S=discsolve(p,D,s,t)
 if p[1] in '12':
  np.savez('cache/disc'+p+'.npz',t=t,s=s,X=x)
  return
 # reuse measured grip dimensions and the same anatomical model; change only the rod tracking
 lens=parameters(p,4)
 root,Pel,tri=mkroot(p,D,t,S)
 B=collect(p,t,D)
 A,H=arms(p,t,D,B,root,S,optical(p,D,t),lens)
 W=H+lens[2]*unit(A[:,2:]-H)
 head=gf(A[:,:2].mean(1),5.,axis=0);head[:,2]+=.182;head[:,1]=PAD+.096
 X=np.concatenate([A,W,x[:,6:12],H,head[:,None]],axis=1)
 np.savez('cache/disc'+p+'.npz',t=t,s=S,X=X)
def describe(p,mode):
 t,s,x=poseview(p,mode)
 check=norm(np.subtract(*check_manual(p,mode)))
 aa=angles(x)
 ang=np.percentile(abs(np.diff(aa,n=2,axis=0)),[95,99.5])
 jerk=norm(np.diff(s[:,:3],n=3,axis=0))*30**3
 ds=np.abs(np.diff(s,axis=0))*30
 return [check[:,:2].mean(),np.nanmean(check[:,2:]),np.percentile(jerk,95),*ang,np.max(ds[:,2]),len(rep_bounds(t,s))]
def reportall():
 out={}
 for p in pairs[4:]:
  r1=describe(p,'final');r2=describe(p,'disc')
  out[p]=[r1,r2]
  print(p,'grip elbow j95 d2theta95,99 zmax rep',np.round(r1,2),np.round(r2,2))
 for label,ps,ex in [('pilot',pairs[:6],False),('extension',pairs[6:],False),('additional',pairs[6:],True)]:
  print(label,score(ps,'disc',ex))
 x=np.array(list(out.values()));print('overall',np.round(x.mean(axis=0),2));dump(out,'cache/discexp.json')
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(3) as pool:list(pool.map(discpose,pairs))
 reportall()

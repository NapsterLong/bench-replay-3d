from contour import *
from bodycheck import *
from grade import *
def apply(p,D,t,s):
 bn=configure(p,D,t,s,sync(p))
 ext=[]
 for j in '12':
  k=p+j;a=D[k]
  dd=np.load('cache/rim'+k+'.npz')
  r=np.load('cache/contour'+k+'.npz')
  xs=r['x'];pt=pj(a,poseof(s,xs))
  wt=np.clip((dd['weight']-8.)/11.,0.,1.)
  wt*=np.clip((7.-abs(dd['shift'][:,:,2]))/5,0.,1.)
  if typ(k)=='f':wt[:,1]=0.
  from bench_config import time_mask, value
  wt[time_mask(t,value("other","rim_exclusions").get(k,[]))]=0
  adj=gf(dd['shift'][:,:,:2],1.3,axis=0)
  wt=wt/np.array([2.7,4.2])
  ext.append((a,xs,pt+adj,wt[:,:,None]*np.ones((1,1,2))))
 # the template at the far plate can lock onto a printed numeral as it rotates
 for b in bn[:2]:
  if len(b[1])<3:continue
  err=np.linalg.norm(project(b[0],s,b[1])-b[2],axis=-1)
  b[3][:,2]*=np.where(err[:,2,None]>11,.12,1)
 sol=fit(s,bn+ext,prior=(.028,1.,1.,.04,.047),smooth=1.)
 return sol,ext
def show(p):
 t,s,x=poseview(p,'final')
 alt,extra=apply(p,D,t,s)
 # Check whether the separate silhouette observation improves held-out pixels
 result=[]
 for b in [s,alt]:
  grip0=grip(p)
  q=poseof(b,grip0)
  k=p+'2';v=Video(k)
  times=evaltimes[p]
  tx=np.array([v.ts[v.frame(z+sync(p))] for z in times])
  xy=pjtime(k,D[k],tx,interp(t,q[:,::-1],tx-sync(p)))
  gt=np.array([ms[:2] for ms in marks[p]])+np.array(offset(p))
  g=np.mean(norm(xy-gt))
  cap0,target=check_cap(p)
  k=p+'1';v=Video(k)
  tx=np.array([v.ts[v.frame(z)] for z in times])
  xu=pj(D[k],poseof(interp(t,b,tx),np.array([nominal(k)])))[:,0]
  c=np.mean(norm(xu-target))
  result.append([g,c])
 change=norm(s[:,:3]-alt[:,:3])*1000
 print(p,'A/B grip & cap',np.round(result,2).ravel(),'mm [50,90,99,max]',np.percentile(change,[50,90,99,100]).round(1),'max at',round(t[change.argmax()],2))
 return (np.array(result).ravel(),change)
if __name__=='__main__':
 r=[show(p) for p in pairs]
 print('overall',np.mean([x[0] for x in r],axis=0).round(3),'change',np.percentile(np.concatenate([x[1] for x in r]),[50,90,99]).round(1))

from bench_config import value as _param
from status import db
from calref import *
from scipy.ndimage import gaussian_filter1d as gf,median_filter
from scipy.interpolate import interp1d
from scipy.optimize import least_squares
cv2.setNumThreads(1)
# Initial hand-inspection masks for occlusions or shifts of the tracker. Only applied to the affected feature.
excludes = _param('refine', 'excludes')
# Full clips from still on rack to just after re-racking. start and end times on view 1.
clips = _param('refine', 'clips')
def refcam(k):
 if k[-1]=='1':return 'z'+min(k[1],'3')+'1'
 if k[1] in '12':return k
 return 'z'+min(k[1],'4')+'2'
def cams():
 D=read('cache/scene.json')
 # Approximate image displacement of corresponding static reference points.
 refs=read('cache/refs.json')
 out={}
 for p in pairs:
  for j in '12':
   k=p+j;ck=refcam(k)
   a=np.array(D[ck])
   delta=np.zeros(2)
   if k!=ck:
    Q=np.array(refs[k]);u=Q@[320,620,1]
    delta=u[:2]/u[2]-[320,620]
    if k[1:]=='52':delta+=[-4.5,-2.5]
   a[3:5]+=delta*a[5]/a[6]
   out[k]=a
 return out
def interp(t,y,tx):
 return interp1d(t,y,axis=0,bounds_error=False,fill_value=(y[0],y[-1]))(tx)
def coarse(k):
 p=k[:2]
 d=db(k)
 t=d['t']-(aud(p) if k[2]=='2' else 0)
 x=d['xy'][:,:2].copy()
 mask=d['ok'].copy()
 for a,b in excludes.get(k,[]):mask[(t>=a)&(t<=b)]=False
 for _ in range(3):
  x=interp(t[mask],x[mask],t)
  e=np.linalg.norm(x-median_filter(x,size=(5,1),mode='nearest'),axis=1)
  mask[e>(21 if typ(k)=='a' else 11)]=False
 # do not propagate strong outliers into next pass
 return t,gf(x,.75,axis=0),mask
def capdev(u,a,v,rad0=None):
 # X coordinate held in the nominal plane to initialize depth from image ray
 n=ray(a,u);c=center(a);return c+(v-c[0])/n[...,0:1]*n
def nominal(k):
 if typ(k)=='a':return -1.1
 if k[1:]=='22':return .724
 return 1.1
def initial(p,D,delta=0):
 k=p+'1';l=p+'2';a=D[k];b=D[l]
 t,xy,ok=coarse(k);tt,uv,good=coarse(l)
 t0,t1=clips[p];sel=(t>t0-.4)&(t<t1+.4)
 t=t[sel];xy=xy[sel];ok=ok[sel]
 uv=interp(tt,uv,t+delta);good=interp(tt,good*1.,t+delta)>.7
 # point-based approximate poses
 A=capdev(xy,a,nominal(k))
 B=capdev(uv,b,nominal(l))
 if p[1] in '12':
  mid=(A+B)/2;dir=(B-A)/(nominal(l)-nominal(k))
  dir[:,0]=1;dir/=np.linalg.norm(dir,axis=1,keepdims=True)
  mid=A+dir*1.1
  mid[:,0]=0.
 else:
  P=triang(a,b,xy,uv)
  P[:,0]=np.clip(P[:,0],1.03,1.17)
  mid=P-[1.1,0,0]
  dir=np.tile([1.,0.,0.],(len(t),1))
  mid[~good]=A[~good]-[1.1,0,0]
  mid[~ok]=B[~ok]-[1.1,0,0]
 return t,mid,dir,xy,uv,ok,good
if __name__=='__main__':
 D=cams()
 for p in pairs:
  t,M,U,xy,uv,ok,good=initial(p,D)
  print(p,'yrange,zrange',np.round(np.percentile(M[:,1:],[0,50,100],axis=0).ravel(),3).tolist(),'displacement peak',np.max(abs(np.diff(M,axis=0)),axis=0).round(3),'dir',np.max(abs(U[:,1:]),axis=0).round(3))
  for j in '12':
   k=p+j
   q1=ok if j=='1' else good
   bad=np.where(~q1)[0]
   print(k,[(float(round(t[g[0]],2)),float(round(t[g[-1]],2))) for g in np.split(bad,np.where(np.diff(bad)>1)[0]+1) if len(g)>4])

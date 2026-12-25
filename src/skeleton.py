"""Local multi-view inverse kinematics with robust image measurements in both portrait views."""
from bench_config import value as _param
from bar3 import *
from bodydata import *
from scipy.ndimage import uniform_filter1d
from functools import lru_cache
FLOOR = _param('skeleton', 'FLOOR')
PAD = _param('skeleton', 'PAD')
gpair = _param('skeleton', 'gpair')
def grip(p):
 a=np.load('cache/grip'+p+'.npz')['g']
 return np.array([np.median(z[z[:,1]>.32,0]) for z in a.transpose(1,0,2)])
def person(p):
 return np.array(gpair[p[0]])
def norm(x):return np.linalg.norm(x,axis=-1)
def tile(x,n):return np.broadcast_to(x,(n,)+np.shape(x)).copy()
def visweight(k,tm):
 w=np.ones(len(tm),float)
 for lo,hi in _param('skeleton','visibility').get(k,[]):
  w[np.logical_and(tm>=lo,tm<=hi)]=0.
 return w
def collect(p,t,D,hold=None):
 out=[]
 for j in '12':
  k=p+j
  pts=pose2(k,t)
  tx=t+(sync(p) if j=='2' else 0.)
  good=visweight(k,t)
  if hold is not None:
   for at in hold:good[abs(t-at)<.085]=0.
  # scores are peak logits, not probabilities
  scr=np.clip((pts[:,:,2]-1.25)/2.8,.09,1.)*good[:,None]
  uv=pts[:,:,:2]
  out.append((k,D[k],tx,uv,scr))
 return out
def projectj(a,Q):
 R,t,f,r=unpack(a)
 z=Q@R.T+t;uv=z[...,:2]/z[...,2:]
 sc=(1.+np.sum(uv**2,axis=-1,keepdims=True)*r)
 xy=f*uv*sc+[360.,640.]
 G=R[:2,:]-uv[...,None]*R[2,:]
 G=(G*sc[...,None]+(2*r*uv[...,None])*(uv[...,None]*G).sum(axis=-2,keepdims=True))*(f/z[...,2:,None])
 return xy,G,z[...,2]
class Block:
 def __init__(self,q):
  self.q=q
  self.n,self.k=q.shape[:2]; self.H=np.zeros((self.n,self.k*3,self.k*3));self.b=np.zeros((self.n,self.k*3))
  self.sub=[slice(h*3,h*3+3) for h in range(self.k)]
 def anchor(self,j,target,sigma,w=1.):
  dx=target-self.q[:,j]
  wt=np.broadcast_to((np.asarray(w)/np.asarray(sigma))**2,dx.shape)
  self.H[:,self.sub[j],self.sub[j]]+=np.eye(3)[None,:,:]*wt[:,:,None]
  self.b[:,self.sub[j]]+=dx*wt
 def link(self,i,j,l,sigma):
  D=self.q[:,i]-(self.q[:,j] if isinstance(j,int) else j)
  L=norm(D);v=D/np.maximum(L[:,None],1.e-6)
  wt=1/np.asarray(sigma)**2
  g=v[:,:,None]*v[:,None,:]*np.broadcast_to(wt,(self.n,))[:,None,None]
  rhs=v*((l-L)*wt)[:,None]
  I=self.sub[i];self.H[:,I,I]+=g;self.b[:,I]+=rhs
  if isinstance(j,int):
   J=self.sub[j];self.H[:,J,J]+=g;self.H[:,I,J]-=g;self.H[:,J,I]-=g;self.b[:,J]-=rhs
 def couple(self,i,j,target,sigma):
  diff=target-self.q[:,i]+self.q[:,j]
  mat=np.eye(3)[None,:,:]/np.asarray(sigma)**2
  r=diff/np.asarray(sigma)**2
  I=self.sub[i];J=self.sub[j]
  self.H[:,I,I]+=mat;self.H[:,J,J]+=mat;self.H[:,I,J]-=mat;self.H[:,J,I]-=mat;self.b[:,I]+=r;self.b[:,J]-=r
 def observe(self,j,k,a,t,uv,prec,floor=23.,rawpoint=None,der=1.):
  xx=self.q[:,j] if rawpoint is None else rawpoint
  pred,G,z=projectj(a,xx)
  pred=adjustcam(k,a,t,pred,z)
  e=uv-pred
  wt=np.broadcast_to(np.asarray(prec)**2,e.shape)/(1.+(norm(e)/floor)**2)[:,None]
  D=G*der
  W=D.transpose(0,2,1)*wt[:,None,:]
  I=self.sub[j]
  self.H[:,I,I]+=W@D;self.b[:,I]+=(W@e[:,:,None])[:,:,0]
 def step(self,vel,acc):
  return bandSolve(self.H,self.b,self.q.reshape(self.n,-1),np.repeat(np.asarray(vel),3),np.repeat(np.asarray(acc),3)).reshape(self.q.shape)
def mkroot(p,D,t,M):
 # estimate shoulder/crown/hip position on bench from leading/trailing lockouts and median 2-view measurements
 z=p[0]=='z'
 a,b=D[p+'1'],D[p+'2']
 top=M[:,1]>np.percentile(M[:,1],67)
 u=pose2(p+'1',t)[:,:,:2];v=pose2(p+'2',t)[:,:,:2]
 v=adjustcam(p+'2',b,t+sync(p),v,inverse=True)
 tri=triang(a,b,u,v)
 sd=np.median(tri[top,5:7],axis=(0,1))
 hd=np.median(tri[top,0],axis=0)
 hip=np.median(tri[top,11:13],axis=(0,1))
 xc=np.clip(.6*np.mean([hd[0],hip[0]])+.4*np.median(M[:,0]),-.022,.022)
 if p[1] in '12':xc=np.clip(.5*xc+.5*np.median(M[:,0]),-.022,.022)
 zc=np.clip(sd[2],-.188,-.131)
 # nose is a poor marker when hidden behind the bench. constrain head within the support
 cz=zc-.005
 Sh=np.array([xc,_param('skeleton','shoulders')[p[0]],cz])
 hip_y,hip_shift,hip_lo,hip_hi=_param('skeleton','pelvis')[p[0]]
 Pel=np.array([np.clip(hip[0],-.024,.024),hip_y,np.clip((hip[2]-hip_shift)*.5,hip_lo,hip_hi)])
 if p[1] in '12':Pel[0]=xc
 return Sh,Pel,tri
def lower(p,t,D,B,Pel,tri,zscale=1.):
 n=len(t);pp=person(p);wide=pp[4];thigh=pp[5];shin=pp[6];z=p[0]=='z'
 baseK=np.array(_param('skeleton','baseK')[p[0]])
 baseA=np.array(_param('skeleton','baseA')[p[0]])
 for index,ankle in enumerate(_param('skeleton','ankle_override').get(p,[])):
  baseA[index]=ankle
 ref=np.median(tri,axis=0)
 hips=Pel+np.array([[-wide,0,0],[wide,0,0]])
 knees=baseK+np.clip(ref[13:15]-baseK,-.05,.05)*.58
 ankles=baseA+np.clip(ref[15:17]-baseA,-.075,.075)*.5
 ankles[:,1]=FLOOR+.092
 base=np.vstack([hips,knees,ankles])
 q=tile(base,n)
 for it in range(9):
  sol=Block(q)
  for j in [0,1]:
   sol.anchor(j,hips[j],[.027,.013,.029])
   sol.anchor(j+2,knees[j],[.054,.036,.058])
   sol.anchor(j+4,ankles[j],[.085,.009,.072])
   sol.link(j,j+2,thigh,.008)
   sol.link(j+2,j+4,shin,.007)
  sol.couple(1,0,[2*wide,0,0],[.006,.015,.023])
  for k,a,tx,uv,w in B:
   for j in range(6):
    ix=j+11
    near=bool((j%2==0)==(typ(k)!='b'))
    sigma=24 if j<2 else 12 if j<4 else 9
    if typ(k)=='b' and not near:sigma*=1.9
    if typ(k)=='a' and near and j>=2:sigma*=4
    if k in ['c32','c42'] and j==4:sigma*=5
    if k=='c11' and j==4:sigma*=8
    yy=uv[:,ix];vis=(yy[:,0]>15)&(yy[:,0]<705)&(yy[:,1]<1247)
    sol.observe(j,k,a,tx,yy,(vis*w[:,ix]/sigma)[:,None],34 if it<3 else 21)
  if it>2:
   for j in range(4,6):sol.anchor(j,np.median(q[:,j],0),[.015,.009,.016])
  dx=sol.step([950,950,710,710,1250,1250],[2900,2900,1800,1800,2600,2600])
  q+=dx
 return q
def bend(S,H,upper,lower,sign):
 b=H-S;d=norm(b)
 v=unit(b)
 x=(upper**2-lower**2+d*d)/(2*d)
 r=np.sqrt(np.maximum(.00007,upper**2-x*x))
 # normal elbow path goes downwards, laterally outwards and towards the foot of the bench
 guide=tile(np.array([sign*.58,-.93,-.42]),len(d))
 normal=unit(guide-v*np.sum(v*guide,axis=1,keepdims=True))
 e=S+x[:,None]*v+r[:,None]*normal
 return e
def arms(p,t,D,B,root,M,extra=None,lens=None,rough=False):
 n=len(t)
 upper,lower,hand,width,*_=person(p) if lens is None else lens
 contact=poseof(M,grip(p))
 signs=[-1,1]
 shoulders=tile(root+np.array([[-width,0,0],[width,0,0]]),n)
 elbows=np.stack([bend(shoulders[:,i],contact[:,i],upper,lower,sgn) for i,sgn in enumerate(signs)],1)
 q=np.concatenate([shoulders,elbows],axis=1)
 for it in range(15):
  sol=Block(q)
  sol.couple(1,0,[2*width,0,0],[.012,.023,.028])
  for j in [0,1]:
   sol.anchor(j,shoulders[:,j],[.021,.022,.03])
   H=contact[:,j]
   sol.anchor(j+2,elbows[:,j],[.066,.054,.086])
   sol.link(j,j+2,upper,.009 if it<3 else .003)
   sol.link(j+2,H,lower,.008 if it<3 else .0027)
   sol.link(j, H, upper+lower-.005, np.where(norm(H-q[:,j])>upper+lower-.003,.007,10.))
   for k,a,tx,uv,w in B:
    # Visibility differs by side. An elbow behind a plate or torso is a weak cue.
    near=(j==0)==(typ(k)!='b')
    if typ(k)=='a':so,se,sw=(26,22,26) if near else (31,36,39)
    elif typ(k)=='b':so,se,sw=(19,10.5,16) if near else (23,22,20)
    else:so,se,sw=(25,10,13) if near else (24,12,14)
    ie=j+7
    lowerpose=np.clip((.016-M[:,1])/.18,0.,1.)
    penalty=1.-(0.70 if typ(k)=='a' or (typ(k)=='b' and not near) or (typ(k)=='f' and not near) else .32)*lowerpose
    sol.observe(j,k,a,tx,uv[:,j+5],(w[:,j+5]/so)[:,None],32.)
    sol.observe(j+2,k,a,tx,uv[:,ie],(w[:,ie]*penalty/se)[:,None],32 if it<3 else 24)
    wr=(hand/lower)
    sol.observe(j+2,k,a,tx,uv[:,j+9],(w[:,j+9]/sw)[:,None],18.,(1.-wr)*H+wr*q[:,j+2],wr)
   if extra is not None:
    for k,a,tx,pt,prob,tau in extra:
     sol.observe(j+2,k,a,tx,pt[:,j],(prob[:,j]/tau)[:,None],21)
  dx=sol.step([580,580,115,115],[1200,1200,450,450])
  q+=dx*(.79 if it<5 else .60)
 return q,contact
def build(p,mode='bar3',D=None,extra=None,lens=None,hold=None):
 D=D or cams()
 t,M=load(p,mode)
 B=collect(p,t,D,hold)
 root,Pel,tri=mkroot(p,D,t,M)
 low=lower(p,t,D,B,Pel,tri)
 arms0,contact=arms(p,t,D,B,root,M,extra,lens)
 upper,lowerlen,hand,*_=person(p) if lens is None else lens
 W=contact+hand*unit(arms0[:,2:]-contact)
 # head centre estimated from support plane and shoulder midpoint, not face reconstruction
 C=np.mean(arms0[:,:2],axis=1)
 head=gf(C,5.,axis=0)
 head[:,2]+=.182;head[:,1]=PAD+.096
 X=np.concatenate([arms0,W,low,contact,head[:,None,:]],axis=1)
 return t,M,X
names3d=['shoulderL','shoulderR','elbowL','elbowR','wristL','wristR','hipL','hipR','kneeL','kneeR','ankleL','ankleR','gripL','gripR','head']
def summarize(p,t,M,X):
 E=X[:,2:4];A=norm(X[:,:2]-E);B=norm(X[:,12:14]-E)
 angles=np.degrees(np.arccos(np.clip((unit(X[:,:2]-E)*unit(X[:,12:14]-E)).sum(-1),-1,1)))
 print(p,'arms, variability mm',(np.std(A,axis=0)*1000).round(1),(np.std(B,axis=0)*1000).round(1),'elbow angles',np.percentile(angles,[2,98],0).round().astype(int).ravel(),'hip',np.mean(X[:,6:8],axis=(0,1)).round(3),'ankles',np.mean(X[:,10:12],axis=0).round(2).ravel(),flush=True)
def generate(p):
 t,M,X=build(p)
 summarize(p,t,M,X)
 np.savez('cache/body0'+p+'.npz',t=t,s=M,X=X)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(3) as ex:list(ex.map(generate,sys.argv[1:] or pairs))

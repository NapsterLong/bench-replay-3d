from barfit import *
J=['face','eyeL','eyeR','earL','earR','shoulderL','shoulderR','elbowL','elbowR','wristL','wristR','hipL','hipR','kneeL','kneeR','ankleL','ankleR','toeL','littleL','heelL','toeR','littleR','heelR']
def load(p,mode='bar1'):
 d=np.load('cache/'+mode+p+'.npz')
 return d['t'],d['s']
def pose2(k,t,delta=None):
 d=np.load('cache/pose'+k+'.npz');p=k[:2]
 ot=(sync(p) if delta is None else delta) if k[-1]=='2' else 0
 return interp(d['t']-ot,d['pts'],t)
def raw3(p,t,D):
 a,b=[D[p+j] for j in '12']
 l,r=pose2(p+'1',t),pose2(p+'2',t)
 return triang(a,b,l[...,:2],r[...,:2])
if __name__=='__main__':
 D=cams()
 for p in pairs:
  t,S=load(p)
  X=raw3(p,t,D)
  md=np.median(X[70:-42],0)
  print(p,'raw, cm')
  for j in [5,11,13,15]:print(J[j],(md[j:j+2]*100).round(1).ravel(),end=' ')
  print('')
  arm=pose2(p+'2',t)
  sk=D[p+'2']
  for j,i in [(9,-1),(10,1)]:
   R=ray(sk,arm[:,j,:2]);C=center(sk)
   N=unit(np.cross(R,np.cross(axis(S),R)))
   x=(N*(C-S[:,:3])).sum(-1)/np.maximum((axis(S)*N).sum(-1),.1)
   print('grip',np.round(np.percentile(x,[15,50,85]),2),end=' ')
  print()

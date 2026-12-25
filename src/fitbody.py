from skeleton import *
from evalset import evaltimes
from bodycheck import checkpix
def reach(p,D,t,M):
 a=mkroot(p,D,t,M)[0]
 k=person(p)[3]
 xx=poseof(M,grip(p))-a-np.array([[-k,0.,0.],[k,0.,0.]])
 return np.percentile(norm(xx),98.5)
def meanreach():
 D=cams()
 out={}
 for c in 'zc':
  spans=[reach(c+n,D,*load(c+n,'bar3')) for n in '123']
  out[c]=np.round(spans,4)
 return out
@lru_cache(None)
def lengthsets():
 out=meanreach();return {k:float(np.median(v)) for k,v in out.items()}
def optical(p,D,t):
 obs=[]
 for j in '12':
  k=p+j
  if typ(k)=='a':continue
  arr=np.load('cache/skin'+k+'.npz')
  field=interp(arr['t'],arr['obs'],t)
  prob=field[:,:,2]*visweight(k,t)[:,None]
  prob[:,0 if typ(k)=='b' else 1]*=.34 if typ(k)=='b' else .68
  obs.append((k,D[k],t+(sync(p) if j=='2' else 0),field[:,:,:2],prob,7.0))
 return obs
def parameters(p,version):
 lens=person(p).copy()
 if version in [1,2,3,4,5,6]:
  total=lengthsets()[p[0]]
  if version==1:lens[0:2]=total*np.array([.488,.512])
  if version==2:lens[0:2]=total*np.array([.50,.50])
  if version==3:lens[0:2]=total*np.array([.513,.487])
  if version==4:lens[0:2]=(total-.01)*np.array([.50,.50])
  if version in [5,6]:lens[0:2]=(total+.005)*np.array([.5,.50])
 return lens
def trial(p,ver,exc=False):
 tag='body'+str(ver)
 D=cams()
 t,M=load(p,'bar3')
 ex=optical(p,D,t) if ver not in (0,6) else None
 lens=parameters(p,ver)
 B=collect(p,t,D,evaltimes[p] if exc else None)
 root,Pel,tri=mkroot(p,D,t,M)
 pack=np.load('cache/body0'+p+'.npz')
 low=pack['X'][:,6:12]
 arms0,contact=arms(p,t,D,B,root,M,ex,lens)
 W=contact+lens[2]*unit(arms0[:,2:]-contact)
 head=pack['X'][:,-1:]
 X=np.concatenate([arms0,W,low,contact,head],axis=1)
 np.savez('cache/'+tag+p+'.npz',t=t,s=M,X=X)
 err=checkpix(p,tag)
 return np.r_[norm(err[:,2:]).ravel(),np.nan],np.percentile(np.degrees(np.arccos(np.clip(np.sum(unit(X[:,0:2]-X[:,2:4])*unit(X[:,12:14]-X[:,2:4]),-1),-1,1))),[1,99]),np.std(norm(X[:,2:4]-X[:,0:2]))*1000
def task(vp):
 return trial(vp[1],vp[0])
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 print(meanreach(),flush=True)
 with ProcessPoolExecutor(4) as pool:
  for v in range(1,7):
   result=list(pool.map(task,[(v,p) for p in pairs[:6]]))
   for c in 'zc':
    val=np.concatenate([q[0] for q,p in zip(result,pairs[:6]) if p[0]==c])
    print(v,c,parameters(c+'1',v)[:2],'errors',np.nanpercentile(val,[50,90]).round(1),round(np.nanmean(val),2),'angles',np.mean([q[1] for q,p in zip(result,pairs[:6]) if p[0]==c],0).round(1),'sd',round(np.mean([q[2] for q,p in zip(result,pairs[:6]) if p[0]==c]),2),flush=True)

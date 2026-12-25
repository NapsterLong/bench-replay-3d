from solve import *
def linefeatures(k,t,delta,raw=False):
 dd=np.load('cache/line'+k+'.npz')
 xx=dd['line'].copy();times=dd['t']
 v=np.array(t)+(delta if k[-1]=='2' else 0)
 return interp(times,xx,v)
def line2obs(a,S,line,xx=[.18,-.18]):
 P=pj(a,poseof(S,np.array(xx)))
 slope=line[:,3]/line[:,2]
 P[:,:,1]=line[:,1,None]+slope[:,None]*(P[:,:,0]-line[:,0,None])
 return P
def profiles(p):
 D=cams(); delta=read('cache/timing.json')[p]['dt'];d=np.load('cache/bar0'+p+'.npz')
 t,S=d['t'],d['s']
 for j in '12':
  k=p+j;a=D[k]
  if typ(k)=='a':continue
  l=linefeatures(k,t,delta)
  proj=pj(a,poseof(S,np.array([1.1,0,-.68])))
  ref=line2obs(a,S,l,[1.1,0,-.68])
  err=ref[:,:,1]-proj[:,:,1]
  mask=(l[:,-1]>180)
  print(k,'q',np.mean(mask).round(2),'res',np.percentile(err[mask],[5,50,95],axis=0).round(1).ravel())
if __name__=='__main__':
 for p in pairs:profiles(p)

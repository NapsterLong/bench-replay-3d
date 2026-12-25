from evalset import *
from bodydata import *
def gtcheck(p,mode='bar3'):
 t,S=load(p,mode); k=p+'2';a=cams()[k];v=Video(k)
 x=np.median(np.load('cache/grip'+p+'.npz')['g'][:,:,0],axis=0)
 yy=np.array([[v if v else [np.nan]*2 for v in row] for row in marks[p]])+np.array(offset(p))
 ids=np.array([v.frame(t0+sync(p)) for t0 in evaltimes[p]])
 s=interp(t,S,v.ts[ids]-sync(p))
 proj=pjtime(k,a,v.ts[ids],poseof(s,x[::-1]))
 return proj-yy[:,:2],proj,yy,ids
if __name__=='__main__':
 for p in pairs:
  dif,_,_,_=gtcheck(p);print(p,'hand err',np.round(dif,1).reshape(3,4).tolist())

from pose import *
from concurrent.futures import ProcessPoolExecutor
def job(k):
 path=Path('cache/pose'+k+'.npz')
 if path.exists():return
 init(3)
 v=Video(k)
 a,b=wrange(k,1)
 ts=np.arange(a,b,0.1)
 inds=np.unique([v.frame(t) for t in ts]);t0=time.time()
 out=[]
 for j,i in enumerate(inds):
  ph=v.get(i)
  box=variants(k)[1 if typ(k)!='f' else 0]
  pts=pose(ph,*box);out.append(pts)
  if j==5 or j%100==99:print(k,j+1,len(inds),round((time.time()-t0)/(j+1),3),flush=True)
 np.savez(path,t=v.ts[inds],pts=out,inds=inds)
 print(k,'finish',round(time.time()-t0,1),flush=True)
if __name__=='__main__':
 with ProcessPoolExecutor(3) as ex:list(ex.map(job,[p+cam for p in ['z3','c3','z1','c1','z2','c2','z4','c4','z5','c5'] for cam in '12']))

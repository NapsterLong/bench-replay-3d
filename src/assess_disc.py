from contour import *
def run(k):
 if Path("cache/rim"+k+".npz").exists():return
 B,Q=fitcirc(k);t=np.load('cache/contour'+k+'.npz')['t']
 np.savez('cache/rim'+k+'.npz',shift=B,weight=Q)
 for j in range(2):
  if j==1 and typ(k)=='f':continue
  good=Q[:,j]>10
  if not np.any(good):continue
  print(k,j,'q10,50,90',np.percentile(Q[:,j],[10,50,90]).round().astype(int),'p10..90',np.percentile(B[good,j],[10,50,90],0).round(1).ravel(),flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(3) as pool:list(pool.map(run,[p+j for p in pairs for j in '12']))

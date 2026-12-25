from fitbody import *
from dynbar import calcerr
# Selected on the first three sets of each person: variation 4 (lowest mean and p90 of the six alternatives).
choice=4
def solvefinal(p):
 t,S=load(p,'bar3')
 lens=parameters(p,choice)
 # Estimate at sample instants, plus camera and timing perturbations for uncertainty analysis
 D=cams();opt=optical(p,D,t);t,M,X=build(p,'bar3',D,opt,lens)
 X[:,14]=gf(X[:,0:2].mean(1),5.,axis=0)
 X[:,14,2]+=.182;X[:,14,1]=PAD+.096
 np.savez('cache/final'+p+'.npz',t=t,s=M,X=X,lens=lens,grip=grip(p))
 summarize(p,t,M,X)
 t,S,bn=runfinal(p,s0=M)
 allres=[]
 for j,b in enumerate(bn):
  if j>=2 and len(b)==4: continue
  e=calcerr(M,b)
  if j<2:
   w=b[3][:,:,0]
   e=np.where(w>.05,e,0.)
  else:e=np.where(b[3][:,:,0]>.2,abs(e),0.)
  allres.append(e)
 np.savez('cache/fiterr'+p+'.npz',px=np.concatenate(allres,axis=1))
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(4) as pool:list(pool.map(solvefinal,sys.argv[1:] or pairs))

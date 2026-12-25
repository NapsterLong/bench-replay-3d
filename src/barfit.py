from bench_config import time_mask as _mask
from bench_config import value as _param
from extract import *
adjust = _param('barfit', 'adjust')
def sync(p):return aud(p)+adjust[p]
def linebundle(k,D,t,sh):
 L=linefeatures(k,t,sh)
 front=typ(k)=='f'
 N=unit(np.stack([-L[:,3],L[:,2]],axis=-1))
 score=np.clip((L[:,4]-(200 if front else 70))/(240 if front else 145),0.,1.)
 score[_mask(t,_param('barfit','excluded').get(k,[]))]=0
 # Use the gap width to constrain slope; mark a highlight-centred ridge ~1px above centre.
 offset=1.0 if front else .9
 point=L[:,:2]+offset*N
 xp=np.array([.235,-.235] if front else [.18,-.18])
 wt=score[:,None,None]*np.ones((1,2,1))/(1.10 if front else 1.45)
 return (D[k],xp,point[:,None,:],wt,N)
def bund(p,D,t,sh,data=None,style='fusion'):
 if data is None:data=cleanfeatures(p+'1'),cleanfeatures(p+'2')
 bn=compose(p,D,t,sh,*data)
 if style=='seed':return bn
 # Robust weights, unobservable points carry zero weight. Correct for feature template definitions.
 for jj in range(2):
  k=p+str(jj+1);a,x,xy,w=bn[jj]
  if typ(k)=='f':
   # hand labelled flat cap is the outer edge; ridge detector used as separate y cue
   w[:,0,1]*=1.1
   if p[1]=='3':xy[:,0,0]-=1.8
   if k in ['c42','c52','z52']:w[:,0,0]*=.77
   w[_mask(t,_param('barfit','partial').get(k,[])),0,:]*=.12
   # plate texture template can be affected by persistent mirrored weights
   w[:,1,0]*=.66
  elif typ(k)=='a':
   w[:,:,:]*=.82
  else:
   w[:,2,1]*=.85
   if k[1]=='2':x[1]=.716
   if k in _param('barfit','image_starts'):w[t>_param('barfit','image_starts')[k],0,:]=0
   w[_mask(t,_param('barfit','bad').get(k,[])),0,:]=0
  if typ(k)!='a' and style=='fusion':
   bn.append(linebundle(k,D,t,sh))
 return bn
def solvebar(p,D=None,shift=None,data=None,style='fusion',smooth=1.,pen=(.060,1.,1.,.047,.058)):
 D=D or cams();sh=sync(p) if shift is None else shift
 bdata=np.load('cache/bar0'+p+'.npz');t,s0=bdata['t'],bdata['s']
 bn=bund(p,D,t,sh,data,style)
 s=fit(s0,bn,smooth=smooth,prior=pen)
 return t,s,bn
def checks(p,D,t,s,bn,quiet=False):
 line_stat=[]
 for j in '12':
  k=p+j
  if typ(k)=='a':continue
  a,x,xy,w,N=linebundle(k,D,t,sync(p))
  E=((xy-project(a,s,x))*N[:,None,:]).sum(-1)
  e=abs(E).mean(axis=1)
  line_stat.append(e)
  if not quiet:
   print('  ',k,'shaft residual',np.percentile(e[w[:,0,0]>.15],[50,90,99]).round(1),'mean',np.mean(E[w[:,0,0]>.15]).round(1),'max at',round(t[e.argmax()],2))
 if not quiet:
  print(p,'mm',np.percentile(s[:,:3],[1,99],axis=0).round(3).ravel(),'rad',np.percentile(s[:,3:],[1,99],axis=0).round(3).ravel(),'sp',np.max(abs(np.diff(s,axis=0))*30,axis=0).round(2))
 return line_stat
def run():
 D=cams()
 for p in pairs:
  t,s,bn=solvebar(p,D)
  checks(p,D,t,s,bn)
  np.savez('cache/bar1'+p+'.npz',t=t,s=s)
if __name__=='__main__':run()

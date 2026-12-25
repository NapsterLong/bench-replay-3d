from extra_eval import *
from fitbody import parameters,trial
from trialsum import stats
def check_manual(p,m='final',extra=False):
 k=p+'2';a=D[k];v=Video(k)
 times=(extra_time if extra else evaltimes)[p];gt=(final_marks if extra else marks)[p]
 tx=np.array([v.ts[v.frame(t0+sync(p))] for t0 in times])
 t=tx-sync(p)
 if m=='raw':
  pts3=raw3(p,t,D)
  e=pts3[:,[8,7]];w=pts3[:,[10,9]]
  hand=w+unit(w-e)*person(p)[2]
  P=np.concatenate([hand,e],axis=1)
 else:
  tt,u,X=poseview(p,m)
  P=interp(tt,X[:,[13,12,3,2]],t)
 xy=pjtime(k,a,tx,P)
 truth=np.array([[(z if z else [np.nan]*2) for z in row] for row in gt])+np.array(offset(p))
 return xy,truth
def check_cap(p):
 k=p+'1';a=D[k];v=Video(k);t,S=load(p,'release')
 tx=np.array([v.ts[v.frame(t0)] for t0 in evaltimes[p]])
 xy=pj(a,poseof(interp(t,S,tx),np.array([nominal(k)]))[:,0])
 truth=np.array(cap_locals[pairs.index(p)])+np.array(read('cache/cap_windows.json')[p])
 return xy,truth
def measure(e):
 a=e[np.isfinite(e)]
 return dict(n=int(len(a)),p50=round(float(np.median(a)),2),mean=round(float(a.mean()),2),p90=round(float(np.quantile(a,.9)),2),pmax=round(float(a.max()),2))
def score(ps,method,extra=False):
 diff=np.vstack([norm(np.subtract(*check_manual(p,method,extra))) for p in ps])
 return dict(grip=measure(diff[:,:2]),elbow=measure(diff[:,2:]),all=measure(diff))
def allstats():
 suites={}
 for key,pp,ex in [('pilot',pairs[:6],False),('extension',pairs[6:],False),('additional',pairs[6:],True)]:
  suites[key]={method:score(pp,method,ex) for method in ['raw','body0','final','release']}
  print(key)
  for method,stats in suites[key].items():print(method,stats)
 e=np.stack([norm(np.subtract(*check_cap(p))) for p in pairs])
 print('caps',e.round(2),measure(e));suites['cap']=measure(e)
 dump(suites,'cache/tests.json')
if __name__=='__main__':allstats()

"""Final additional manual check on disjoint view-2 frames. Selected after numerical outputs were frozen."""
from bench_config import value as _param
from grade import *
from publish import flagged
from consistency import rep_bounds
from sample import ts as pilot_stamps
def newtimes(p):
 t,S,X=poseview(p,'release')
 bb=rep_bounds(t,S)
 picks=[]
 for j,frac in zip([max(0,len(bb)//3-1),len(bb)-2],[.45,.76]):
  a,b,c=bb[j]
  prior=evaltimes[p]+extra_time.get(p,[])+pilot_stamps[p]
  goal=a+(b-a)*frac if frac<.5 else b+(c-b)*.48
  eligible=[i for i in range(a+3,c-2) if min(abs(t[i]-np.asarray(prior)))>.34 and not flagged(p,t[i])]
  i=min(eligible,key=lambda ix:abs(ix-goal))
  picks.append(float(t[i]))
 return picks
def imgs():
 book={}
 for k0 in ['z','c']:
  rows=[]
  for pi in '12345':
   p=k0+pi
   off=offset(p)
   v=Video(p+'2')
   book[p]=newtimes(p)
   for tx in book[p]:
    a=v.at(tx+sync(p))
    x,y=off
    if pi=='1':x-=36
    elif pi=='2':x-=20
    ph=a[y:y+335,x:x+400].copy()
    if ph.shape[1]!=400:raise ValueError(ph.shape)
    ph=drawgrid(ph,50)
    cv2.putText(ph,p+' %0.2fs'%tx,(20,25),0,.55,(0,200,245),1,16)
    rows.append(ph)
  sheet(rows,'extra'+k0,2,0)
 dump(book,'cache/spot_times.json')
if __name__=='__main__':imgs()
# Second-look references never used by the solver or for parameter selection. Omit hidden elbows.
observations = _param('spotcheck', 'observations')
def final_score():
 rows=[['对象','组','视角2原片时间_秒','检查点','参考X_px','参考Y_px','直接三角化偏差_px','杠铃约束偏差_px','个体化偏差_px','加外缘的最终偏差_px','最终X_px','最终Y_px']]
 diffs=[]
 for p in pairs:
  k=p+'2';v=Video(k);a=D[k]
  vt=np.array([v.ts[v.frame(t0+sync(p))] for t0 in newtimes(p)])
  ot=vt-sync(p)
  off=np.array(offset(p));off[0]-={'1':36,'2':20}.get(p[1],0)
  truth=np.array([[u or [np.nan,np.nan] for u in vals] for vals in observations[p]],float)+off
  ds=[]
  for mode in ['raw','body0','final','release']:
   if mode=='raw':
    r=raw3(p,ot,D)
    e=r[:,[8,7]];w=r[:,[10,9]];H=w+unit(w-e)*person(p)[2]
    P=np.concatenate([H,e],1)
   else:
    t,M,X=poseview(p,mode);P=interp(t,X[:,[13,12,3,2]],ot)
   pr=pjtime(k,a,vt,P)
   ds.append(norm(pr-truth))
  diff=np.stack(ds,-1)
  for i,tx in enumerate(vt):
   for j,mark in enumerate(['右握点','左握点','右肘','左肘']):
    if np.isfinite(truth[i,j]).all():
     rows.append([cname(p)[:-1],p[1],round(tx,5),mark,*truth[i,j].round(2),*diff[i,j].round(2),*pr[i,j].round(2)])
  diffs.append(diff)
 agg=np.concatenate(diffs,0)
 out=[]
 for sub in [agg,agg[:,:2],agg[:,2:]]:
  stats=[measure(sub[:,:,j]) for j in range(4)]
  print(stats)
  out.append(stats)
 dump(out,'cache/blind.json')
 import csv
 with open('交付/数据/定稿后抽查.csv','w',encoding='utf-8-sig',newline='') as dst:csv.writer(dst).writerows(rows)

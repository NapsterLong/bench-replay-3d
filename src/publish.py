from bench_config import value as _param
from consistency import *
from video import top
import csv
OUT=Path('交付')
DATA=OUT/'数据'
ASSET=OUT/'资源'
# Times recorded in seconds of original view 1. Only the specified features are affected.
warnings = _param('publish', 'warnings')
def flagged(p,t):return ' / '.join(s for a,b,s in warnings.get(p,[]) if a<=t<=b)
cols=['左肩','右肩','左肘','右肘','左腕','右腕','左髋','右髋','左膝','右膝','左踝','右踝','左握点','右握点','头部中心','杠铃中心','左杆端','右杆端','左片中心','右片中心']
def writecsv(fname,rows):
 with open(DATA/fname,'w',encoding='utf-8-sig',newline='') as fp:
  w=csv.writer(fp)
  w.writerows(rows)
def runsets():
 summary=[['对象','组别','重复次数','视角1起始秒','视角1结束秒','视角2起始秒','视角2结束秒','视角2减视角1_秒','帧数','握距估计_cm','杠铃行程中位数_cm','时间偏移1帧时杠心变化P90_mm','时间偏移1帧时肘角变化P90_度','臂长改变1cm时肘角变化P90_度','需复核区间_视角1原始秒']]
 reps=[['对象','组别','次数','起始帧_从0计','最低帧_从0计','终止帧_从0计','视角1最低秒','视角2最低秒','模型最低秒','下放秒','推起秒','最高至最低落差估计_cm','最低点杠心离地估计_cm','最低时左肘夹角_度','最低时右肘夹角_度','复核提示']]
 metadata={}
 allsen=[]
 for p in pairs:
  t,S,X=poseview(p,'release')
  B=S.copy();B[:,1]-=FLOOR;X=X.copy();X[:,:,1]-=FLOOR
  dg=angles(X);N=len(t)
  centers=poseof(B,np.array([0,-1.1,1.1,-.702,.702]))
  allpt=np.concatenate([X,centers],axis=1)
  data90=np.load('cache/sensitivity'+p+'.npz')
  tm,ang,arm=data90['time_mm'],data90['angle'],data90['arm']
  allsen.append([tm,ang.ravel(),arm.ravel()])
  packs=np.load('cache/clips'+p+'.npz')
  assert len(packs['t'])==N
  data=packs['pts']
  ranges=rep_bounds(t,S)
  phases=np.full(N,'出杠',dtype='<U6');phases[ranges[-1,2]+1:]='回架'
  ix=np.zeros(N,dtype=int)
  excursions=[]
  for i,(l,b,r) in enumerate(ranges):
   phases[l:b]='下放';phases[b]='最低点';phases[b+1:r+1]='推起';ix[l:r+1]=i+1
   exc=float((B[l,1]-B[b,1])*100)
   excursions.append(exc)
   notes=' / '.join(s for ta,tb,s in warnings.get(p,[]) if t[r]>=ta and t[l]<=tb)
   reps.append([cname(p)[:-1],p[1],i+1,l,b,r,*np.round(data[b],4),round(b/30,3),round((b-l)/30,3),round((r-b)/30,3),round(exc,1),round(B[b,1]*100,1),*np.round(dg[b],1),notes])
  wt=warnings.get(p,[])
  summary.append([cname(p)[:-1],p[1],len(ranges),round(t[0],4),round(t[-1],4),round(t[0]+sync(p),4),round(t[-1]+sync(p),4),round(sync(p),5),N,round(np.diff(grip(p))[0]*100,1),round(np.median(excursions),1),*(round(np.percentile(k,90),2) for k in (tm,ang,arm)),' / '.join('%.2f–%.2f %s'%tuple(t1) for t1 in wt)])
  projected=[]
  for j in '12':
   k=p+j;tx=data[:,int(j)-1]
   uv=pjtime(k,D[k],tx,allpt+[0.,FLOOR,0.])
   uv[...,1]-=top(k)
   projected.append(np.rint(uv).astype('int32'))
  rows=[['帧号_从0计','时间秒','视角1原始帧','视角1秒','视角2原始帧','视角2秒','重复序号','阶段','左肘夹角_度','右肘夹角_度','杠心离地_cm','杠铃右高为正_度','杠心高度变化率_m_s','同步偏差测试_mm','复核提示']+[name+'_'+v+'_m' for name in cols for v in 'XYZ']]
  speed=gf(B[:,1],1.75,order=1)*30
  tilt=np.degrees(np.arcsin(axis(S)[:,1]))
  for i in range(N):
   rows.append([i,round(i/30,4),packs['frames'][i,0],round(data[i,0],5),packs['frames'][i,1],round(data[i,1],5),ix[i],phases[i],*dg[i].round(2),round(B[i,1]*100,2),round(tilt[i],3),round(speed[i],3),round(tm[i],2),flagged(p,t[i]),*allpt[i].ravel().round(5)])
  writecsv(cname(p)+'_逐帧.csv',rows)
  # Use quantized coordinates only for the overlay, retain full array in source cache
  pack={'pts':(allpt*1000).round().astype('int32'),'v1':projected[0],'v2':projected[1],'degrees':dg.round(2),'height':(B[:,1]*100).round(2),'phase':ix,'tilt':tilt.round(2)}
  par={'id':p,'name':cname(p),'n':N,'range':ranges.tolist(),'t0':float(t[0]),'sync':round(float(sync(p)),6),'warn':wt,'exc':round(float(np.median(excursions)),1),'span':round(float(np.diff(grip(p))[0]*100),1)}
  metadata[p]=par
  (ASSET/(p+'-data.js')).write_text('window.mountData("'+p+'",'+json.dumps(pack,default=lambda z:z.tolist(),separators=(',',':'),allow_nan=False)+');')
 writecsv('10组汇总.csv',summary);writecsv('68次重复.csv',reps)
 dump(metadata,'cache/index.json')
 (ASSET/'catalog.js').write_text('window.BENCH='+json.dumps(metadata,ensure_ascii=False,allow_nan=False)+';')
 print('total samples',sum(d['n'] for d in metadata.values()),'repeats',len(reps)-1)
 print('sens',*[np.round(np.percentile(np.concatenate(v),[50,90,99]),3).tolist() for v in zip(*allsen)])
if __name__=='__main__':runsets()

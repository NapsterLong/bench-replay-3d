from grade import *
from bar3 import *
import csv
def exp():
 manual=[['对象','组','视角','视频时间_秒','检验组','检验点','复核横坐标_px','复核纵坐标_px','直接三角化误差_px','加杠铃约束误差_px','个体化臂长误差_px','最终误差_px','最终横坐标_px','最终纵坐标_px']]
 aa=read('cache/tests.json')
 for p in pairs:
  for extra in ([False] if p in pairs[:6] else [False,True]):
   vals=[check_manual(p,b,extra) for b in ['raw','body0','final','release']]
   k=p+'2';vv=Video(k);times=extra_time[p] if extra else evaltimes[p]
   for i,l in enumerate(times):
    for j,name in enumerate(['右握点','左握点','右肘','左肘']):
     xy=vals[-1][1][i,j];pred=vals[-1][0][i,j]
     if not np.isfinite(xy).all():continue
     err=[round(float(norm(x[i,j]-y[i,j])),2) for x,y in vals]
     manual.append([cname(p)[:-1],p[1],2,round(vv.ts[vv.frame(l+sync(p))],5),('新增抽查' if extra else '试验' if p in pairs[:6] else '扩展抽查'),name,*np.round(xy,1),*err,*np.round(pred,2)])
  x,y=check_cap(p);vv=Video(p+'1')
  for i in range(3):
   manual.append([cname(p)[:-1],p[1],1,round(vv.ts[vv.frame(evaltimes[p][i])],5),'杆端复核','近端中心',*y[i],'','','',round(float(norm(x[i]-y[i])),2),*np.round(x[i],2)])
 with open('交付/数据/抽帧复核.csv','w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(manual)
 variants=[['试验编号','上臂与肩至握点总长比值','臂长修正_mm','皮肤线索',names[0]+'_上臂cm',names[0]+'_肘到握点cm',names[1]+'_上臂cm',names[1]+'_肘到握点cm','肘点误差均值_px','中位数_px','P90_px']]
 for ver in range(7):
  e=norm(np.vstack([checkpix(p,'body'+str(ver))[:,2:] for p in pairs[:6]]))
  az=parameters('z1',ver);ac=parameters('c1',ver)
  variants.append([ver,[None,.488,.5,.513,.5,.5,.5][ver],[None,0,0,0,-10,5,5][ver],'使用' if ver in (1,2,3,4,5) else '未使用',*(np.r_[az[:2],ac[:2]]*100).round(2),round(np.nanmean(e),2),*np.nanpercentile(e,[50,90]).round(2)])
 with open('交付/数据/试验参数.csv','w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(variants)
 # Camera drift sensitivity and error comparison at the racked endpoints, reprojection at independent annotations
 for p in pairs[:4]:
  print(p)
  for m in ['bar0','bar1','bar2','bar3']:
   t,s=load(p,m)
   delta=s[0,:3]-s[-1,:3]
   print(m,'span mm',np.round(1000*delta),'p05..95 x',np.percentile(s[:,0],[5,95]).round(3),'avg',np.mean(abs(s[:,0])).round(3))
 allx=np.array([v[11] for v in manual[1:] if v[2]==2])
 print('manual',len(manual)-1,len(allx),np.mean(allx).round(2))
if __name__=='__main__':exp()

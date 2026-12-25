from bench_config import value as _param
from evalset import *
from bodydata import *
from bodycheck import *
from movecam import *
extra_time = _param('extra_eval', 'extra_time')
def capchecks():
 rows=[];spots={}
 for p in pairs:
  k=p+'1';v=Video(k)
  spots[p]=[]
  data=db(k)
  for t0 in evaltimes[p]:
   idx=v.frame(t0);t=v.ts[idx];a=v.get(idx)
   center=data['xy'][np.argmin(abs(data['t']-t)),:2].round().astype(int)
   center=(center//20)*20
   x,y=center-[55,45]
   a=a[y:y+90,x:x+110]
   for i in range(0,110,10):
    a[:4,i]=a[-4:,i]=(0,255,255)
   for j in range(0,90,10):
    a[j,:4]=a[j,-4:]=(0,255,255)
   rows.append(a)
   spots[p].append([x,y])
 dump(spots,'cache/cap_windows.json')
 sheet(rows,'cap_test',6,4)
def finaltests():
 rows=[]
 for p in pairs[6:]:
  k=p+'2';v=Video(k)
  for t0 in extra_time[p]:
   a=v.at(t0+sync(p));x,y=offset(p)
   a=drawgrid(a[y:y+358,x:x+400].copy(),50)
   cv2.putText(a,k+'  '+str(t0),(44,27),0,.5,(0,200,255),1,16)
   rows.append(a)
 sheet(rows,'extra_test',3,4)
if __name__=='__main__':capchecks();finaltests()
cap_locals = _param('extra_eval', 'cap_locals')
final_marks = _param('extra_eval', 'final_marks')

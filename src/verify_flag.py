from bench_config import value as _param
from bodycheck import *
from video import top
issues = _param('verify_flag', 'issues')
def issueview():
 rows=[]
 for k,ts in issues.items():
  v=Video(k)
  for t in ts:
   a=v.at(t+(sync(k[:2]) if k[-1]=='2' else 0))
   a=cv2.resize(a[313:872],(164,128),interpolation=cv2.INTER_AREA);cv2.putText(a,k+' %.2f'%t,(3,14),0,.40,(0,237,255),1,16);rows.append(a)
 sheet(rows,'flag',6)
if __name__=='__main__':issueview()

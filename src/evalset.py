from bench_config import value as _param
from bar3 import *
evaltimes = _param('evalset', 'evaltimes')
def get(p,j='2'):
 k=p+j;v=Video(k);rows=[]
 base=_param('evalset','regions')
 x,y=base.get(p,(245 if p[1]=='3' else 296,498))
 w,h=(288,342) if p[1] in '12' else (407,359)
 for t in evaltimes[p]:
  i=v.frame(t+sync(p))
  a=v.get(i)[y:y+h,x:x+w].copy()
  # local coordinate ticks
  a=drawgrid(a,50,0)
  cv2.putText(a,k+'  '+str(t),(44,27),0,.5,(0,200,255),1,16)
  rows.append(a)
 return rows
def offset(p):
 return _param('evalset','regions').get(p,(245 if p[1]=='3' else 296,498))
if __name__=='__main__':
 for name,ps in [('v1',pairs[:4]),('v2',pairs[4:7]),('v3',pairs[7:])]:
  sheet(sum([get(p) for p in ps],[]),name,3,4)
# Manually read once from original upright crops (no pose overlay) for independent pixel checks.
# Order: contact of right hand with bar, left contact, right elbow, left elbow. None = cannot see joint.
# No values in this module are used as reconstruction input.
marks = _param('evalset', 'marks')

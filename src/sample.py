from bench_config import value as _param
from lib import *
import cv2
ts = _param('sample', 'ts')
def tiles(keys,reg,name):
 rows=[]
 for k in keys:
  x,y,w,h=reg
  v=Video(k)
  for t in ts[k[:2]]:
   i=v.frame(t+(aud(k[:2]) if k[2]=='2' else 0))
   a=v.get(i)[y:y+h,x:x+w].copy()
   a=drawgrid(a,50,y)
   cv2.putText(a,k+' %.2f'%t,(10,33),0,.48,(0,240,250),1,16)
   rows.append(a)
 sheet(rows,name,7)
if __name__=='__main__':
 tiles(['z12','c12'],(0,400,190,445),'caps1')
 tiles([p+'1' for p in pairs[4:]],(0,340,260,390),'caps2')
 tiles([p+'2' for p in pairs[4:]],(160,480,235,255),'parts3')

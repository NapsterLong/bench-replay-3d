from bench_config import value as _param
from lib import *
import cv2
# pilot snapshots approximate lockout and mid-rep
sample = _param('frameview', 'sample')
def make(pairs,imfile,ind=1):
 rows=[]
 for p in pairs:
  for j in '12':
   k=p+j;v=Video(k);t=sample[p][ind]+(aud(p) if j=='2' else 0)
   ph=v.at(t); y0=400 if typ(k)=='a' else 300
   ph=drawgrid(ph[y0:y0+600],100,y0)
   cv2.putText(ph,k+' %0.2fs'%t,(10,55),0,.8,(10,180,255),2,cv2.LINE_AA)
   rows.append(cv2.resize(ph,(480,400),interpolation=cv2.INTER_AREA))
 sheet(rows,imfile,4)
if __name__=='__main__':
 for n,s in enumerate((pairs[:4],pairs[4:8],pairs[8:])):
  make(s,'frames'+str(n))

from lib import *
import cv2
def plot(k):
 from status import db
 d=db(k)
 t=d['t']; arr=d['xy'];n=len(t)
 a=np.full((165,780,3),29,np.uint8)
 x=np.round(40+(t-t[0])/(t[-1]-t[0])*720).astype('int32')
 for s in range(int(t[0])+1,int(t[-1])+1):
  xpos=int(40+(s-t[0])/(t[-1]-t[0])*720)
  cv2.line(a,(xpos,0),(xpos,160),(57 if s%5 else 100,)*3)
  if s%5==0:cv2.putText(a,str(s),(xpos,160),0,.39,(205,205,205),1,16)
 for j,c in enumerate([(110,220,50),(225,200,30)]):
  y=arr[:,j];lo,hi=np.percentile(y,[1,99]);ly=8+j*0;yy=np.clip((y-lo)/(hi-lo+.01)*(39+51*j)+ly+(45 if j else 0),2,148)
  p=np.column_stack([x,yy]).astype('int32')
  cv2.polylines(a,[p],False,c,1,16)
  for u,v in p[~d['ok']]:cv2.circle(a,(u,v),1,(30,50,240),-1)
 if k[-1]=='1':cv2.putText(a,k,(2,30),0,.5,(255,255,255),1,16)
 return a
if __name__=='__main__':
 rows=[]
 for p in pairs:
  if not all(Path('cache/track'+p+j+'.npz').exists() for j in '12'):continue
  for j in '12':rows.append(plot(p+j))
 if rows:sheet(rows,'tplot',2)

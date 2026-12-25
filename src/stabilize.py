from lib import *
from scene import tr
from refine import clips
import cv2
cv2.setNumThreads(1)
def shift(k):
 p=k[:2];d=aud(p) if k[-1]=='2' else 0
 f=Video(k);im=f.at(tr[p]+d,True)
 mask=np.zeros_like(im)
 # Exclude lifter and visitors; rely on corners on opposite sides of the rack, ceiling and floor
 mask[40:342,20:700]=1;mask[842:1200,15:700]=1
 mask[330:890,:80]=1;mask[340:847,632:711]=1
 corners=cv2.goodFeaturesToTrack(im,260,.011,18,mask=mask)
 t0,t1=clips[p]
 poses=[]
 for tt in np.arange(t0,t1,.7):
  new=f.at(tt+d,True)
  cur,st,err=cv2.calcOpticalFlowPyrLK(im,new,corners,None,winSize=(27,27),maxLevel=3)
  ok=(st[:,0]>0)&(err[:,0]<8.)
  if ok.sum()<12:continue
  M,m=cv2.estimateAffinePartial2D(corners[ok],cur[ok],ransacReprojThreshold=1.6)
  if M is None:continue
  poses.append([tt,*((M@np.array([360.,640.,1]))-[360.,640.]),float(M[0,1]),float(M[0,0]-1),int(m.sum())])
 x=np.array(poses)
 print(k,'min max',np.round(x[:,1:3].min(0),2),np.round(x[:,1:3].max(0),2),'angle/scale',np.round(np.abs(x[:,3:5]).max(0),4),'support',int(x[:,-1].min()),flush=True)
 return poses
if __name__=='__main__':
 from concurrent.futures import ThreadPoolExecutor
 keys=[p+j for p in pairs for j in '12']
 with ThreadPoolExecutor(3) as ex:
  dump(dict(zip(keys,ex.map(shift,keys))),'cache/bg.json')

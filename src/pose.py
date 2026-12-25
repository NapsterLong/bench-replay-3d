from bench_config import DATA
from lib import *
import cv2,time
import onnxruntime as ort
cv2.setNumThreads(1)
def init(threads=4):
 global session
 o=ort.SessionOptions();o.intra_op_num_threads=threads;o.inter_op_num_threads=1;o.log_severity_level=3
 session=ort.InferenceSession(str(DATA/'模型权重/end2end.onnx'),o,providers=['CPUExecutionProvider'])
def pose(im,x,y,w,h,angle=0,flip=0):
 r=np.radians(angle)
 scale=min(288/w,384/h)
 mat=np.array([[np.cos(r),np.sin(r)],[-np.sin(r),np.cos(r)]])*scale
 mat[0]*=(-1 if flip else 1)
 shift=np.array([144,192])-mat@[x,y]
 aff=np.column_stack([mat,shift])
 frame=cv2.warpAffine(im,aff,(288,384),borderValue=(114,114,114))
 inp=((frame[:,:,::-1].astype(np.float32)-[123.675,116.28,103.53])/[58.395,57.12,57.375]).astype(np.float32).transpose(2,0,1)
 a,b=session.run(None,{'input':inp[None]})
 pts=np.array([a.argmax(-1)[0],b.argmax(-1)[0]]).T/2
 scores=np.minimum(a.max(-1),b.max(-1))[0]
 pts=(pts-shift)@np.linalg.inv(mat.T)
 out=np.column_stack([pts,scores])
 if flip:
  for i in [1,3,5,7,9,11,13,15,17,18,19]:
   j=i+1 if i<17 else i+3
   out[[i,j]]=out[[j,i]]
 return out[:23]
def variants(k):
 if typ(k)=='a':return [(244,764,550,745,-90),(247,777,770,640,0),(223,753,574,726,-62)]
 if typ(k)=='b':return [(416,728,595,737,75),(420,730,667,718,0),(407,733,590,776,43)]
 return [(400,800,654,784,0),(409,799,746,873,32),(369,697,575,520,0)]
def draw(ph,pose):
 a=ph.copy()
 for i,j in [(5,6),(5,11),(6,12),(11,12),(6,8),(8,10),(5,7),(7,9),(11,13),(13,15),(15,17),(12,14),(14,16),(16,20)]:
  c=(10,210,240) if i%2 else (235,164,11)
  if min(pose[i,2],pose[j,2])<0.25: c=tuple(int(v*.7) for v in c)
  cv2.line(a,tuple(map(round,pose[i,:2])),tuple(map(round,pose[j,:2])),c,3,16)
 for i,(x,y,p) in enumerate(pose[:17]):
  if i in [1,2,3,4]:continue
  cv2.circle(a,(round(x),round(y)),6,(90,240,60) if p>.4 else (5,5,220),-1,16)
 return a
def test():
 init();rows=[];t0=time.time()
 for k,t in [('z11',40),('z12',40),('z31',62),('z32',63.2),('c31',18),('c32',17.55),('c21',24),('c22',26)]:
  a=Video(k).at(t)
  for crop in variants(k):
   pts=pose(a,*crop); vis=draw(a,pts)
   rows.append(cv2.resize(vis[320:1150],(352,406)))
   print(k,crop[-1],np.round(pts[[5,6,7,8,9,10],2],2))
 print('avg time',(time.time()-t0)/len(rows))
 for j in range(0,len(rows),12):sheet(rows[j:j+12],'testpose'+str(j),3)
if __name__=='__main__':test()

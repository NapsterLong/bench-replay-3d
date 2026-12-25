from skeleton import *
from evalset import *
import cv2
D=cams()
def poseview(p,mode='body0'):
 d=np.load('cache/'+mode+p+'.npz')
 return d['t'],d['s'],d['X']
def projectpose(p,j,t,X):
 k=p+j
 return pjtime(k,D[k],t+(sync(p) if j=='2' else 0),X)
def checkpix(p,mode='body0'):
 t,S,X=poseview(p,mode)
 j='2';k=p+j
 v=Video(k)
 times=np.array([v.ts[v.frame(t0+sync(p))] for t0 in evaltimes[p]])-sync(p)
 pts=interp(t,X[:,[13,12,3,2]],times)
 pred=projectpose(p,j,times,pts)
 truth=np.array([[v if v else [np.nan]*2 for v in row] for row in marks[p]])+np.array(offset(p))
 err=pred-truth
 return err
def overlay(ph,pp,r=4):
 im=ph.copy()
 for a,b in [[0,1],[0,6],[1,7],[6,7],[6,8],[7,9],[8,10],[9,11],[0,2],[2,4],[1,3],[3,5],[4,12],[5,13]]:
  c=(44,186,248) if a%2==0 else (250,220,25)
  cv2.line(im,tuple(np.rint(pp[a]).astype(int)),tuple(np.rint(pp[b]).astype(int)),c,2,16)
 for a,pt in enumerate(pp):
  cv2.circle(im,tuple(np.rint(pt).astype(int)),r,(21,235,88),-1,16)
 return im
def audit(p,ts,mode='body0',wide=False,sc=.58):
 t,s,X=poseview(p,mode)
 out=[]
 for j in '12':
  k=p+j;v=Video(k)
  uv=projectpose(p,j,t,X)
  for t0 in ts:
   i=np.argmin(abs(t0-t));ph=v.at(t[i]+(sync(p) if j=='2' else 0))
   fr=overlay(ph,uv[i])
   if wide:fr=fr[325:1160]
   else:
    ctr=np.mean(uv[i,[2,3]],0).astype(int)
    x=max(0,min(720-488,ctr[0]-244));y=max(0,ctr[1]-212)
    fr=fr[y:y+400,x:x+488]
   cv2.putText(fr,k+' %0.2f'%t0,(9,25),0,.64,(50,240,230),1,16)
   out.append(cv2.resize(fr,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA))
 return out
if __name__=='__main__':
 mode=sys.argv[1] if len(sys.argv)>1 else 'body0'
 allerr=[]
 for p in pairs:
  err=checkpix(p,mode);allerr.append(err)
  print(p,'elbow dif',np.nan_to_num(err[:,2:]).round().astype(int).reshape(-1,4).tolist())
 print('err',np.nanpercentile(norm(np.concatenate(allerr)),[50,90],axis=0))
 for i,ps in enumerate([pairs[:4],pairs[4:7],pairs[7:]]):
  sheet(sum([audit(p,evaltimes[p],mode,False,.50) for p in ps],[]),mode+'audit'+str(i),6)

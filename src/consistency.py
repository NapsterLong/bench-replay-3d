from fitbody import *
from bodycheck import poseview
from movecam import *
import cv2
D=cams()
def angles(X):
 U=unit(X[:,0:2,:]-X[:,2:4,:])
 F=unit(X[:,4:6,:]-X[:,2:4,:])
 return np.degrees(np.arccos(np.clip(np.sum(U*F,-1),-1.,1.)))
def rep_bounds(t,S):
 height=gf(S[:,1],1.6)
 bot=find_peaks(-height,distance=55,prominence=.16)[0]
 marks=[int(np.argmax(height[:bot[0]]))]
 for left,right in zip(bot,bot[1:]):
  marks.append(int(left+np.argmax(height[left:right])))
 marks.append(int(bot[-1]+np.argmax(height[bot[-1]:])))
 return np.array(list(zip(marks,bot,marks[1:])))
def consistency(p, return_poses=False):
 # For the muscle analysis, retain all four re-fits without writing into the input cache.
 variants=[]
 t,S,X=poseview(p,'release'); a=angles(X)
 ds=[];de=[]
 for dv in [-1/30,1/30]:
  if p[1] in '12':tt,s,bn=runfinal(p,D,dv,s0=S)
  else:
   from discfit import discsolve
   s=discsolve(p,D,poseview(p,'final')[1],t,dv)
  B=collect(p,t,D)
  for k in [1]:
   key,cam,tx,uv,w=B[k]
   B[k]=(key,cam,tx+dv,interp(t,uv,t+dv),interp(t,w,t+dv))
  root,Pel,tri=mkroot(p,D,t,s)
  arr,contact=arms(p,t,D,B,root,s,optical(p,D,t),parameters(p,4))
  A=angles(np.concatenate([arr,contact],axis=1))
  if return_poses:variants.append((s,np.concatenate([arr,contact],axis=1)))
  ds.append(norm(s[:,:3]-S[:,:3]));de.append(np.abs(A-a))
 # fit lever-length sensitivity independent of timing
 dangle=[]
 for dd in [-.01,.01]:
  B=collect(p,t,D)
  root,Pel,tri=mkroot(p,D,t,S)
  lens=parameters(p,4);lens[:2]+=dd*.5
  arr,H=arms(p,t,D,B,root,S,optical(p,D,t),lens)
  if return_poses:variants.append((S,np.concatenate([arr,H],axis=1)))
  A=angles(np.concatenate([arr,H],axis=1));dangle.append(np.abs(A-a))
 res=np.max(ds,axis=0)*1000;dif=np.max(de,axis=0);lensdif=np.max(dangle,axis=0)
 if return_poses:return variants,(res,dif,lensdif)
 np.savez('cache/sensitivity'+p+'.npz',time_mm=res,angle=dif,arm=lensdif)
 print(p,'dt mm',np.percentile(res,[50,90,99]).round(1),'ang',np.percentile(dif,[50,90,99]).round(1),'arm',np.percentile(lensdif,[50,90,99]).round(1),flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(4) as ex:list(ex.map(consistency,pairs))

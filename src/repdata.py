from consistency import *
from bodycheck import poseview
from publish import warnings,flagged
from pathlib import Path
import csv
def derive():
 repdata={}
 for p in pairs:
  t,S,X=poseview(p,'release')
  a=angles(X);tilt=np.degrees(np.arcsin(axis(S)[:,1]))
  start,stop=t[0],t[-1]
  reps=rep_bounds(t,S)
  out=[]
  for j,(l,b,r) in enumerate(reps):
   sel=np.arange(l,r+1)
   # To compare bar paths across reps, use the same 3-D rack frame for all. No model-time warping.
   z=(S[sel,2]*100.)
   y=(S[sel,1]-FLOOR)*100.
   drawidx=np.unique(np.r_[np.arange(0,len(sel),2),b-l,len(sel)-1])
   out.append(dict(num=j+1,lo=int(l),bottom=int(b),hi=int(r),raw=float(t[b]),angle=a[b].round(1),time=round((r-l)/30,2),down=round((b-l)/30,2),up=round((r-b)/30,2),rom=round(y[0]-y[b-l],1),h=round(y[b-l],1),z=round(z[b-l],1),side=np.column_stack([z[drawidx],y[drawidx]]).round(2),near=flagged(p,t[b]),flags=[flag for ta,tb,flag in warnings.get(p,[]) if t[l]<=tb and t[r]>=ta]))
  repdata[p]=out
 dump(repdata,'cache/repdata.json')
if __name__=='__main__':derive()

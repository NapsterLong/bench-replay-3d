"""Bar observations from the 20 uncalibrated views, before metric fitting.
Two independent cues: actual shaft-end rims, plate or hub textures and long axial features.
Coordinates are in the upright, 720-pixel wide resolution."""
from bench_config import value as _param
from refine import *
import time
from sample import ts
from scipy.ndimage import map_coordinates
# Manual location corrections during occlusion or off-screen endpoints, expressed in each view.
# These are control points for a search, not final positions.
refpix = _param('feature', 'refpix')
offsets = _param('feature', 'offsets')
# manually centred templates of inner hub on the far side (x=-.68). ROI centre in cache/far.json
farad = _param('feature', 'farad')
# Near, outward plate centre observations in B1/B2; on B1 at x<0, actual rim leaves the frame.
nearrefs = _param('feature', 'nearrefs')
def tvar(p):return aud(p)+offsets[p]
def crop(im,pos,hx,hy):
 x,y=np.rint(pos).astype(int)
 return im[y-hy:y+hy+1,x-hx:x+hx+1]
def templates(v,ref,hx,hy,d=0):
 out=[]
 for t,x,y in ref:
  a=v.at(t+d,True)
  box=crop(a,[x,y],hx,hy)
  if box.shape==(2*hy+1,2*hx+1):out.append(box)
 return np.array(out)
def quad(q,x,y):
 if x<1 or x+1>=q.shape[1] or y<1 or y+1>=q.shape[0]:return np.array([x,y])
 p=q[y,x]
 r=np.array([[q[y,x-1],q[y,x+1]],[q[y-1,x],q[y+1,x]]])
 return np.array([x,y])+.5*(r[:,1]-r[:,0])/np.maximum(2*p-r[:,0]-r[:,1],.00001)
def match(img,pref,templates,rx,ry,sigma=None):
 th,tw=templates.shape[1:];w=tw//2;h=th//2
 px,py=np.rint(pref).astype(int)
 u=max(px-rx,w);v=max(py-ry,h)
 if u>px+rx or v>py+ry or u+w>=img.shape[1] or v+h>=img.shape[0]:return np.r_[pref,0.]
 region=img[v-h:py+ry+h+1,u-w:px+rx+w+1]
 if region.shape[0]<th or region.shape[1]<tw:return np.r_[pref,0.]
 heat=np.maximum.reduce([cv2.matchTemplate(region,z,5) for z in templates])
 if sigma is not None:
  iy=np.arange(heat.shape[0])+v-py;ix=np.arange(heat.shape[1])+u-px
  w0=heat-(iy[:,None]**2+ix[None,:]**2)*(0.125/sigma**2)
 else:w0=heat
 _,_,_,(x,y)=cv2.minMaxLoc(w0.astype('float32'))
 q=quad(w0,x,y)
 return np.r_[q+[u,v],heat[y,x]]
angs=np.arange(48)*np.pi/24
circle=np.stack([np.cos(angs),np.sin(angs)],-1)
def rim(img,pt,k,scale=None):
 ra,rb=(22.,21.) if typ(k)=='a' else (7.,10.) if k[1]=='1' else (10.3,13.25)
 if pt[0]<ra*.65 or pt[0]>720-ra/2:return np.r_[pt,0.]
 # Robust ellipse fit to the bright boundary of the dark end face. Allow variable perspective.
 center=pt.copy()
 co=circle.astype(np.float32)
 scales=np.arange(.66,1.35,.035,dtype=np.float32)
 dirs=co*np.array([ra,rb],np.float32)
 for _ in range(2):
  pts=center[None,None,:]+dirs[:,None,:]*scales[None,:,None]
  I=cv2.remap(img,pts.astype('float32'),None,cv2.INTER_LINEAR).astype('float32')
  score=(I[:,2:]-I[:,:-2])/(12+I[:,:-2]*.09)
  z=score*np.exp(-.5*((scales[None,1:-1]-1)/.19)**2)
  idx=np.argmax(z,axis=1)+1
  weight=np.clip(z.max(1),0,4.)
  pts0=pts[np.arange(48),idx]
  good=weight>.9
  if good.sum()<18:return np.r_[center,good.mean()*.4]
  ell=cv2.fitEllipse(pts0[good].astype('float32'))
  h=np.array(ell[0])
  if np.linalg.norm((h-pt)/[ra,rb])>.48 or max(ell[1])>2.65*max(ra,rb) or min(ell[1])<1.2*min(ra,rb):break
  center=h
 return np.r_[center,good.mean()]
def precompute(k):
 p=k[:2];ts0,xy,ok=coarse(k)
 if k in refpix:
  arr=np.array(refpix[k])
  tt=ts0.copy()
  sel=~ok & (tt>=arr[0,0]-.15)&(tt<=arr[-1,0]+.15)
  if k in _param('feature','until'):sel=tt<_param('feature','until')[k]
  xy[sel]=interp(arr[:,0],arr[:,1:],ts0[sel])
 return ts0,xy,ok
def startpose(p,D):
 k,l=p+'1',p+'2';a,b=D[k],D[l]
 tt,x1,o1=precompute(k)
 t2,x2,o2=precompute(l)
 x2=interp(t2-offsets[p],x2,tt)
 o2=interp(t2-offsets[p],o2*1.,tt)>.8
 X=capdev(x1,a,nominal(k))
 Y=capdev(x2,b,nominal(l))
 if p[1] in '12':
  V=(Y-X)/(nominal(l)-nominal(k));V[:,0]=1;V/=np.linalg.norm(V,axis=1,keepdims=True)
  M=X+V*1.1;M[:,0]=0.
 else:
  V=np.tile([1.,0.,0.],(len(tt),1));M=X-[1.1,0,0]
  M[~o1& o2]=Y[~o1& o2]-[1.1,0,0]
  P=triang(a,b,x1,x2)
  valid=(abs(P[:,0]-1.1)<.08)&(abs(Y[:,1]-X[:,1])<.07)&o1&o2
  M[valid]=P[valid]-[1.1,0,0]
  M[:,0]=gf(interp(tt[valid],M[valid,0],tt),5)
 return tt,gf(M,.65,axis=0),gf(V,1,axis=0)
def proc(k):
 tic=time.time()
 v=Video(k);p=k[:2]
 d=db(k);D=cams();a=D[k]
 t0,m,u=startpose(p,D)
 t,xy,ok=precompute(k)
 tn=d['t']-(tvar(p) if k[2]=='2' else 0)
 mm=interp(t0,m,tn);uu=interp(t0,u,tn)
 sub=typ(k);S=nominal(k)
 if sub=='b':
  far=[]
  for (tref,x,y),corr in zip(read('cache/far.json')[k],farad[p]):
   if corr is not None:
    far.append((tref,x+corr[0],y+corr[1]))
  tfar=templates(v,far,30,31,(aud(p)-.078) if k[2]=='2' else 0)
  if p[1] in '12':tnear=templates(v,nearrefs[p],35,49,tvar(p))
 if sub=='f':
  # Alternative cues for the end of the shaft and inside of the plate.
  dd=np.load('cache/track'+k+'.npz')
  alt=dd['xy']
  hints=xy.copy()
  y0=pj(a,mm+uu*1.1)
  bad=~ok|(np.abs(xy[:,1]-y0[:,1])>14)|(np.abs(xy[:,0]-y0[:,0])>37)
  hints[bad]=y0[bad]
  patchref=[]
  for at in ts[p]:
   i=np.argmin(abs(tn-at))
   if not bad[i]:patchref.append((tn[i],hints[i,0]+28,hints[i,1]))
  tips=templates(v,patchref,36,10,tvar(p))
  xpred=pj(a,mm+.685*uu)
  plref=[(t1,x1,y1) for t1,x1,y1 in zip(tn[::25],alt[::25,0],alt[::25,1]) if abs(y1-np.interp(t1,tn,xpred[:,1]))<9]
  tid=templates(v,plref[::max(1,len(plref)//9)],27,37,tvar(p))
 if sub=='a':
  # enough to handle reflected highlights even if dark end is partially occluded
  refs=[]
  for t1 in np.arange(clips[p][0]+.5,clips[p][1],1.37):
   i=np.argmin(abs(tn-t1))
   if ok[i]:refs.append([t1,*xy[i]])
  tips=templates(v,refs[::max(1,len(refs)//8)],24,24)
 out=[]
 for i,ind in enumerate(d['ind']):
  img=v.get(ind,True);cur=xy[i]
  e=np.zeros((3,3))
  if sub=='a':
   pos=match(img,cur,tips,12 if ok[i] else 45,12 if ok[i] else 68,10 if ok[i] else 44)
   center=rim(img,pos[:2],k)
   e[0]=[*center[:2],np.sqrt(np.maximum(.01,pos[2])*center[2])]
  elif sub=='b':
   if p[1]!='2':
    cap=rim(img,cur,k)
    e[0]=[*cap[:2],cap[2]*float(ok[i])]
   m=mm[i];w=uu[i]
   if p[1] in '12':
    ng=pj(a,m+.72*w)
    guide=_param('feature','local_points').get(p)
    if guide and guide[0][0]<tn[i]<guide[0][-1]:
     ng=interp(guide[0],np.array(guide[1]),tn[i])
    if p[1]=='2':ng=cur
    near=match(img,ng,tnear,30,32,25)
    e[1]=near
   fg=pj(a,m-.683*w)
   e[2]=match(img,fg,tfar,31,29,22)
  else:
   pr=hints[i]
   e[0]=match(img,pr+[28,0],tips,17,11,12)
   e[0,0]-=28
   pp=xpred[i]
   if np.linalg.norm(alt[i,:2]-pp)<16:pp=alt[i,:2]
   e[1]=match(img,pp,tid,21,19,16)
  out.append(e)
 np.savez('cache/feat'+k+'.npz',t=d['t'],ind=d['ind'],obs=out)
 print(k,round(time.time()-tic,1),np.round(np.percentile(np.asarray(out)[:,:,2],[10,50],axis=0),2).ravel(),flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(4) as ex:list(ex.map(proc,sys.argv[1:] or [p+j for p in ['z3','c3','z1','c1','z2','c2','z4','c4','z5','c5'] for j in '12']))

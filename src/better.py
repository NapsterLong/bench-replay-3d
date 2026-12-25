from bench_config import value as _param
from track import *
from sample import ts
brefs = _param('retrack', 'brefs')
# F phone: independent annotation of +x sleeve tip
frefs = _param('retrack', 'frefs')
def hp(im):
 return cv2.addWeighted(im,1.1,cv2.GaussianBlur(im,(13,13),4),-.90,84)
def tr(k):
 v=Video(k);p=k[:2];front=typ(k)=='f';is1=p[1]=='1'
 templates=frefs[p] if front else brefs[p]
 if front:
  x0,y0,x1,y1= (55,544 if p=='z3' else 481,372,769) if p[1]=='3' else (118,464,463,750)
  left,right,dy,scl=10,72,13,.60
 elif is1:
  x0,y0,x1,y1=0,490 if p=='c1' else 391,182,826
  left,right,dy,scl=9,31,14,.78
 else:
  x0,y0,x1,y1=0,322,280,758
  left,right,dy,scl=12,41,17,.68
 ww,hh=int(round(scl*(left+right+1))),int(round(scl*(dy*2+1)))
 half=hh//2;rw=round(scl*left)
 a,b=wrange(k)
 def proc(im):
  crop=im[y0:y1,x0:x1]
  crop=cv2.copyMakeBorder(crop,0,0,20,0,cv2.BORDER_REPLICATE)
  return hp(crop)
 temp=[]
 for t,pos in zip(ts[p],templates):
  if p[1]=='5' and not front and (p=='z5' and t in [20,26,28,29,30] or p=='c5' and t in [19,23]):continue
  if pos is None:continue
  x,y=pos;x+=20-x0;y-=y0
  clip=proc(v.at(t+(aud(p) if k[-1]=='2' else 0),True))
  patch=clip[y-dy:y+dy+1,x-left:x+right+1]
  temp.append(cv2.resize(patch,(ww,hh),interpolation=cv2.INTER_AREA))
 ii=np.arange(v.frame(a),v.frame(b)+1,1 if k[2]=='1' else 2)
 if not front and p[1]>='3':
  other='c3' if p[0]=='c' else 'z3'
  vv=Video(other+'1')
  for t,(x,y) in zip(ts[other],brefs[other]):
   x+=20-x0;y-=y0
   im=proc(vv.at(t,True))
   crop=im[y-dy:y+dy+1,x-left:x+right+1]
   temp.append(cv2.resize(crop,(ww,hh),interpolation=cv2.INTER_AREA))
 t0=time.time();cand=[]
 ref=proc(v.at(a-.5,True))
 bg=cv2.resize(ref,None,fx=scl,fy=scl,interpolation=cv2.INTER_AREA)
 mult=np.ones_like(bg,dtype=np.float32)
 if front and p[0]=='z':mult[:round((552-y0)*scl),:]=0
 if front and p[0]=='c':mult[:round((524-y0)*scl),:]=0
 for i in ii:
  img=proc(v.get(i,True))
  tiny=cv2.resize(img,None,fx=scl,fy=scl,interpolation=cv2.INTER_AREA)
  heat=np.maximum.reduce([cv2.matchTemplate(tiny,tmp,5) for tmp in temp])
  heat[:,:max(0,int(scl*(20-left-3)))]=-1
  if front:
   heat[:,:int(scl*55)]=-1
  diff=cv2.absdiff(tiny,bg)
  energy=cv2.boxFilter(diff.astype(np.float32),-1,(ww,hh),anchor=(0,0))[:heat.shape[0],:heat.shape[1]]
  if v.ts[i]-(aud(p) if k[2]=='2' else 0) > _param('retrack','moving').get(p,0):
   heat=heat-.39*np.maximum(0,1-energy/11)
  heat=heat*mult[:heat.shape[0],:heat.shape[1]]
  choices=[]
  for j in range(9):
   _,score,_,(x,y)=cv2.minMaxLoc(heat)
   choices.append([x0+(x+.5)/scl+left-20-.5,y0+(y+.5)/scl+dy-.5,score])
   ex=round(17*scl);ey=round(12*scl)
   heat[max(0,y-ey):y+ey+1,max(0,x-ex):x+ex+1]=-1
  cand.append(choices)
 candidates=np.asarray(cand)
 path=bestpath(candidates,12 if front else 16)
 path,fmask=cleanup(path,False,front)
 np.savez('cache/better'+k+'.npz',ind=ii,t=v.ts[ii],raw=candidates,xy=path,ok=fmask)
 print(k,len(ii),round(time.time()-t0,1),'ok',round(fmask.mean(),3),np.round(np.percentile(path,[0,50,100],axis=0),1).tolist(),flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(2) as ex:list(ex.map(tr,sys.argv[1:] or [p+cam for p in pairs for cam in '12' if typ(p+cam)!='a' and p[1]!='2']))

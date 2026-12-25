from consistency import *
def audit(p):
 t,s,x=poseview(p,'release')
 bb=rep_bounds(t,s)
 h=read('cache/timing.json')[p]
 # Independent time of the moving plate in 2D, separately per video
 marks=[]
 for j in '12':
  k=p+j
  f,meas=cleanfeatures(k)
  if typ(k)=='f' or k[1:]=='22':
   line=np.load('cache/line'+k+'.npz')
   f=line['t'];height=line['line'][:,1]
  else:
   height=meas[:,0,1].copy()
   if k=='c12':height=meas[:,1,1].copy()
  f=f-(sync(p) if j=='2' else 0)
  y=gf(interp(f,height,t),2.)
  # count complete prominent descents in unfit coordinates (exclude transfer onto hooks)
  mins=find_peaks(y,distance=69,prominence=.43*(np.percentile(y,92)-np.percentile(y,8)))[0]
  marks.append(t[mins])
 print(p,len(t),'3D',len(bb),np.round(t[bb[:,1]],1),'2d',np.round(marks[0],1),np.round(marks[1],1))
 # contact sheet of every repetition bottom in both original cameras, no extra labels on user media
 rows=[]
 for i,(u,b,r) in enumerate(bb):
  part=[]
  for j in '12':
   k=p+j;v=Video(k);tx=t[b]+(sync(p) if j=='2' else 0)
   img=v.at(tx)
   y=455 if typ(k)=='a' else 367
   roi=img[y:y+613]
   bgr=cv2.resize(roi,(145,124),interpolation=cv2.INTER_AREA)
   cv2.putText(bgr,str(i+1),(3,15),0,.45,(0,228,255),1,16)
   part.append(bgr)
  rows.append(cv2.vconcat(part))
 sheet(rows,'bott'+p,len(bb))
 return dict(original=[list(q) for q in marks],tri=t[bb[:,1]])
if __name__=='__main__':
 dump({p:audit(p) for p in pairs},'cache/reps_check.json')
 for c in 'zc':
  rows=[]
  for no in '12345':
   rows.append(cv2.imread('review/bott'+c+no+'.jpg'))
  sheet(rows,'all'+c,1)

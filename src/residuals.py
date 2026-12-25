from bench_config import value as _param
from bodycheck import *
from rendercheck import projbar
from dynbar import calcerr
inspections = _param('residuals', 'inspections')
def patches(p,pts,j,mode='final'):
 k=p+j;v=Video(k);a=D[k];t,S,X=poseview(p,mode)
 _,_,bn=runfinal(p,D);b=bn[int(j)-1];xp=-.683 if j=='1' or p=='c1' else 1.10
 if k=='c11':xp=1.10
 tx=t+(sync(p) if j=='2' else 0.)
 cc=pjtime(k,a,tx,poseof(S,np.array([xp])))[:,0]
 out=[]
 for at in pts:
  i=np.argmin(abs(t-at))
  ph=v.at(tx[i])
  lines=projbar(a,S[i]);x,y=np.rint(cc[i]).astype(int)
  for line in lines:
   pred=adjustcam(k,a,tx[i:i+1],line.astype('float32')[None],None)[0]
   cv2.polylines(ph,[np.rint(pred).astype(int)],False,(80,255,120),1,16)
  cv2.circle(ph,(x,y),3,(60,250,255),1)
  if k!='c11':
   best=b[2][i,2 if (j=='1' or p=='c1') else 0]
   pt=adjustcam(k,a,tx[i:i+1],best[None],None)[0]
   cv2.circle(ph,tuple(np.rint(pt).astype(int)),3,(25,10,255),1)
  x0=max(x-86,0);y0=y-65
  a0=ph[y0:y0+130,x0:x0+186]
  cv2.putText(a0,k+' '+str(at),(2,14),0,.39,(10,222,250),1,16)
  out.append(a0)
 return out
if __name__=='__main__':
 for p in inspections:
  v=inspections[p]
  rows=patches(p,v,'1')+patches(p,v,'2')
  sheet(rows,'resid'+p,len(v))

from bodycheck import *
# Cross-sections of forearm skin on the more visible side. This adds a new optical cue to the 2D landmarks.
def observe_skin(img,A,G,xfr):
 u=unit(A-G)
 v=np.stack([-u[:,1],u[:,0]],-1)
 frac=np.linspace(.28,.88,11)
 sample=G[:,None,:]+(A-G)[:,None,:]*frac[None,:,None]
 radius=np.clip(xfr*.042,8,26.)
 w=np.linspace(-2.8,2.8,53)
 grid=sample[:,:,None,:]+(v*radius[:,None])[:,None,None,:]*w[None,None,:,None]
 colors=cv2.remap(img,grid.reshape(-1,53,2).astype('float32'),None,cv2.INTER_LINEAR)
 Y,C,Dd=cv2.split(cv2.cvtColor(colors,cv2.COLOR_BGR2YCrCb))
 Z=np.minimum(1.,np.maximum(0.,(C.astype(float)-133)/13.))*np.clip((133.-Dd.astype(float))/13.,0.,1.)*np.clip((Y.astype(float)-23)/43.,0.,1.)
 Z=Z.reshape(2,len(frac),len(w))
 loc=np.sum(Z*w[None,None,:],-1)/np.maximum(.1,Z.sum(-1))
 var=np.sum(Z*(w[None,None,:]-loc[:,:,None])**2,-1)/np.maximum(.1,Z.sum(-1))
 sz=Z.mean(-1)
 prob=np.clip((sz-.055)/.14,0,1)*np.clip((.68-sz)/.19,0,1)*np.clip((1.55-var)/.65,0,1)
 fit=prob*frac
 med=(fit*loc).sum(1)/np.maximum((fit*frac).sum(1),.1)
 fit=prob/(1.+((loc-med[:,None]*frac[None,:])/.42)**2)
 dx=(fit*frac*loc).sum(1)/np.maximum(.1,(fit*frac**2).sum(1))
 scaled=v*(dx*radius)[:,None]
 quality=np.clip((fit.sum(1)-2.)/6.5,0.,1.)
 return np.c_[A+scaled,quality,v]
def extractskin(p):
 t,M,X=poseview(p)
 for j in '12':
  k=p+j
  if typ(k)=='a':continue
  a=D[k];v=Video(k)
  ids=np.arange(0,len(t),3);tv=t[ids]+(sync(p) if j=='2' else 0)
  pts=projectpose(p,j,t[ids],X[ids])
  scale=a[6]/depth(a,X[ids,2:4])
  out=[]
  for ix,t0 in enumerate(tv):
   ph=v.at(t0)
   out.append(observe_skin(ph,pts[ix,2:4],pts[ix,12:14],scale[ix]))
  obs=np.asarray(out)
  np.savez('cache/skin'+k+'.npz',t=t[ids],obs=obs)
  print(k,'fraction',np.mean(obs[:,:,2]>.45,0).round(2),'dxmed',np.percentile(obs[:,:,:2]-pts[:,2:4],[5,50,95],axis=0).round(1).ravel(),flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(4) as ex:list(ex.map(extractskin,pairs))

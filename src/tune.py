from extract import *
def timedata(p,D):
 a,b=D[p+'1'],D[p+'2']
 t,A=cleanfeatures(p+'1');u,B=cleanfeatures(p+'2')
 x0=nominal(p+'1')
 X=capdev(A[:,0,:2],a,x0)
 y=X[:,1]
 mask=(A[:,0,2]>.3)
 fac=read('cache/timing.json')[p]['dt']
 kin=read('cache/timing.json')[p]['dt']
 file=np.load('cache/line'+p+'2.npz')
 L=file['line']
 mask2=(L[:,-1]>130)
 disp=B[:,0,:2]
 Y=capdev(disp,b,+1.1)
 if p[1] in '12':
  X2=capdev(B[:,1,:2],b,.721)
  X3=capdev(B[:,2,:2],b,-.683)
  f=interp(t,X,u-kin)
  pos=pj(b,f)
  mask2&=(B[:,2,2]>.35)
 else:
  pos=disp.copy()
  mask2&=(B[:,0,2]>.35)
 pos[:,1]=L[:,1]+(pos[:,0]-L[:,0])*L[:,3]/L[:,2]+1.2
 y2=capdev(pos,b,x0)[:,1]
 y1=gf(y,2.0,order=1)*30;w2=gf(y2,2.0,order=1)*30
 mask=gf(mask*1.,2.)>.88;mask2=gf(mask2*1.,2.)>.90
 a0,b0=clips[p]
 def getfit(xa,xb):
  shifts=np.arange(-.17,.04,.002)
  fit=[]
  for sh in shifts:
   uu=t+aud(p)+sh
   use=(t>=xa)&(t<=xb)&mask&(np.interp(uu,u,mask2,left=0,right=0)>.8)
   v=np.interp(uu,u,w2)
   if sum(use)<10:return [0.,0.]
   score=np.mean(np.sqrt(.003+(v[use]-y1[use])**2))
   fit.append(score)
  h=np.argmin(fit)
  return [round(shifts[h],3),round(fit[h],3)]
 d=read('cache/timing.json')[p]
 print(p, 'audio-dt:',round(kin-aud(p),3),'line',getfit(a0+.7,b0-.7),'parts',' '.join(str(getfit(k,k+5.)[0]) for k in np.arange(a0+.2,b0-2.,5.)))
if __name__=='__main__':
 D=cams()
 for p in pairs:timedata(p,D)

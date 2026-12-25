from solve import *
def line(im,a,s,front):
 # Recover shaft orientation and height using visual coherence of parallel lines
 # across the gap between the two hands. The cap and plates are outside this ROI.
 ref=pj(a,poseof(s,np.array([.22,0,-.22])))
 x0,y0=ref[1];dx,dy=ref[-1]-ref[0]
 dist=np.hypot(dx,dy);u=np.array([dx,dy])/dist;v=np.array([-dy,dx])/dist
 w=max(27.,min(dist*.49,72.))
 depth=(unpack(a)[0]@s[:3]+a[5-2:6])[2]
 rad=.0145*a[6]/depth
 wide=39 if front else 27
 delta=np.arange(-wide,wide+1,dtype=np.float32)
 offsets=np.linspace(-w,w,45,dtype=np.float32)
 sample=max(1,int(round(w*.175)))
 tilt=np.linspace(-.165,.165,2*sample+1,dtype=np.float32)
 # Remap one rectified patch, and evaluate line slopes on a pre-built grid
 R=delta[:,None]+tilt[:,None,None]*offsets[None,None,:]
 I=cv2.remap(im,(x0+offsets*u[0]+R*v[0]).reshape(-1,len(offsets)).astype('float32'),(y0+offsets*u[1]+R*v[1]).reshape(-1,len(offsets)).astype('float32'),cv2.INTER_LINEAR).reshape(*R.shape).astype(np.float32)
 P=I.mean(-1)
 d=(P[:,2:]-P[:,:-2])*.57
 E=P[:,1:-1]*2-P[:,2:]-P[:,:-2]
 energy=(np.minimum(abs(E),145)*.73+np.minimum(abs(d),80)*1.25)
 energy=energy*np.minimum(1.,38./np.maximum(I[:,1:-1,:].std(-1),1.))
 width=max(3,int(round(rad*1.02)))
 kern=np.ones(2*width+1,np.float32)
 kern[[0,-1]]=.72
 heat=cv2.filter2D(energy,-1,kern[None,:],borderType=cv2.BORDER_CONSTANT)
 # Suppress isolated background edges that have little energy across the rest of the bar
 heat-=.5*cv2.dilate(energy,kern[None,:])
 heat*=np.exp(-.20*(delta[None,1:-1]/(19 if front else 15))**2-.25*(tilt[:,None]/.11)**2)
 heat[:,:width+1]=0;heat[:,-width-1:]=0
 iy,ix=np.unravel_index(np.argmax(heat),heat.shape)
 best=heat[iy,ix]
 iy2,ix2=np.mgrid[max(0,iy-1):iy+2,max(0,ix-1):ix+2];iy2=np.minimum(iy2,len(tilt)-1)
 weights=heat[iy2,ix2]**5
 weights/=max(1e-12,weights.sum())
 angle=(weights*tilt[iy2]).sum();offset=(weights*delta[ix2+1]).sum()
 origin=ref[1]+offset*v
 direction=unit(u+v*angle)
 return np.r_[origin,direction,best]
def runline(p):
 data=np.load('cache/bar0'+p+'.npz')
 t,s=data['t'],data['s']
 d=read('cache/timing.json')[p]['dt'];D=cams()
 for j in '12':
  k=p+j
  if typ(k)=='a':continue
  v=Video(k)
  pack=np.load('cache/feat'+k+'.npz')
  tt=pack['t'];live=interp(t,s,tt-(d if j=='2' else 0.))
  result=np.asarray([line(v.get(i,True),D[k],h,typ(k)=='f') for i,h in zip(pack['ind'],live)])
  print(k,'score',np.percentile(result[:,-1],[1,10,50,90]).astype(int),'bias',np.percentile(result[:,1]-pj(D[k],live[:,:3])[:,1],[1,10,50,90,99]).round(1),flush=True)
  np.savez('cache/line'+k+'.npz',t=tt,line=result)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(4) as ex:list(ex.map(runline,sys.argv[1:] or pairs))

from extract import *
def lnstrip(k,at):
 a=cams()[k];p=k[:2]
 v=Video(k);ot=read('cache/timing.json')[p]['dt'] if k[-1]=='2' else 0
 dd=np.load('cache/line'+k+'.npz')
 out=[]
 for t in at:
  j=np.argmin(abs(dd['t']-t-ot))
  t2=dd['t'][j]
  x,y,dx,dy,val=dd['line'][j]
  im=v.at(t2)
  xx=np.arange(-150,150,dtype=np.float32)
  yy=np.arange(-20,21,dtype=np.float32)
  u=(xx*dx+x)[None,:]-yy[:,None]*dy;vv=(xx*dy+y)[None,:]+yy[:,None]*dx
  patch=cv2.remap(im,u.astype('float32'),vv.astype('float32'),cv2.INTER_LINEAR)
  patch[20,::14,:]=[0,0,255]
  patch[24,::14,:]=[0,255,255]
  out.append(cv2.resize(patch,(600,82)))
 return out
if __name__=='__main__':
 rows=[]
 for k in ['z12','z22','z31','z32','c41','c42','c52']:
  t=np.load('cache/bar0'+k[:2]+'.npz')['t']
  rows.extend(lnstrip(k,[t[114],t[155]]))
 sheet(rows,'axisstrip',2,3)

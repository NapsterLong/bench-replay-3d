"""Independent offscreen player for the exported binary GLTF files on Apple Silicon."""
from check_models import *
import ctypes as ct, time
from math import pi,cos,sin
def norm(v):return v/np.linalg.norm(v)
def view(eye,target,up):
 n=norm(np.array(target)-eye);x=norm(np.cross(n,up));y=np.cross(x,n)
 mat=np.eye(4);mat[:3,:3]=np.stack([x,y,n]);mat[:3,3]=-mat[:3,:3]@eye
 return mat
def projection(h,w,d):
 a,b=.05,55.
 return np.array([[2*d/w,0,0,0],[0,2*d/h,0,0],[0,0,b/(b-a),-a*b/(b-a)],[0,0,1,0.]])
def orth(h,w,d):
 return np.array([[2/w,0,0,0],[0,2/h,0,0],[0,0,1/(d*2),0],[0,0,0,1.]])
def pos(ang,el):return np.array([cos(el)*sin(ang),sin(el),-cos(el)*cos(ang)])
def addr(a):return ct.c_void_p(a.ctypes.data)
class Player:
 def __init__(self,w,h):
  self.w=w;self.h=h;self.lib=ct.CDLL(str(Path('cache/metal.dylib').resolve()));assert self.lib.boot(w,h)
  self.im=np.empty((h,w,4),np.uint8)
  self.key=norm(np.array([.48,1.,-.54]))
  self.lvp=orth(3.35,3.35,4.)@view(self.key*4.+[0.,.59,-.35],[0.,.59,-.35],[0.,1.,0.])
 def bind(self,p,exclude=[]):
  o,mm,acc=parseglb(p)
  vs=[];ids=[];cnt=0
  for j,nd in enumerate(o['nodes']):
   if 'mesh' not in nd or nd['extras']['group'] in exclude:continue
   for b in o['meshes'][nd['mesh']]['primitives']:
    m=o['materials'][b['material']]['pbrMetallicRoughness']
    pp=acc(b['attributes']['POSITION']);nn=acc(b['attributes']['NORMAL'])
    vert=np.zeros((len(pp),16),np.float32)
    vert[:,:3]=pp;vert[:,3]=1;vert[:,4:7]=nn;vert[:,8:12]=m['baseColorFactor']
    vert[:,12:15]=[m['roughnessFactor'],m['metallicFactor'],j]
    vs.append(vert);ids.append(acc(b['indices']).ravel().astype('uint32')+cnt);cnt+=len(vert)
  floor=np.zeros((4,16),np.float32);floor[:,:4]=[[-33,-.0001,-33,1],[33,-.0001,-33,1],[33,-.0001,33,1],[-33,-.0001,33,1]]
  floor[:,5]=1;floor[:,12]=-1.;floor[:,14]=mm.shape[1]
  vs.append(floor);ids.append(np.array([0,3,2,0,2,1])+cnt)
  mats=np.tile(np.eye(4)[None,None],(len(mm),1,1,1))
  self.mm=np.concatenate([mm,mats],axis=1).transpose(0,1,3,2).astype('float32').copy(order='C')
  self.vertices=np.ascontiguousarray(np.concatenate(vs),dtype='float32');self.indices=np.ascontiguousarray(np.concatenate(ids),dtype='uint32')
  self.lib.upload(addr(self.vertices),len(self.vertices),addr(self.indices),len(self.indices))
 def project(self,points):
  v=np.asarray(points)@self.vp[:,:3].T+self.vp[:,3]
  c=v[...,:2]/v[...,3:]
  return (c*[1,-1]+1.)*[self.w*.5,self.h*.5]
 def draw(self,i,az=35.,el=15.,size=2.08,target=(0,.635,-.381),dist=6.):
  eye=pos(az*pi/180,el*pi/180)*dist+target
  mat=projection(size,size*self.w/self.h,dist)
  self.vp=mat@view(eye,target,[0.,1.,0.])
  U=np.r_[self.vp.T.ravel(),self.lvp.T.ravel(),eye,1.,self.key,1.].astype('float32')
  assert self.lib.draw(addr(U),addr(self.mm[i]),self.mm.shape[1],addr(self.im))
  return cv2.cvtColor(self.im,cv2.COLOR_BGRA2BGR)
if __name__=='__main__':
 P=Player(1024,656);P.bind('z1');t0=time.time()
 for i in range(31):img=P.draw(120+i)
 print(round((time.time()-t0)/31,3))
 cv2.imwrite('review/bench.jpg',img,[cv2.IMWRITE_JPEG_QUALITY,96])
 P.bind('c4')
 cv2.imwrite('review/bench2.jpg',P.draw(116,28,21,2.26),[cv2.IMWRITE_JPEG_QUALITY,96])

from lib import *
import cv2
# Points include post top, two pivot bolts, safety tip and end of foot brace.
# Camera variables angular pose and center, focal length, optional radial coefficient
def Rview(theta,el,roll):
 c=np.cos; s=np.sin
 X=np.array([c(theta),0,-s(theta)])
 Z=np.array([-s(theta)*c(el),-s(el),-c(theta)*c(el)])
 Y=np.cross(Z,X)
 return np.array([c(roll)*X+s(roll)*Y,c(roll)*Y-s(roll)*X,Z])
def unpack(a):
 yaw,pitch,roll,t0,t1,t2,f,k=a
 return Rview(yaw,pitch,roll),np.array([t0,t1,t2]),f,k
def pj(a,P):
 R,t,f,k=unpack(a)
 Q=np.asarray(P)@R.T+t
 x=Q[...,:2]/Q[...,2:]
 return x*f*(1.+np.sum(x**2,axis=-1,keepdims=True)*k)+np.array([360.,640.])
def center(a):
 R,t,*_=unpack(a);return -t@R
def ray(a,uv):
 R,t,f,k=unpack(a);z=(np.asarray(uv)-[360.,640.])/f
 xy=z
 for _ in range(5):xy=z/(1+k*np.sum(xy**2,axis=-1,keepdims=True))
 rr=np.concatenate([xy,np.ones_like(xy[...,:1])],axis=-1)@R
 return rr/np.linalg.norm(rr,axis=-1,keepdims=True)
def triang(a,b,xy,uv):
 c=center(a);d=center(b)
 n=ray(a,xy);m=ray(b,uv)
 v=np.sum(n*m,-1)
 det=np.maximum(1-v*v,1e-8)
 x=(n@(d-c));y=(m@(d-c))
 la=(x-v*y)/det;lb=(x*v-y)/det
 return (c+la[...,None]*n+d+lb[...,None]*m)*.5

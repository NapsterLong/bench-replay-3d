from solve import *
D=cams()
def projbar(a,s):
 p=s[:3];u=axis(s);r=unit(np.cross(u,[0.,1,0]));v=unit(np.cross(r,u))
 angles=np.linspace(0,2*np.pi,49)
 g=np.sin(angles[:,None])*r+np.cos(angles[:,None])*v
 def disk(x,w):return np.rint(pj(a,p+x*u+g*w)).astype('int32')
 marks=[]
 for sign in [-1,1]:
  marks+=[disk(sign*.701,.151),disk(sign*1.1,.025)]
 marks+=[np.rint(pj(a,p+np.linspace(-1.1,1.1,24)[:,None]*u)).astype('int32')]
 return marks
def loadbar(p,mode='bar0'):
 pack=np.load('cache/'+mode+p+'.npz')
 return pack['t'],pack['s']
def illustrate(p,j,ts,mode='bar0',scale=.56,ww=720,h=360):
 t,S=loadbar(p,mode);timing=read('cache/timing.json')[p]['dt']
 k=p+j;a=D[k];v=Video(k)
 rows=[]
 for t0 in ts:
  ix=np.abs(t-t0).argmin()
  ph=v.at(t[ix]+(timing if j=='2' else 0))
  marked=projbar(a,S[ix])
  for j0,line in enumerate(marked):
   cv2.polylines(ph,[line],False,(70,255,140) if j0 in (0,2) else (20,215,255),1,cv2.LINE_AA)
  y0=int(np.clip(np.mean(marked[-1][:,1]),h//2,1280-h//2))-h//2
  crop=ph[y0:y0+h,:ww]
  cv2.putText(crop,k+' %0.2f'%t[ix],(10,26),0,.7,(0,215,255),2,cv2.LINE_AA)
  rows.append(cv2.resize(crop,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA))
 return rows
if __name__=='__main__':
 for part in range(2):
  rows=[]
  for p in pairs[part*5:part*5+5]:
   t,S=loadbar(p);bottoms=find_peaks(-S[:,1],distance=45,prominence=.12)[0]
   ts=[t[bottoms[1]]-.85,t[bottoms[-1]]]
   for j in '12':rows+=illustrate(p,j,ts,sys.argv[1] if len(sys.argv)>1 else 'bar0',.53,720,425 if part==0 else 320)
  sheet(rows,'barcheck'+str(part),4)

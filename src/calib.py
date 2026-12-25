from bench_config import value as _param
from calref import *
from camera_obs import obs,lines
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
# x is lifter's anatomical right, y up, z head. +x camera has the lifter's head at left.
initial = _param('calib', 'initial')
keys=list(initial)
def camkey(k):
 if k in keys:return k
 if k[2]=='1':return 'z'+min('3',k[1])+'1'
 return 'z'+min('4',k[1])+'2'
def p0(k):
 th,el,f,d=initial[k];th,el=np.deg2rad([th,el])
 near,far=obs[k]['b'],obs[k].get('f',[665 if k=='z32' else 734,607])
 x,y=np.array(near)+(.35 if k!='z32' and k!='z42' else .45)*(np.subtract(far,near))
 return [th,el,0,(x-360)*d/f,(y-640)*d/f,d,f,0.]
pts0 = _param('calib', 'pts0')
# guide moves along with hook height
def header(k,pars,d):
 p=k[:2];c=camkey(k);R,t,f,rad=unpack(pars[c])
 sign=-1 if typ(k) in ['f','a'] else 1
 bb=sign if typ(k)!='f' else 1
 r=d['r'][0]
 offset=np.array([d['tx_'+p][0],d['ht'+min('3',p[1])][0]+(d['dh'][0] if p[0]=='c' else 0),0.])
 pp=d['plate'][int(p[1]=='2')]
 x=bb*pp;w=bb*d['apply'][int(p[1]=='2')]
 points={'c':offset+[bb*1.1,0,0],'end':offset+[-bb*1.1,0,0],
  'b':offset+[x+w*(1 if typ(k)!='f' else -1),0,0],'f':offset+[-x+w,0,0]}
 for key in pts0:
  pos=d[key]
  pt=np.array([pos[0]*sign,pos[1],pos[2]])
  if key in ['pt','clamp']:
   pt[1]+=offset[1]
   points[{'pt':'pf','clamp':'cf'}[key]]=pt*[-1,1,1]
  if key=='tip' and p[1]=='1':pt[1]+=d['safety'][0]
  points[key]=pt
 return points,offset,x,w,r
angles=np.linspace(0,2*np.pi,40,endpoint=False)
disk=np.stack([np.zeros_like(angles),np.sin(angles),np.cos(angles)],axis=-1)
def unpackset(S,info):return {k:S[b:e] for k,(b,e) in info.items()}
def setup():
 base=[];reg=[];lookup={}
 def add(k,values,sigmas):
  lookup[k]=[len(base),len(base)+len(values)];base.extend(values);reg.extend(sigmas)
 for k in keys:
  add(k,p0(k),[.32,.3,.10,1,1,.6,125,.035])
 for k,pr in pts0.items():add(k,*pr)
 add('r',[.1625],[.016]);add('plate',[.697,.707],[.015,.02]);add('apply',[.009,.020],[.005,.008])
 add('safety',[.068],[.016]);add('dh',[.073],[.018])
 for n in '123':add('ht'+n,[-.06 if n=='1' else 0],[.045 if n!='3' else .00001])
 for p in pairs[:5]:add('tx_'+p,[0.],[.021])
 add('tx_z4',[0],[.021])
 return np.array(base),np.asarray(reg),lookup
def rmulti(S,verbose=False,returnblock=False):
 d=unpackset(S,lookup)
 res=list((S-base)/reg);bl=[('prior',len(res))]
 for k,obs1 in obs.items():
  start=len(res)
  ck=camkey(k)
  a=d[ck];R,t,f,k1=unpack(a)
  points,off,x,w,r=header(k,d,d)
  P=np.array([points[j] for j in obs1 if j not in ('r','fr')])
  proj=pj(a,P)
  idx=0
  for j,v in obs1.items():
   if j in ('r','fr'):
    xx=x if j=='r' else -x
    stack=np.vstack([disk*r+off+np.array([xx+dx,0.,0.]) for dx in (-w,w)])
    uv=pj(a,stack)
    pred=np.r_[uv.min(0),uv.max(0)]
   else:
    pred=proj[idx];idx+=1
   sigma={'b':3.0,'f':3.5,'c':1.35,'end':2.45,'tip':5.,'bolt':3.5,'pin':4.,'edge':6,'pt':4,'pf':4,'clamp':5.5,'cf':5,'foot':7,'r':3.,'fr':4.}[j]
   err=pred-v
   res.extend(err/sigma)
   if verbose:print(k,j,'Δ',np.rint(err).astype(int),' pred',np.rint(pred).astype(int))
  if k in lines:
   for axis,L in lines[k].items():
    xy=(np.asarray(L).reshape(-1,2,2)-[360,640])/f
    uv=xy/(1+k1*(xy*xy).sum(2)[:,:,None])
    v0=R[:2,axis]-uv[:,0]*R[2,axis]
    v1=uv[:,1]-uv[:,0]
    err=(v1[:,0]*v0[:,1]-v1[:,1]*v0[:,0])*f/np.maximum(1.e-9,np.linalg.norm(v0,axis=-1))
    res.extend(err/np.hypot(2.6,np.linalg.norm(v1,axis=1)*f*(.01 if axis==1 else .025)))
    if verbose:print('line',axis,np.round(err,1))
  bl.append((k,len(res)-start))
 for k in keys:
  f0='z11' if k[-1]=='1' else 'z12'
  if f0!=k:
   res.append((d[k][6]-d[f0][6])/(16 if k[-1]=='1' else 11));res.append((d[k][7]-d[f0][7])/.009)
 for key in ['pt','clamp','tip']:
  res.append((d[key][0]-.552)/.023)
 res.extend(((d['pt']-d['clamp'])[[0,2]]/.014))
 res.extend((d['pin'][1:2]-d['bolt'][1:2])/.024)
 if returnblock:return bl,len(res)
 return np.asarray(res)
base,reg,lookup=setup()
if __name__=='__main__':
 t0=__import__('time').time()
 s=base.copy()
 if 'warm' in sys.argv:
  d=read('cache/scene.json');s=np.concatenate([d[k] for k in lookup])
 sol=least_squares(rmulti,s,x_scale='jac',loss='soft_l1',f_scale=2.8,ftol=1e-7,max_nfev=65)
 d=unpackset(sol.x,lookup)
 print('time',round(__import__('time').time()-t0,2),'cost',sol.cost,'steps',sol.nfev)
 for k in keys:print(k,'rot',np.round(np.degrees(d[k][:3]),1),' t',np.round(d[k][3:6],3),' center',np.round(center(d[k]),3),' fk',np.round(d[k][6:],4))
 for k in d:
  if k not in keys:print(k,np.round(d[k],4))
 dump(d,'cache/scene.json')
 rmulti(sol.x,True)

from bar3 import *
from bodydata import *
from movecam import *
def contactpoints(p,sel=None):
 t,S=load(p,'bar3')
 k=p+'2';D=cams();a=D[k];v=Video(k)
 poses=pose2(k,t)
 if sel is None:sel=np.arange(38,len(t)-28,9)
 gref=(.388 if p[0]=='z' else .425)
 x=np.linspace(.19,.61,169);y=np.arange(-10,14,2)
 XP=np.r_[-x,x]
 uv=pjtime(k,a,t[sel]+sync(p),poseof(S[sel],XP))
 center=pjtime(k,a,t[sel]+sync(p),S[sel,:3])
 result=[]
 for i,ix in enumerate(sel):
  img=v.at(t[ix]+sync(p))
  points=uv[i,:,None,:]+np.column_stack([y*0,y])[None]
  colors=cv2.remap(img,points.astype('float32'),None,cv2.INTER_LINEAR)
  chroma=cv2.cvtColor(colors,cv2.COLOR_BGR2YCrCb).astype('float32')
  skin=np.clip((chroma[:,:,1]-137)*.08,0,1)*np.clip((132-chroma[:,:,2])*.12,0,1)*np.clip((chroma[:,:,0]-28)*.04,0,1)
  score=skin.mean(1).reshape(2,-1)
  edge=np.clip((.7-abs(x-gref)*2.5),.15,.7)
  pred=[]
  for j,sc in enumerate(score):
   est=x[np.argmax(gf(sc,7)*edge**.8)]
   val=est
   for step in range(4):
    w=sc*np.exp(-.5*((x-val)/.044)**2)*edge**.25
    val=((w*x).sum()+.3*gref)/(w.sum()+.3)
   peak=np.max(gf(sc,6))
   pred.append((val*(-1 if j==0 else 1),peak))
  result.append(pred)
 return t[sel],np.array(result)
if __name__=='__main__':
 for p in pairs:
  t,q=contactpoints(p);np.savez('cache/grip'+p+'.npz',t=t,g=q)
  print(p,'grip', [(np.round(np.percentile(x[y>.30],[10,50,90]),3).tolist(),(y>.30).sum()) if (y>.3).any() else None for x,y in q.transpose(1,2,0)],flush=True)

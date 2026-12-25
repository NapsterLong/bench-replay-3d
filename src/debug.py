from refine import *
from sample import ts
D=cams()
def draw0(k,tt):
 v=Video(k);p=k[:2];j=int(k[2]);a=D[k]
 t,M,U,xy,uv,ok,good=initial(p,D,-.076)
 rows=[]
 for t0 in tt:
  img=v.at(t0+((aud(p)-.076) if j==2 else 0))
  i=np.argmin(abs(t0-t));m=M[i];u=U[i]
  pts=np.array([m+x*u for x in [-1.1,-.70,-.36,0,.36,.7,1.1]])
  X=np.round(pj(a,pts)).astype(int)
  cv2.polylines(img,[X],False,(30,250,255),1,16)
  for j0,(x,y) in enumerate(X):
   cv2.circle(img,(x,y),6 if j0!=3 else 4,(0,0,255) if j0 in [0,6] else (0,255,88),1,16)
  y0=int(np.clip(X[:,1].mean(),280,1000))-160
  ph=img[y0:y0+320]
  cv2.putText(ph,k+' %.2f'%t0,(12,20),0,.58,(0,220,255),1,16)
  rows.append(cv2.resize(ph,(480,213)))
 return rows
if __name__=='__main__':
 from bench_config import value
 for name,items in value('other','debug'):
  rows=[]
  for p,tt in items:
   for j in '12':rows+=draw0(p+j,tt)
  sheet(rows,'in'+name,3)

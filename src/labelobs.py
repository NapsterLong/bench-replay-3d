from refine import *
from sample import ts
D=cams()
def see(keys,name):
 rows=[]
 meta={}
 for k in keys:
  p=k[:2];j=k[2];a=D[k];v=Video(k)
  t,M,U,xy,uv,ok,good=initial(p,D,-.078);meta[k]=[]
  for t0 in ts[p]:
   ti=np.argmin(abs(t-t0))
   t0=max(t[0],min(t[-1],t0))
   im=v.at(t0+((aud(p)-.078) if j=='2' else 0))
   x,y=np.rint(pj(a,M[ti]-.684*U[ti])).astype(int)
   meta[k].append([float(t0),int(x),int(y)])
   w,h=75,55
   img=im[y-h:y+h,x-w:x+w].copy()
   for i in range(-4,5):
    cv2.line(img,(w+i*10,0),(w+i*10,5 if i else 10),(0,255,255),1)
    cv2.line(img,(w+i*10,h*2-1),(w+i*10,h*2-(5 if i else 10)),(0,255,255),1)
    cv2.line(img,(0,h+i*10),(5 if i else 10,h+i*10),(0,255,255),1)
   cv2.circle(img,(w,h),3,(0,10,255),1)
   rows.append(img)
 sheet(rows,name,7)
 dump(meta,'cache/'+name+'.json')
if __name__=='__main__':see([p+('2' if int(p[1])<3 else '1') for p in pairs],'far')

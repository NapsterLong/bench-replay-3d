from bench_config import value as _param
from lib import *
import cv2
# reference frames on bench before change in height
tr = _param('scene', 'tr')
def refimg(k):return Video(k).at(tr[k[:2]]+(aud(k[:2]) if k[-1]=='2' else 0))
def fig():
 for p in pairs:
  rows=[]
  for j in '12':
   k=p+j
   a=refimg(k)
   rows.append(drawgrid(a[200:1200],50,200))
  sheet(rows,'sc'+p)
def match(K,K2):
 a,b=map(refimg,[K,K2])
 orb=cv2.SIFT_create(2000)
 aa,ab=orb.detectAndCompute(a,None)
 ba,bb=orb.detectAndCompute(b,None)
 matches=cv2.BFMatcher().knnMatch(ab,bb,2)
 good=[m for m,n in matches if m.distance<.7*n.distance]
 u=np.array([aa[m.queryIdx].pt for m in good]);v=np.array([ba[m.trainIdx].pt for m in good])
 M,mask=cv2.findHomography(u,v,cv2.RANSAC,2.2)
 p1=np.array([[360,640],[180,360],[190,860],[550,650],[500,300]],float)
 print(K,K2,len(good),mask.sum(),np.round(cv2.perspectiveTransform(p1[None],M)[0]-p1,2).T)
 return M
if __name__=='__main__':
 cv2.setNumThreads(1);fig();data={}
 for j in '12':
  for p in pairs:
   r=('z'+p[1] if j=='2' or int(p[1])<=2 else 'z3')
   M=match(r+j,p+j) if p!=r else np.eye(3)
   data[p+j]=M
 for p in ['z5','c5','c4']:match('z42',p+'2')
 dump(data,'cache/refs.json')

"""Measured multi-angle views for non-WebGL playback, rendered from the same GLBs."""
from render3d import *
from consistency import *
from publish import flagged
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
W,H=1600,900
teal=(113,121,4); orange=(23,127,224);white=(255,255,255);ink=(44,42,36);gray=(100,93,86)
@lru_cache(maxsize=32)
def font(n,num):
 return ImageFont.truetype('/System/Library/Fonts/'+('HelveticaNeue.ttc' if num else 'STHeiti Medium.ttc'),n,index=1 if num else 0)
@lru_cache(maxsize=500)
def stamp(s,n,col,num=False):
 ff=font(n,num)
 l,y,r,b=ff.getbbox(s)
 im=Image.new('L',(r-l+4,b-y+4))
 ImageDraw.Draw(im).text((2-l,2-y),s,fill=255,font=ff)
 return np.asarray(im).astype('float32')[:,:,None]/255.
def txt(a,x,y,s,n=25,col=ink,num=False,align='left'):
 m=stamp(s,n,col,num);h,w=m.shape[:2]
 if align=='right':x-=w
 if align=='center':x-=w//2
 y=int(y-h/2)
 if y<0 or y+h>a.shape[0] or x<0 or x+w>a.shape[1]:return
 v=a[y:y+h,x:x+w]
 v[:]=(v*(1.-m)+np.array(col,dtype=np.float32)*m).astype('uint8')
def lines(a,xy,c,th=2):
 cv2.polylines(a,[np.rint(xy).astype('int32')],False,c,th,16)
def dot(a,pt,r,c):
 center=tuple(np.rint(pt).astype(int));cv2.circle(a,center,r+1,white,-1,16);cv2.circle(a,center,r,c,-1,16)
def bones(a,P,which=(1,0)):
 for j in which:
  pts=P[[j,2+j,4+j,12+j]]
  col=orange if j==0 else teal
  lines(a,pts,white,5);lines(a,pts,col,3)
  for i,r in enumerate([4,6,4,3]):dot(a,pts[i],r,col)
def label(a,x,y,s):
 w=stamp(s,20,ink).shape[1]+20;h=34
 box=a[y:y+h,x:x+w]
 cv2.addWeighted(box,.17,np.full_like(box,255),.83,0,dst=box)
 txt(a,x+10,y+h//2,s,20)
def framebase(p,t,S,bb):
 bg=np.full((H,W,3),250,np.uint8)
 cv2.rectangle(bg,(24,20),(29,52),teal,-1)
 txt(bg,46,36,cname(p)[:-1]+'   /   第 '+p[1]+' 组',31)
 txt(bg,334,36,'杠铃卧推 · 三维重建',24,gray)
 txt(bg,757,36,'左肘',22,orange);txt(bg,958,36,'右肘',22,teal);txt(bg,1160,36,'杠铃高度',22,gray)
 cv2.line(bg,(1441,19),(1441,53),(195,195,195),1)
 txt(bg,22,765,'杠铃高度  /  cm',21,gray)
 txt(bg,1570,766,'三维估计值   ·   动作由双机位视频拟合',19,gray,align='right')
 x=np.linspace(77,1565,len(t))
 Y0=870;Y1=792
 level=(S[:,1]-FLOOR)*100.
 heights=Y0-(level-60)*(Y0-Y1)/60.
 for hh in [60,90,120]:
  yy=round(Y0-(hh-60)*(Y0-Y1)/60.)
  cv2.line(bg,(76,yy),(1566,yy),(217,218,215),1)
  txt(bg,65,yy,str(hh),17,gray,True,'right')
 profile=np.column_stack([x,heights])
 lines(bg,profile,teal,2)
 for count,(_,i,_) in enumerate(bb):
  txt(bg,round(x[i]),884,str(count+1),16,gray,True,'center')
 return bg,profile
def runmovie(P,p,preview=False):
 t,S,X=poseview(p,'release');P.bind(p);bb=rep_bounds(t,S)
 N=len(t)
 X[:,:,1]-=FLOOR
 bar=S[:,:3].copy();bar[:,1]-=FLOOR;aa=angles(X)
 bg,profile=framebase(p,t,S,bb)
 path=Path('交付/三视图')/(cname(p)+'.mp4')
 if not preview:
  cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','pipe:0','-an','-c:v','libx264','-pix_fmt','yuv420p','-threads','5','-crf','18','-preset','veryfast','-g','30','-movflags','+faststart',str(path)]
  proc=sp.Popen(cmd,stdin=sp.PIPE)
 start=time.time()
 for i in ([bb[1,0]+35,bb[1,1]] if preview else range(N)):
  f=bg.copy()
  a=next((j for j,(l,b,r) in enumerate(bb) if l<=i<=r),None)
  if a is not None:u,b,v=bb[a]
  else:
   u,v=(0,bb[0,0]) if i<bb[0,0] else (bb[-1,-1],len(t)-1)
  # Same fixed oblique view for comparisons. Two orthogonal close-ups alongside.
  main=P.draw(i,34.,18.,2.25 if p[0]=='c' else 2.13,target=(0,.638,-.418),dist=7.)
  xy=P.project(X[i]);bxy=P.project(bar[u:v+1])
  lines(main,bxy,white,4);lines(main,bxy,teal,2);dot(main,P.project(bar[i]),6,teal)
  f[68:728,18:1050]=main
  side=P.draw(i,90.,.05,1.24,target=(0,.741,-.38),dist=42.)
  bones(side,P.project(X[i]),(1,))
  f[68:394,1066:1582]=cv2.resize(side,(516,326),interpolation=cv2.INTER_AREA)
  topview=P.draw(i,0.,89.98,1.59,target=(0,.765,-.395),dist=42.)
  bones(topview,P.project(X[i]))
  f[402:728,1066:1582]=cv2.resize(topview,(516,326),interpolation=cv2.INTER_AREA)
  label(f,1078,79,'右侧 · 近景');label(f,1078,413,'俯视 · 近景')
  txt(f,821,36,str(round(aa[i,0]))+'°',32,orange,True)
  txt(f,1020,36,str(round(aa[i,1]))+'°',32,teal,True)
  txt(f,1268,36,str(round(bar[i,1]*100))+' cm',31,ink,True)
  title=(str(a+1).zfill(2)+' / '+str(len(bb)).zfill(2)) if a is not None else ('出杠' if i<bb[0,0] else '回架')
  txt(f,1512,36,title,25,ink,a is not None,'center')
  msg=flagged(p,t[i])
  if msg:txt(f,220,766,msg,19,(6,80,150))
  p0=profile[i]
  xx=round(p0[0]);cv2.line(f,(xx,789),(xx,872),ink,2,16);dot(f,p0,6,teal)
  if preview:cv2.imwrite('review/film'+p+('_b' if i==bb[1,1] else '_a')+'.jpg',f,[cv2.IMWRITE_JPEG_QUALITY,96])
  else:proc.stdin.write(f)
 if not preview:
  proc.stdin.close();assert proc.wait()==0
 print(p,'complete',round(time.time()-start,2),flush=True)
if __name__=='__main__':
 P=Player(1032,660)
 if 'still' in sys.argv:
  for p in ['z1','c3']:runmovie(P,p,True)
 else:
  for p in sys.argv[1:] or pairs:runmovie(P,p)

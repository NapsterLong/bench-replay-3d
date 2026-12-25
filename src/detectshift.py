from warp import *
def cover(k,t):
 p=k[:2]
 v=Video(k)
 im=v.at(tr[p]+aud(p),True)
 img=v.at(t+aud(p),True)
 feat=cv2.goodFeaturesToTrack(im,1750,.002,11)
 cs,st,e=cv2.calcOpticalFlowPyrLK(im,img,feat,None,winSize=(19,19),maxLevel=3)
 a=feat[:,0,:];d=cs[:,0,:]-a;ok=(st[:,0]>0)&(e[:,0]<12)&(np.linalg.norm(d,axis=1)<65)
 x=a[:,0];y=a[:,1]
 print(k,t)
 for yy in range(0,1221,120):
  s=''
  for xx in range(0,720,120):
   vv=(x>=xx)&(x<xx+120)&(y>=yy)&(y<yy+120)&ok
   if vv.sum()<3:s+=' '.ljust(16);continue
   u=d[vv]
   mid=np.median(u,0);quality=np.median(np.linalg.norm(u-mid,axis=1))
   s+=('%3.1f,%3.1f/%d'%(mid[0],mid[1],int(quality))).ljust(16)
  print(yy,s)
if __name__=='__main__':
 cover('z12',61);cover('c12',42);cover('c22',39)

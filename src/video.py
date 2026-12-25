from bar3 import *
import subprocess as sp
import cv2
cv2.setNumThreads(1)
def top(k):
 if typ(k)=='a':return 185
 if typ(k)=='f':return 320
 return 220 if k[1] not in '12' else 225
def export(p):
 t=grid(p)
 path=Path('交付/资源/'+p+'.mp4')
 va,vb=Video(p+'1'),Video(p+'2')
 ta=top(p+'1');tb=top(p+'2')
 sh=sync(p)
 idx=np.column_stack([[va.frame(tx) for tx in t],[vb.frame(tx+sh) for tx in t]])
 # One 1440 x 960 track to keep both images frame-locked even during repeated seeking.
 cfg=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1440x960','-r','30','-i','pipe:0','-an','-map_metadata','-1','-threads','4','-c:v','libx264','-crf','19','-preset','veryfast','-pix_fmt','yuv420p','-g','15','-keyint_min','15','-sc_threshold','0','-movflags','+faststart',str(path)]
 with sp.Popen(cfg,stdin=sp.PIPE) as proc:
  for i,j in idx:
   l=va.get(i)[ta:ta+960];r=vb.get(j)[tb:tb+960]
   buf=cv2.hconcat([l,r]);proc.stdin.write(buf)
  proc.stdin.close()
  if proc.wait()!=0:raise RuntimeError(p)
 np.savez('cache/clips'+p+'.npz',t=t,frames=idx,pts=np.c_[va.ts[idx[:,0]],vb.ts[idx[:,1]]])
 print(p,len(idx),int(path.stat().st_size/1024),'kiB',flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(2) as ex:list(ex.map(export,sys.argv[1:] or pairs))

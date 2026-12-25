from bench_config import value
import subprocess as sp, pathlib, json, concurrent.futures as cf, os, sys
import numpy as np
from pathlib import Path
meta=json.load(open("cache/probe.json"))
def prep(k):
 p=meta[k]['format']['filename']; out=Path('cache')/(k+'.mjpeg')
 if out.exists() and out.with_suffix('.npz').exists():return
 # packet presentation times sorted; no frame-rate conversion
 t=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts_time','-of','csv=p=0',p])
 ts=np.sort([float(i.split(b',')[0]) for i in t.splitlines() if i and i[:1]!=b'N'])
 args=['ffmpeg','-v','error','-threads','3','-i',p,'-map','0:v:0','-an','-filter_threads','2','-vf','scale=720:1280:flags=bicubic,format=yuvj420p','-fps_mode','passthrough','-c:v','mjpeg','-threads','2','-q:v','2','-f','mjpeg','-y',str(out)]
 sp.run(args,check=True)
 pos=[0]
 with open(out,'rb') as f:
  tail=b''
  while True:
   chunk=f.read(8*1024*1024)
   if not chunk:break
   buff=tail+chunk
   i=0
   while True:
    j=buff.find(b'\xff\xd9',i)
    if j<0:break
    pos.append(pos[-1]+j+2-i);i=j+2
   tail=buff[i:]
 print(k,len(ts),len(pos)-1,round(ts[-1],4),np.diff(ts).min(),np.diff(ts).max(),flush=True)
 if len(pos)!=len(ts)+1:
  # use decoded times if there is a leading discard packet
  t=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp_time','-of','csv=p=0',p])
  ts=np.array([float(i.split(b',')[0]) for i in t.splitlines() if i and i[:1].isdigit()])
 assert len(pos)==len(ts)+1,(k,len(pos),len(ts))
 np.savez(out.with_suffix('.npz'),times=ts,pos=pos)
if __name__=='__main__':
 keys=[v+n+str(i) for i in [3,1,2,4,5] for n in value('lib','names') for v in '12']
 with cf.ThreadPoolExecutor(2) as ex:list(ex.map(prep,keys))

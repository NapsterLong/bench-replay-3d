from bench_config import WORK
from pathlib import Path
import json,subprocess as sp,concurrent.futures as cf
src=WORK/'交付/资源'
(WORK/'网页/optimized').mkdir(parents=True,exist_ok=True)
meta=json.loads((src/'catalog.js').read_text().partition('=')[2][:-1])
def trans(k):
 out=WORK/'网页/optimized'/(k+'.mp4')
 if not out.exists():
  sp.run(['ffmpeg','-v','error','-y','-threads','2','-i',str(src/(k+'.mp4')),'-an','-filter_threads','2','-vf','scale=1080:720:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-preset','slow','-crf','25','-threads','4','-g','60','-sc_threshold','0','-movflags','+faststart','-map_metadata','-1',str(out)],check=True)
 s=json.loads(sp.check_output(['ffprobe','-v','error','-threads','2','-count_frames','-show_streams','-show_format','-of','json',str(out)]))
 assert len(s['streams'])==1 and int(s['streams'][0]['nb_read_frames'])==meta[k]['n'] and s['streams'][0]['r_frame_rate']=='30/1' and 'location' not in str(s['format'])
 print(k,out.stat().st_size,meta[k]['n'],flush=True)
with cf.ThreadPoolExecutor(2) as pool:list(pool.map(trans,meta))

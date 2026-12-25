from lib import *
import subprocess as sp
P=Path('交付')
meta=read('cache/index.json')
def overview():
 args=['ffmpeg','-loglevel','error','-y']
 fg=[];ct=0
 for ix,p in enumerate(pairs):
  name=meta[p]['name']
  args+=['-threads','2','-i',str(P/'三视图'/(name+'.mp4'))]
  bb=meta[p]['range']
  from bench_config import value
  j=value('other','preview').get(p,1)
  s,b,e=bb[j];e+=1;ct+=e-s
  fg+=['[%d:v]trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS[v%d]'%(ix,s,e,ix)]
 fg+=[''.join('[v%d]'%i for i in range(10))+'concat=n=10:v=1:a=0,scale=1280:720:flags=lanczos[v]']
 args+=['-filter_complex_threads','3','-filter_complex',';'.join(fg),'-map','[v]','-an','-pix_fmt','yuv420p','-c:v','libx264','-crf','18','-threads','4','-preset','fast','-movflags','+faststart',str(P/'十组动作预览.mp4')]
 sp.run(args,check=True)
 print('preview',ct,round(ct/30,3),flush=True)
 return ct
def verify(ct):
 for p in pairs+['all']:
  name=(P/'三视图'/(meta[p]['name']+'.mp4')) if p!='all' else P/'十组动作预览.mp4'
  d=json.loads(sp.check_output(['ffprobe','-v','error','-threads','2','-count_frames','-show_streams','-of','json',str(name)]))
  assert len(d['streams'])==1
  frames=int(d['streams'][0]['nb_read_frames'])
  assert frames==(ct if p=='all' else meta[p]['n'])
  print(name,frames,flush=True)
if __name__=='__main__':verify(overview())

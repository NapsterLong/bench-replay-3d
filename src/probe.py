from bench_config import INPUT
import json,subprocess,pathlib,os
m={}
for p in sorted(INPUT.glob('*/*.mp4')):
 d=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-show_streams','-show_format','-of','json',str(p)]))
 m[p.parent.name[-1]+p.stem]=d
 s=next(s for s in d['streams'] if s['codec_type']=='video')
 print(p.parent.name,p.stem,s['width'],s['height'],s.get('side_data_list',[{}])[-1].get('rotation','-'),s.get('codec_name'),s['r_frame_rate'],s['avg_frame_rate'],s['duration'],s['nb_frames'],[z.get('codec_name') for z in d['streams']],s.get('start_time'),s.get('tags',{}).get('creation_time'))
json.dump(m,open('cache/probe.json','w'),ensure_ascii=False)

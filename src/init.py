import json,subprocess,pathlib,concurrent.futures
m=json.load(open('cache/probe.json'))
def run(k):
 d=m[k]
 file=d['format']['filename'];dur=float(d['streams'][0]['duration'])
 for j,t in enumerate([.35,.62,.8]):
  out='review/'+k+'_'+str(j)+'.jpg'
  if not pathlib.Path(out).exists():subprocess.run(['ffmpeg','-loglevel','error','-threads','3','-ss',str(t*dur),'-i',file,'-vf','scale=540:960:force_original_aspect_ratio=decrease','-frames:v','1','-q:v','2',out],check=True)
 subprocess.run(['ffmpeg','-loglevel','error','-i',file,'-ac','1','-ar','16000','-vn','-f','f32le','-y','cache/'+k+'.raw'],check=True)
 print(k, 'OK',flush=True)
with concurrent.futures.ThreadPoolExecutor(4) as ex:list(ex.map(run,m))

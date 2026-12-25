"""Parse all GLB matrices at every key. Verify exported centres against CSV and decoded proxies."""
from lib import *
from scipy.spatial.transform import Rotation
import struct,csv,subprocess as sp
from video import top
import cv2
cv2.setNumThreads(1)
def parseglb(p):
 dat=(Path('交付/模型')/(cname(p)+'.glb')).read_bytes()
 sig,v,n,lenjson=struct.unpack_from('<4sIII',dat)
 assert sig==b'glTF' and v==2 and n==len(dat)
 obj=json.loads(dat[20:20+lenjson]);buf=memoryview(dat)[28+lenjson:]
 assert len(buf)==obj['buffers'][0]['byteLength']
 def acc(id):
  ac=obj['accessors'][id];view=obj['bufferViews'][ac['bufferView']]
  dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[ac['componentType']]
  f=np.frombuffer(buf[view.get('byteOffset',0):][:view['byteLength']],dtype)
  return f.reshape(ac['count'],-1)
 nodes=obj['nodes'];an=obj['animations'][0];N=obj['extras']['frames']
 keyframes=[{k:np.broadcast_to(o[k],(N,len(o[k]))).copy().astype(float) for k in ('translation','rotation','scale')} for o in nodes]
 for ch in an['channels']:
  s=an['samplers'][ch['sampler']];a=acc(s['input'])[:,0]
  assert len(a)==N and np.max(abs(a-np.arange(N)/30))<.00001
  keyframes[ch['target']['node']][ch['target']['path']]=acc(s['output']).astype(float)
 mats=np.zeros((N,len(keyframes),4,4));mats[:,:,3,3]=1
 for j,trans in enumerate(keyframes):
  rot=trans['rotation']
  assert np.max(abs(np.linalg.norm(rot,axis=1)-1))<1e-5
  assert np.min(np.sum(rot[1:]*rot[:-1],axis=1))>0
  mats[:,j,:3,:3]=Rotation.from_quat(rot).as_matrix()*trans['scale'][:,None,:];mats[:,j,:3,3]=trans['translation']
 assert np.isfinite(mats).all()
 return obj,mats,acc
def verify(p):
 o,mm,acc=parseglb(p)
 N=len(mm)
 names={q['name']:i for i,q in enumerate(o['nodes'])}
 csvfile=Path('交付/数据')/(cname(p)+'_逐帧.csv')
 with csvfile.open(encoding='utf-8-sig') as f:rows=list(csv.reader(f))[1:]
 assert len(rows)==N
 xyz=np.array([a[15:] for a in rows],float).reshape(N,20,3)
 assert np.isfinite(xyz).all()
 err=[]
 for n,i in [('Barbell',15),('Head',14),('Left_upper_arm',0),('Right_upper_arm',1),('Left_forearm',2),('Right_forearm',3),('Left_wrist',4),('Right_wrist',5),('Left_thigh',6),('Right_thigh',7),('Left_lower_leg',8),('Right_lower_leg',9),('Left_hand',12),('Right_hand',13)]:
  err.append(np.linalg.norm(mm[:,names[n],:3,3]-xyz[:,i],axis=1))
 for i,x in [(16,-1.1),(17,1.1)]:
  b=(mm[:,names['Barbell']]@np.array([x,0,0,1]))[:,:3]
  err.append(np.linalg.norm(b-xyz[:,i],axis=1))
 assert np.max(err)<.000011
 local=Path('交付/资源')/(p+'.mp4')
 metadata=json.loads(sp.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(local)]))
 assert len(metadata['streams'])==1 and not any('location' in key for key in metadata['format']['tags'])
 stream=metadata['streams'][0];assert stream['r_frame_rate']=='30/1' and int(stream['nb_frames'])==N
 assert stream['width']==1440 and stream['height']==960
 cap=cv2.VideoCapture(str(local));vs=[Video(p+i) for i in '12']
 sel=np.linspace(0,N-1,11).round().astype(int)
 cnt=0;errs=[]
 while True:
  ok,frame=cap.read()
  if not ok:break
  if cnt in sel:
   for j,v in enumerate(vs):
    i=int(rows[cnt][2+2*j]);y=top(p+str(j+1))
    a=v.get(i)[y:y+960];b=frame[:,j*720:(j+1)*720]
    errs.append(np.mean(cv2.absdiff(a,b)))
  cnt+=1
 cap.release()
 assert cnt==N and np.max(errs)<10
 print(p,N,'err (um)',round(np.max(err)*1e6,2),'px',round(max(errs),2),flush=True)
 return {'frames':N,'max_glb_csv_m':float(np.max(err)),'max_clip_mae':float(max(errs)),'clip_frame_pairs':len(sel)}
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(2) as pool:dump(dict(zip(pairs,pool.map(verify,pairs))),'cache/crosscheck.json')

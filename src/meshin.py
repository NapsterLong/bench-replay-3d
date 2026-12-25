from skeleton import *
from bodycheck import poseview
def write():
 meta={}
 for p in pairs:
  t,M,X=poseview(p,'release')
  X[:,:,1]-=FLOOR
  B=M.copy();B[:,1]-=FLOOR
  print(p,len(t),'bar min-max',B[:,1].min().round(3),B[:,1].max().round(3),'shoulder',X[:,0:2].mean((0,1)).round(3),'hips',X[:,6:8].mean((0,1)).round(3),'head',X[:,14].mean(0).round(3))
  info=dict(name=cname(p),time=t[0],fps=30,duration=(len(t)-1)/30,id=p,bar=B.round(6),pose=X.round(6),joints=names3d)
  Path('cache/mesh'+p+'.json').write_text(json.dumps(info,default=lambda z:z.tolist(),separators=(',',':'),ensure_ascii=False,allow_nan=False))
  meta[p]=cname(p)
 dump(meta,'cache/names.json')
if __name__=='__main__':write()

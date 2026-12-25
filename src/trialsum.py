from fitbody import *
def stats(ver):
 ppts=[];var=[]
 for p in pairs[:6]:
  er=norm(checkpix(p,'body'+str(ver))[:,2:]).ravel()
  ppts.extend(er[np.isfinite(er)])
  dat=np.load('cache/body'+str(ver)+p+'.npz')
  x=dat['X'];v=np.diff(x[:,2:4],axis=0)*30
  var.extend(norm(np.diff(v,axis=0)).ravel()*30)
 print('variant',ver,'n',len(ppts),'med p90',np.percentile(ppts,[50,90]).round(2),'mean',round(np.mean(ppts),2),'acc p90',round(np.percentile(var,90),2))
if __name__=='__main__':
 for v in range(7):stats(v)

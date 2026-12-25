from lib import *
def db(k):
 pick='better' if Path('cache/better'+k+'.npz').exists() else 'new' if Path('cache/new'+k+'.npz').exists() else 'track'
 data=np.load('cache/'+pick+k+'.npz')
 return {k:data[k] for k in data}
if __name__=='__main__':
 for p in pairs:
  for j in '12':
   k=p+j
   d=db(k)
   x=d['xy'];t=d['t']-(aud(p) if j=='2' else 0)
   change=np.linalg.norm(np.diff(x[:,:2],axis=0),axis=1)
   ix=np.where(change>(43 if typ(k)=='a' else 23))[0]
   print(k,'jump',len(ix),t[ix][:14].round(2).tolist(),'y',np.percentile(x[:,1],[0,25,75,100]).round().astype(int),'low',np.argmin(x[:,1])/30+t[0])

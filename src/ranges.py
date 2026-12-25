from bodycheck import *
for p in pairs:
 t,s,x=poseview(p)
 X=x[:,0:2];Y=x[:,2:4];G=x[:,12:14]
 B=collect(p,t,D)
 print(p)
 for sel in [s[:,1]>np.percentile(s[:,1],85),s[:,1]<np.percentile(s[:,1],10)]:
  print('sh',np.round(np.median(X[sel],0),2).ravel(),'E',np.round(np.median(Y[sel],0),2).ravel(),'dist',np.round(np.median(norm(G-X)[sel],0),2),end='  ')
  for k,a,tx,uv,w in B:
   er=pjtime(k,a,tx,Y)-uv[:,[7,8],:]
   print(k,np.median(er[sel],0).round().astype(int).ravel(),end=' ')
  print()

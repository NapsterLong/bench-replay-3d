from discfit import *
from grade import allstats
for p in pairs:
 t,S,X=poseview(p,'disc');t2,_,x2=poseview(p,'final')
 lens=parameters(p,4)
 np.savez('cache/release'+p+'.npz',t=t,s=S,X=X,lens=lens,grip=grip(p))
 print(p,len(t), 'change mm per hand P50,95,max',np.percentile(norm(X[:,12:14]-x2[:,12:14])*1000,[50,95,100]).round(1),'95changeAngle',np.percentile(abs(angles(X)-angles(x2)),95).round(1))

"""Rebuild all numeric outputs using the saved per-frame measurements only."""
from pathlib import Path
import os,sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from lib import pairs
from bar3 import runfinal
from finalpose import solvefinal
from discfit import discpose
from consistency import consistency
from fitbody import parameters
from skeleton import grip
from bodycheck import poseview

def redo_bar(p):
 t,s,_=runfinal(p)
 np.savez('cache/bar3'+p+'.npz',t=t,s=s)
def solve(p):
 solvefinal(p)
 discpose(p)
 t,s,x=poseview(p,'disc')
 np.savez('cache/release'+p+'.npz',t=t,s=s,X=x,lens=parameters(p,4),grip=grip(p))
 consistency(p)
if __name__=='__main__':
 for d in ['交付/数据','交付/模型','交付/资源','交付/方法','交付/三视图','review']:Path(d).mkdir(exist_ok=True,parents=True)
 with ProcessPoolExecutor(int(os.getenv('WORKERS','3'))) as ex:
  list(ex.map(redo_bar,pairs))
  list(ex.map(solve,pairs))
 from meshin import write
 from publish import runsets
 from repdata import derive
 write();runsets();derive()
 print('数值重建完成。')

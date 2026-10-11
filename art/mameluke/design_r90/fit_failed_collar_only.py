"""Local existing padded-collar fit, no new body geometry or whole-suit scaling."""
import numpy as np
TORSO='Mameluke_R88_Cataphract_R83_Full_Original_Torso'
def selection(probe):
 cs=[c for c in probe['components'] if c['bounds'][0][2]>1.324 and c['bounds'][1][0]<.11 and c['bounds'][0][0]>-.11]
 assert sorted(c['n'] for c in cs)==[3,3,6,6,41,76,126]
 ids=sorted({i for c in cs for i in c['ids']});assert len(ids)==261
 return ids
def corrected(co):
 p=np.array(co,dtype=np.float64);t=float(np.clip((p[2]-1.325)/.075,0,1));t=t*t*(3-2*t)
 depth=float(np.clip((p[1]+.04)/.175,0,1))
 p[0]*=1+.30*t
 p[1]-=.027*t
 p[2]+=.048*t*(1-.45*depth)
 return p

"""Existing collar and adjoining garment lip fit; fixed shoulders/waist/cuffs."""
import numpy as np
TORSO='Mameluke_R88_Cataphract_R83_Full_Original_Torso'
def selection(probe):
 cs=[c for c in probe['components'] if c['bounds'][0][2]>1.324 and c['bounds'][1][0]<.11 and c['bounds'][0][0]>-.11]
 assert sorted(c['n'] for c in cs)==[3,3,6,6,41,76,126]
 collar=sorted({i for c in cs for i in c['ids']});assert len(collar)==261
 join=[v['id'] for v in probe['neck_vertices'] if v['co'][2]>1.325 and abs(v['co'][0])<.17 and not any(w>.1 for n,w in v['weights'].items() if 'arm' in n)]
 ids=sorted(set(collar+join));assert len(ids)>261
 return ids
def corrected(co):
 p=np.array(co,dtype=np.float64);t=float(np.clip((p[2]-1.325)/.075,0,1));t=t*t*(3-2*t)
 lateral=float(np.clip((.17-abs(p[0]))/.06,0,1));lateral=lateral*lateral*(3-2*lateral);t*=lateral
 depth=float(np.clip((p[1]+.04)/.175,0,1))
 p[0]*=1+.30*t
 p[1]-=.027*t
 p[2]+=.048*t*(1-.45*depth)
 return p

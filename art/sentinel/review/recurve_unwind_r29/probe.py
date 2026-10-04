import importlib.util,json,math
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r29_probe',H/'common.py');c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c)
s=c.setup(False);f=c.sample(s,2.65);n=f['bow'].inverted()@f['nock'];b=s.flex;b.opening=1.
for side,p in b.parts.items():
 v=p['v'];th=np.unwrap(np.arctan2(-v[:,1],p['sign']*v[:,2]));print('REST',side,th[0],th[:12],th.min(),th.max(),flush=True)
 print('SCAN',side,[(q,b.path(side,q,n)[1]-b.fixed_lengths[side]) for q in [0,1,1.5,2,2.5,3,3.5]],flush=True)

"""Bounded offline continuity diagnosis of recorded native pose candidates."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

p=argparse.ArgumentParser()
p.add_argument('cache',type=Path)
a=p.parse_args()
banks=json.loads(a.cache.read_text())['banks']
for cap in (7.,10.,15.,30.,180.):
    reachable=np.ones(len(banks[0]),dtype=bool)
    old=np.array([r['rotations'] for r in banks[0]])
    old/=np.linalg.norm(old,axis=2,keepdims=True)
    for i,bank in enumerate(banks[1:],1):
        current=np.array([r['rotations'] for r in bank])
        current/=np.linalg.norm(current,axis=2,keepdims=True)
        dots=np.abs(np.einsum('nkj,mkj->nmk',current,old[reachable]))
        angles=2*np.arccos(np.clip(dots,0,1))
        maximum=angles.max(axis=2)
        reachable=(maximum<=math.radians(cap)).any(axis=1)
        if not reachable.any():
            print('FAIL',cap,121+i*.25,'minimum required step',math.degrees(maximum.min()))
            break
        old=current
    else:
        print('PATH',cap,'final candidates',int(reachable.sum()))

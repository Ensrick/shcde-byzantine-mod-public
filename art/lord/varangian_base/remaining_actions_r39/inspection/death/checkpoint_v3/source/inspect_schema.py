from pathlib import Path
import json,numpy as np
p=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.json')
with p.open() as f:d=json.loads(f.read(180000).split(',\n  "animated_objects":')[0]+'}')
print(d.keys())
print(type(d['bones'][0]),d['bones'][0])
print(d.get('rest',{}).get(d['bones'][0]))
print(d.get('source'),d.get('sha256'),d.get('rig'))
z=np.load(p.with_suffix('.npz'));delta=np.max(abs(z['basis'][264:]-z['basis'][264]),axis=(-1,-2))
idx=np.unravel_index(delta.argmax(),delta.shape)
print('final basis drift',float(delta.max()),'phase',float(z['phases'][264+idx[0]]),'bone',d['bones'][idx[1]])
print('evaluated pose drift',float(np.max(abs(z['pose'][264:]-z['pose'][264]))))
print('source terminal basis/pose step',float(np.max(abs(z['basis'][-1]-z['basis'][-2]))),float(np.max(abs(z['pose'][-1]-z['pose'][-2]))))

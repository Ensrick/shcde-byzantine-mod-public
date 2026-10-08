"""Native edge/temporal diagnostics using this garment's actual rest mesh."""
from pathlib import Path
import sys,json,numpy as np
folder=Path(sys.argv[-1]);report=json.loads((folder/'report.json').read_text())
pattern=Path(report['garment_rebuild_source']).parent/'rest_pattern.npz'
seed=np.load(pattern);rest=seed['positions'];faces=seed['faces'];pins=seed['pins']
raw=np.load(folder/'raw_cloth.npz')['positions'];assert raw.shape==(300,len(rest),3)
edges=set()
for face in faces:
 for a,b in zip(face,np.roll(face,-1)):edges.add(tuple(sorted((int(a),int(b)))))
edges=np.array(sorted(edges));lengths=np.linalg.norm(rest[edges[:,1]]-rest[edges[:,0]],axis=1)
regions={}
for name,mask in [('mantle',(edges<441).all(1)),('lower',(edges>=441).all(1)),('seam',(edges[:,0]<441)&(edges[:,1]>=441))]:
 selected=mask&(lengths>.005);assert selected.any()
 e=edges[selected];strain=np.linalg.norm(raw[119:,e[:,1]]-raw[119:,e[:,0]],axis=2)/lengths[selected]
 index=np.unravel_index(np.argmax(strain),strain.shape)
 regions[name]=dict(maximum_stretch=float(strain[index]),worst_frame=int(index[0]+120),worst_edge=e[index[1]].tolist(),phase_maxima={str(f):float(strain[f-120].max()) for f in [120,160,170,180,210,300]})
velocity=np.diff(raw[119:],axis=0);speed=np.linalg.norm(velocity,axis=2)
cos=(velocity[1:]*velocity[:-1]).sum(2)/np.maximum(speed[1:]*speed[:-1],1e-14)
result=dict(regions=regions,maximum_native_step_m=float(speed.max()),large_single_frame_reversals=int(((speed[1:]>.04)&(speed[:-1]>.04)&(cos<-.5)).sum()),scope='Exact native samples, actual new rest edges over5mm; diagnostics only, not visual acceptance')
(folder/'native_fabric_audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

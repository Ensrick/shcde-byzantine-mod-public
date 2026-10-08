"""Read-only native attachment/free-panel endpoint comparison."""
from pathlib import Path
import sys,json,numpy as np
folder=Path(sys.argv[-1]);report=json.loads((folder/'report.json').read_text());data=np.load(folder/'raw_cloth.npz')
q=data['positions'];pins=data['pins'];start,end=report['review_frames'];delta=np.linalg.norm(q[start-1]-q[end-1],axis=1)
result=dict(frames=[start,end],attachment_maximum_delta_m=float(delta[pins].max()),all_vertices_maximum_delta_m=float(delta.max()),worst_vertex=int(delta.argmax()),scope='Native endpoints only; no modification or loop acceptance')
(folder/'loop_endpoint.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

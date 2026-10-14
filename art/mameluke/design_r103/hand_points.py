"""Read actual flap point weights; no mask/geometry edits."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
f.open_source();ob=bpy.data.objects[f.c.common.HAND];mapping={g.index:g.name for g in ob.vertex_groups};rows=[]
for i in [2216,2220,2221,2682]:
 v=ob.data.vertices[i];rows.append({'vertex':i,'groups':{mapping[w.group]:w.weight for w in v.groups}})
(H/'hand_point_weights.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print('## actual hand point weights',rows,flush=True)

import bpy, sys, json, hashlib, numpy as np
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
m=json.loads((HERE/'manifest.json').read_text());p=Path(m['candidate'])
assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update()
out={'objects':[], 'helmet_materials':[]}
F=Matrix(json.loads((HERE.parent/'design_r6/measurements.json').read_text())['anatomical_head_frame']);inv=np.array(F.inverted())
for o in bpy.context.scene.objects:
 if o.type!='MESH' or o.hide_render:continue
 co,tris=gk.world_mesh(o)
 if len(co)==0:continue
 row={'name':o.name,'vertices':len(co),'bounds':[co.min(0).tolist(),co.max(0).tolist()], 'materials':[mat.name for mat in o.data.materials if mat]}
 out['objects'].append(row)

(HERE/'visible_objects.json').write_text(json.dumps(out,indent=2));print('## visible',json.dumps(out),flush=True)

"""Observe saved absolute key spacing and actual frozen interpolation clock."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *
source=ROOT/'cloth_c/inspection_frozen.blend'
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
raw=np.load(ROOT/'cloth_c/native_cloth.npz')
rows=[]
for role in ('mantle','cloak'):
    obj=bpy.data.objects['R17 | frozen native '+role]
    obj.hide_viewport=False
    obj.hide_set(False)
    for m in obj.modifiers:
        m.show_viewport=False
    keys=obj.data.shape_keys
    row=dict(role=role,keys=[dict(name=k.name,frame=k.frame,interpolation=k.interpolation) for k in keys.key_blocks],
        drivers=[c.driver.expression for c in keys.animation_data.drivers],samples=[])
    for f in (121,141.5,221,241,281,301):
        frame(f)
        ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=ev.to_mesh()
        coords=np.empty(len(mesh.vertices)*3,np.float32)
        mesh.vertices.foreach_get('co',coords)
        ev.to_mesh_clear()
        lo,hi=math.floor(f)-1,math.ceil(f)-1
        expected=raw[role][lo]*(1-f%1)+raw[role][hi]*(f%1)
        row['samples'].append(dict(frame=f,eval_time=keys.eval_time,
            error=float(np.max(np.abs(coords.reshape(expected.shape)-expected)))))
    rows.append(row)
dump(ROOT/'cloth_c/clock_diagnostic.json',dict(source_sha256=sha(source),rows=rows))
print(json.dumps([dict(role=r['role'],first=r['keys'][:4],last=r['keys'][-2:],samples=r['samples']) for r in rows]),flush=True)

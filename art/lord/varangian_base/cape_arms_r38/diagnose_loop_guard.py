"""Read-only source loop geometry versus overstrict whole-reference hash."""
from pathlib import Path
import sys,json,hashlib
import bpy
import numpy as np
repo=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(repo/'art/tools'))
import gear_kit as gk
source=Path(bpy.data.filepath); sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source_hash=sha(source)
names=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get())
def capture(frame):
    bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
    geometry={n:gk.world_mesh(bpy.data.objects[n]) for n in names}
    rigs={o.name:{b.name:np.asarray(b.matrix) for b in o.pose.bones} for o in bpy.data.objects if o.type=='ARMATURE'}
    return geometry,rigs
g0,r0=capture(240);g1,r1=capture(360)
geometry={n:float(np.linalg.norm(g0[n][0]-g1[n][0],axis=1).max()) if len(g0[n][0]) else 0 for n in names}
assert all(np.array_equal(g0[n][1],g1[n][1]) for n in names)
rigs={n:max(float(np.abs(r0[n][b]-r1[n][b]).max()) for b in r0[n]) for n in r0}
assert sha(source)==source_hash
out=Path(sys.argv[-1]);out.parent.mkdir(parents=True,exist_ok=True);assert not out.exists()
record={'source':str(source),'source_sha256':source_hash,'frames':[240,360],'visible_geometry_loop_m':geometry,'rig_element_loop_differences':rigs,'maximum_visible_loop_m':max(geometry.values()),'unchanged_existing_R37_loop_limit_m':1e-5,'source_saves':0,'solver_runs':0}
out.write_text(json.dumps(record,indent=2));print(json.dumps(record),flush=True)

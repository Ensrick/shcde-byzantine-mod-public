"""Read actual cape/body surfaces at three poses. No edits, solve or save."""
import hashlib,json,sys,time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,why):
    if not ok:raise RuntimeError(why)
out=Path(sys.argv[-1]);plan_path=out.with_name(out.name+'_PLAN.json')
plan=json.loads(plan_path.read_text(encoding='utf-8'))
require(sha(bpy.data.filepath)==plan['scene_sha256'],'Diagnostic source mismatch')
out.mkdir(parents=True,exist_ok=False);scene=bpy.context.scene
freeze=json.loads(Path(plan['freeze']).read_text(encoding='utf-8'))
names=freeze['colliders'];cape=bpy.data.objects[plan['cape_object']]
require(not any(m.type=='CLOTH' and (m.show_render or m.show_viewport) for o in bpy.data.objects for m in o.modifiers),'No active simulation allowed')
arrays={};records=[];started=time.monotonic()
for frame in plan['frames']:
    scene.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    for i,name in enumerate(names+[cape.name]):
        ob=bpy.data.objects[name];ev=ob.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
        local=np.empty((len(me.vertices),3),dtype=np.float64);me.vertices.foreach_get('co',local.ravel())
        matrix=np.asarray(ev.matrix_world);vertices=(local@matrix[:3,:3].T)+matrix[:3,3]
        tri=np.asarray([tuple(t.vertices) for t in me.loop_triangles],dtype=np.int32).reshape((-1,3))
        ev.to_mesh_clear();require(np.isfinite(vertices).all(),'Nonfinite evaluated geometry')
        key=f'f{frame}_o{i}';arrays[key+'_v']=vertices;arrays[key+'_t']=tri
        records.append(dict(frame=frame,name=name,key=key,vertices=len(vertices),triangles=len(tri)))
    print('R43_SURFACE',frame,flush=True)
np.savez_compressed(out/'surfaces.npz',**arrays)
result=dict(status='ACTUAL_SAVED_SURFACES_READ_ONLY',scene_sha256=plan['scene_sha256'],plan_sha256=sha(plan_path),
    bank_sha256=sha(out/'surfaces.npz'),records=records,frames=plan['frames'],source_saved=False,cloth_solved=False,
    body_or_cape_edited=False,seconds=time.monotonic()-started)
(out/'RESULTS.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
require(sha(bpy.data.filepath)==plan['scene_sha256'],'Source changed during diagnostic')
print('R43_SURFACE_COMPLETE',flush=True)

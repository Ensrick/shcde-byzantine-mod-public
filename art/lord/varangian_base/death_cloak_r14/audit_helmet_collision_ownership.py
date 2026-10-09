"""Read-only same-entry red/green check for overlapping helmet responses.

This verifies active settings/geometry only. It cannot prove successful cloth.
"""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
mode=sys.argv[-1];assert mode in ['duplicate','single']
folder=Path(bpy.data.filepath).parent
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
cl=next(m for m in cloth.modifiers if m.type=='CLOTH')
source=bpy.data.objects['Lord_Helmet_Cylinder.001']
actual=bpy.data.objects['R14 unified collision '+source.name]
guard=bpy.data.objects['R14 thin helmet guard']
active=lambda ob:any(m.type=='COLLISION' and m.show_viewport for m in ob.modifiers) and ob in list(cl.collision_settings.collection.objects)
assert active(actual) and actual.hide_render and guard.hide_render
assert source.collision is None or source.collision.as_pointer()!=actual.collision.as_pointer()
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False
maximum=0
for f in [120,150,160,180,190,200,220,280,444]:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update()
 a,ta=gk.world_mesh(actual);b,tb=gk.world_mesh(source)
 assert a.shape==b.shape and np.array_equal(ta,tb)
 maximum=max(maximum,float(np.linalg.norm(a-b,axis=1).max()))
one=active(actual) and not active(guard)
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),actual_helmet_active=active(actual),added_wall_active=active(guard),one_active_helmet_response=one,actual_geometry_error_m=maximum,actual_normal_response=actual.collision.use_normal,
 scope='Actual saved cloth collision collection, private modifier ownership and9-pose original/collider geometry comparison. Duplicate-response hypothesis only; native full-action acceptance separate.')
(folder/'helmet_collision_ownership.json').write_text(json.dumps(result,indent=2))
assert maximum<1e-5 and one==(mode=='single')
print('## Helmet response ownership',mode,'one=',one,'error=',maximum,flush=True)

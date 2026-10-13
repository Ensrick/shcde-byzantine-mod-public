"""Use the approved R90 rest-drape parameters, not invented distributed goals."""
from pathlib import Path
import bpy,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
rec=read(H/'head_turn_setup_receipt_K.json');p=R/rec['setup'];assert sha(p)==rec['setup_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth'];m=next(m for m in ob.modifiers if m.type=='CLOTH')
cs=m.settings;cs.vertex_group_mass='R90 Fitted Sewn Neckline';group=ob.vertex_groups[cs.vertex_group_mass]
for i,v in enumerate(ob.data.vertices):
    weight=next((x.weight for x in v.groups if x.group==group.index),0)
    assert weight==(1 if i<15 else 0)
cs.quality=16;cs.mass=.9/285;cs.air_damping=.06
cs.tension_stiffness=cs.compression_stiffness=80;cs.shear_stiffness=60;cs.bending_stiffness=.0001
cs.tension_damping=cs.compression_damping=cs.shear_damping=1;cs.bending_damping=.001
cs.goal_friction=0;cs.effector_weights.wind=cs.effector_weights.force=cs.effector_weights.turbulence=0
cc=m.collision_settings;cc.distance_min=.012;cc.collision_quality=8;cc.self_distance_min=.003;cc.self_friction=5
for other in cc.collection.objects:
    other.collision.thickness_outer=.006;other.collision.thickness_inner=.002;other.collision.cloth_friction=8
    if 'Cantle' in other.name:other.collision.use_culling=False
s.gravity=(0,0,-9.81);s.use_gravity=True;s.frame_set(0);bpy.context.view_layer.update();retain();bpy.context.preferences.filepaths.save_version=0
dest=W/'head_turn_Native_Setup_L.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
new=dict(rec);new.update(setup=dest.relative_to(R).as_posix(),setup_sha256=sha(dest),cache_version='L',
    cloth_solver='Blender4.4 native Cloth: R90 approved rest-drape parameters,15 actual fixed collar pins only, original physical flat rest key, current sampled exterior fields and native cantle. No wind/no noise, no output fitting.',
    parameter_reference='art/cataphract/review/cape_restore_r90/build.py',
    parameter_scope='R90 quality16/mass0.9kg/air0.06/structural80/shear60/bending0.0001/damping1,bending0.001/pin15. Full dynamic idle still requires validation; no static approval transferred.')
(H/'head_turn_setup_receipt_L.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
(H/'head_turn_setup_receipt.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
print('## R109 source-authoritative rest cloth parameters saved',flush=True)

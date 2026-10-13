"""Short actual-output regression on a new native modifier before long bake."""
from pathlib import Path
import bpy,sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
rec=read(H/'head_turn_setup_receipt_C.json');p=R/rec['setup'];assert sha(p)==rec['setup_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth']
old=next(m for m in ob.modifiers if m.type=='CLOTH')
def snapshot(x):
    return {p.identifier:getattr(x,p.identifier) for p in x.bl_rna.properties if p.identifier!='rna_type' and not p.is_readonly}
settings=snapshot(old.settings);collisions=snapshot(old.collision_settings);weights=snapshot(old.settings.effector_weights)
before={'ob_hide_viewport':ob.hide_viewport,'ob_hide_render':ob.hide_render,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in ob.modifiers]}
ob.modifiers.remove(old)
mod=ob.modifiers.new('R109D Fresh Native Cloth With Physical Pattern','CLOTH')
for target,values in [(mod.settings,settings),(mod.collision_settings,collisions),(mod.settings.effector_weights,weights)]:
    for key,value in values.items():setattr(target,key,value)
ob.hide_viewport=False;ob.hide_render=False;ob.hide_set(False)
mod.show_viewport=mod.show_render=True
bpy.context.view_layer.objects.active=ob
while list(ob.modifiers).index(mod)>0:bpy.ops.object.modifier_move_up(modifier=mod.name)
mod.point_cache.frame_start=1;mod.point_cache.frame_end=1441
assert c.digest([list(v.co) for v in mod.settings.rest_shape_key.data])==rec['physical_pattern_sha256']
dest=W/'head_turn_Native_Setup_D.blend';assert not dest.exists()
retain();bpy.context.preferences.filepaths.save_version=0;s.frame_set(1);bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
frames=[]
for f in range(1,6):
    s.frame_set(f);bpy.context.view_layer.update();frames.append(gk.world_mesh(ob)[0])
a=np.array(frames);b=np.load(W/'head_turn_native_cloth_B_cycle_01.npz')['raw'][:5]
delta=float(np.max(np.abs(a-b)))
report={'status':'ACTUAL short native regression, not whole-action review',
    'candidate_setup_sha256':sha(dest),'before':before,'fresh_modifier_name':mod.name,
    'physical_pattern_sha256':rec['physical_pattern_sha256'],'native_frames':5,
    'actual_max_difference_vs_failed_B_m':delta,
    'result':'CHANGED' if delta>1e-5 else 'UNCHANGED; long bake blocked',
    'cache_info':mod.point_cache.info}
(H/'fresh_solver_regression.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
np.savez_compressed(W/'fresh_solver_D_first5.npz',candidate=a,failed=b)
assert delta>1e-5,'Native source-pattern change still ineffective; inspect before long bake'
new=dict(rec);new.update(setup=dest.relative_to(R).as_posix(),setup_sha256=sha(dest),cache_version='D',
    cloth_solver='Fresh Blender4.4 native Cloth modifier with preserved original physical rest pattern. Five-frame output difference verified before full bake. Same B settings and collision geometry; no output fitting.')
(H/'head_turn_setup_receipt_D.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
(H/'head_turn_setup_receipt.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
print('## R109 fresh native solver actual-output delta',delta,flush=True)

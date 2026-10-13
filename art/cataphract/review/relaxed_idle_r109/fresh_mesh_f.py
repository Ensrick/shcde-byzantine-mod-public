"""Verify fresh native pattern activation and actual pins before full bake."""
from pathlib import Path
import bpy,sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
rec=read(H/'head_turn_setup_receipt_C.json');p=R/rec['setup'];assert sha(p)==rec['setup_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth'];old=ob.data
roots=np.load(W/'head_turn_input_A.npz')['cape'];pattern=np.array([list(v.co) for v in old.shape_keys.key_blocks['R109C_Original_Tailored_Flat_Rest_Pattern'].data])
edges=[list(e.vertices) for e in old.edges];faces=[list(p.vertices) for p in old.polygons]
original_weights=[[(g.group,g.weight) for g in v.groups] for v in old.vertices]
original_groups=[(g.name,g.lock_weight) for g in ob.vertex_groups]
mod=next(m for m in ob.modifiers if m.type=='CLOTH')
def snapshot(x):return {p.identifier:getattr(x,p.identifier) for p in x.bl_rna.properties if p.identifier!='rna_type' and not p.is_readonly}
settings=snapshot(mod.settings);collisions=snapshot(mod.collision_settings);weights=snapshot(mod.settings.effector_weights)
me=bpy.data.meshes.new('R109F Original Cage Verified Weights')
me.from_pydata(roots[0].tolist(),edges,faces);me.update()
for mat in old.materials:me.materials.append(mat)
for a,b in zip(me.polygons,old.polygons):a.material_index=b.material_index;a.use_smooth=b.use_smooth
for uv in old.uv_layers:
    layer=me.uv_layers.new(name=uv.name);coords=np.array([list(v.uv) for v in uv.data]);layer.data.foreach_set('uv',coords.astype(np.float32).ravel())
ob.data=me
for name,locked in original_groups:
    group=ob.vertex_groups.new(name=name);group.lock_weight=locked
assert original_groups==[(g.name,g.lock_weight) for g in ob.vertex_groups]
for i,row in enumerate(original_weights):
    for group,weight in row:ob.vertex_groups[group].add([i],weight,'REPLACE')
assert original_weights==[[(g.group,g.weight) for g in v.groups] for v in me.vertices],'Fresh cage weights differ'
ob.shape_key_add(name='Basis')
flat=ob.shape_key_add(name='Tailored_flat_rest_pattern');flat.data.foreach_set('co',pattern.astype(np.float32).ravel());flat.value=0
assert c.digest([list(v.co) for v in flat.data])==rec['physical_pattern_sha256']
for i,q in enumerate(roots):
    k=ob.shape_key_add(name=f'R109F_Input_{i:03d}');k.data.foreach_set('co',q.astype(np.float32).ravel())
    for j in range(145):k.value=float(i==j);k.keyframe_insert('value',frame=j+1)
    k.value=0
for fc in me.shape_keys.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
    fc.modifiers.new('CYCLES')
ob.modifiers.remove(mod);mod=ob.modifiers.new('R109F Fresh Native Cloth Verified Pattern and Pins','CLOTH')
settings.pop('rest_shape_key')
for target,values in [(mod.settings,settings),(mod.collision_settings,collisions),(mod.settings.effector_weights,weights)]:
    for key,value in values.items():setattr(target,key,value)
mod.settings.rest_shape_key=flat;mod.show_viewport=mod.show_render=True
bpy.context.view_layer.objects.active=ob
while list(ob.modifiers).index(mod)>0:bpy.ops.object.modifier_move_up(modifier=mod.name)
mod.point_cache.frame_start=1;mod.point_cache.frame_end=1441
me.update();me.shape_keys.update_tag();retain();s.frame_set(0);bpy.context.view_layer.update()
before={'physical_pattern_index':list(me.shape_keys.key_blocks).index(flat),
        'original_uv_exact':all(np.array_equal(np.array([list(v.uv) for v in me.uv_layers[u.name].data]),np.array([list(v.uv) for v in u.data])) for u in old.uv_layers),
        'original_topology_exact':faces==[list(p.vertices) for p in me.polygons] and edges==[list(e.vertices) for e in me.edges],
        'original_weights_exact':True,'weights_sha256':c.digest(original_weights)}
assert before['original_uv_exact'] and before['original_topology_exact']
dest=W/'head_turn_Native_Setup_F.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
def sample(use_pattern):
    bpy.ops.wm.open_mainfile(filepath=str(dest));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth']
    mod=next(m for m in ob.modifiers if m.type=='CLOTH');mod.settings.rest_shape_key=ob.data.shape_keys.key_blocks['Tailored_flat_rest_pattern'] if use_pattern else None
    ob.data.update();ob.data.shape_keys.update_tag();out=[]
    for f in range(1,6):s.frame_set(f);bpy.context.view_layer.update();out.append(gk.world_mesh(ob)[0])
    return np.array(out)
a=sample(True);b=sample(False)
delta=float(np.max(np.abs(a-b)));pin=float(np.max(np.abs(a[:,:15]-roots[:5,:15])))
report={**before,'candidate_setup_sha256':sha(dest),'physical_pattern_sha256':rec['physical_pattern_sha256'],
        'native_frames_each':5,'actual_pattern_on_off_difference_m':delta,'actual_pinned15_error_m':pin,
        'result':'CHANGED with preserved pins' if delta>1e-5 and pin<3e-6 else 'FAILED; long bake blocked',
        'scope':'Actual cold native physics-path comparison; no full action, contact or visual pass.'}
(H/'fresh_mesh_F_regression.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
np.savez_compressed(W/'fresh_mesh_F_first5.npz',pattern=a,no_pattern=b)
assert delta>1e-5 and pin<3e-6,report
new=dict(rec);new.update(setup=dest.relative_to(R).as_posix(),setup_sha256=sha(dest),cache_version='F',
    cloth_solver='Cold fresh Blender4.4 native Cloth cage/key/modifier with exact original topology/UV/weights and physical flat pattern. Five-frame pattern on/off output and hard-pin readback verified before long bake.')
(H/'head_turn_setup_receipt_F.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
(H/'head_turn_setup_receipt.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
print('## R109 actual pattern/pin regression',delta,pin,flush=True)

"""Fresh private cage/key IDs, original surface/UVs and index1 physical pattern."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
rec=read(H/'head_turn_setup_receipt_C.json');p=R/rec['setup'];assert sha(p)==rec['setup_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth'];old=ob.data
roots=np.load(W/'head_turn_input_A.npz')['cape'];pattern=np.array([list(v.co) for v in old.shape_keys.key_blocks['R109C_Original_Tailored_Flat_Rest_Pattern'].data])
edges=[list(e.vertices) for e in old.edges];faces=[list(p.vertices) for p in old.polygons]
me=bpy.data.meshes.new('R109E Original Cage Fresh Physics Data')
me.from_pydata(roots[0].tolist(),edges,faces);me.update()
for mat in old.materials:me.materials.append(mat)
for a,b in zip(me.polygons,old.polygons):a.material_index=b.material_index;a.use_smooth=b.use_smooth
for uv in old.uv_layers:
    layer=me.uv_layers.new(name=uv.name);coords=np.array([list(v.uv) for v in uv.data]);layer.data.foreach_set('uv',coords.astype(np.float32).ravel())
for a,b in zip(me.vertices,old.vertices):
    for g in b.groups:ob.vertex_groups[g.group].add([a.index],g.weight,'REPLACE')
ob.data=me;ob.shape_key_add(name='Basis')
flat=ob.shape_key_add(name='Tailored_flat_rest_pattern');flat.data.foreach_set('co',pattern.astype(np.float32).ravel());flat.value=0
assert c.digest([list(v.co) for v in flat.data])==rec['physical_pattern_sha256']
for i,q in enumerate(roots):
    k=ob.shape_key_add(name=f'R109E_Input_{i:03d}');k.data.foreach_set('co',q.astype(np.float32).ravel())
    for j in range(145):k.value=float(i==j);k.keyframe_insert('value',frame=j+1)
    k.value=0
for fc in me.shape_keys.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
    fc.modifiers.new('CYCLES')
me.update();me.shape_keys.update_tag()
mod=next(m for m in ob.modifiers if m.type=='CLOTH');mod.settings.rest_shape_key=flat
assert mod.settings.use_dynamic_mesh==False
before={ 'physical_pattern_index':list(me.shape_keys.key_blocks).index(flat),
    'original_uv_exact':all(np.array_equal(np.array([list(v.uv) for v in me.uv_layers[u.name].data]),np.array([list(v.uv) for v in u.data])) for u in old.uv_layers),
    'original_topology_exact':faces==[list(p.vertices) for p in me.polygons] and edges==[list(e.vertices) for e in me.edges]}
assert before['original_uv_exact'] and before['original_topology_exact']
dest=W/'head_turn_Native_Setup_E.blend';assert not dest.exists()
retain();s.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
frames=[]
for f in range(1,6):s.frame_set(f);bpy.context.view_layer.update();frames.append(gk.world_mesh(ob)[0])
a=np.array(frames);b=np.load(W/'head_turn_native_cloth_B_cycle_01.npz')['raw'][:5];delta=float(np.max(np.abs(a-b)))
report={**before,'candidate_setup_sha256':sha(dest),'physical_pattern_sha256':rec['physical_pattern_sha256'],
    'native_frames':5,'actual_max_difference_vs_failed_B_m':delta,'result':'CHANGED' if delta>1e-5 else 'UNCHANGED; long bake blocked',
    'scope':'Actual physics-path comparison; no full action, contact or visual pass.'}
(H/'fresh_mesh_regression.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
np.savez_compressed(W/'fresh_mesh_E_first5.npz',candidate=a,failed=b)
assert delta>1e-5,'Fresh cage/pattern path still ineffective; retain evidence'
new=dict(rec);new.update(setup=dest.relative_to(R).as_posix(),setup_sha256=sha(dest),cache_version='E',
    cloth_solver='Blender4.4 native Cloth on fresh private cage/key IDs with exact original topology/UVs and index1 preserved physical rest pattern. Actual short output regression before long bake; original rigs/meshes unchanged.')
(H/'head_turn_setup_receipt_E.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
(H/'head_turn_setup_receipt.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
print('## R109 fresh original cage and pattern actual-output difference',delta,flush=True)

"""Reopen the refined physical input and original120 nominal attachments."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import anim_cookbook as ac
folder=Path(bpy.data.filepath).parent;root=folder.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
fixture_path=root/'shoulder_v1/audited_target_fixture.npz';fixture=np.load(fixture_path)
meta=json.loads((root/'shoulder_v1/audited_target_fixture.json').read_text());assert sha(fixture_path)==meta['fixture_sha256']
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
weights={v.index:x.weight for v in cloth.data.vertices for x in v.groups if x.group==group.index and x.weight>0};pins=sorted(weights)
assert np.array_equal(pins,fixture['pins']) and len(pins)==120 and all(abs(w-.999)<1e-7 for w in weights.values())
assert len(cloth.data.vertices)==2754 and all(i<2580 for i in pins)
keys=cloth.data.shape_keys.key_blocks
targets=np.array([[tuple(keys[f'Neckline target {f:03d}'].data[i].co) for i in pins] for f in range(1,445)],dtype=np.float32)
assert np.array_equal(targets,fixture['positions'])
curves=[dict(path=f.data_path,index=f.array_index,keys=[dict(co=list(k.co),interpolation=k.interpolation) for k in f.keyframe_points]) for f in ac.channelbag(cloth.data.shape_keys.animation_data.action).fcurves]
assert curves==meta['controller'] and cloth.parent is None and cloth.animation_data is None
assert np.array_equal(np.array(cloth.matrix_world),fixture['world_matrix'])
rest=np.array([tuple(v.co) for v in keys['Fixed connected fabric rest'].data],dtype=np.float32)
fit=np.load(root/'rest_guard_fit_v5/rest_fit.npz');expected=fixture['rest'].copy();mask=np.arange(2580)<1491;mask[pins]=False;expected[mask]=fit['positions'][mask]
assert np.array_equal(rest[:2580],expected)
design_path=folder/'refined_physical_input.npz';design=np.load(design_path,allow_pickle=True)
assert np.array_equal(rest,design['rest']) and [list(p.vertices) for p in cloth.data.polygons]==design['faces'].tolist()
assert np.array_equal(np.array([p.material_index for p in cloth.data.polygons]),design['material_indices'])
assert np.array_equal(np.array([tuple(p.uv) for p in cloth.data.uv_layers.active.data]),design['uv'])
assert cl.settings.quality==48 and abs(cl.settings.mass-.05)<1e-8
assert cl.collision_settings.use_collision and cl.collision_settings.use_self_collision and not cl.collision_settings.vertex_group_object_collisions and not cl.collision_settings.vertex_group_self_collisions
record=dict(kind='SAVED_REFINED_ELASTIC_NOMINAL_TARGET_EQUIVALENCE',setup_sha256=sha(bpy.data.filepath),
 pins=120,target_frames=444,physical_vertices=2754,original2580_rest_exact=True,new_vertices_free=True,
 targets_world_controller_bitwise_equal=True,physical_input_uv_material_face_layout_exact=True,
 physical_input_sha256=sha(design_path),actual_goal_weight=.999,physical_pins_exact=False,pass_targets=True,
 scope='Actual saved original120 targets/full444-key controller/world matrix exact. Original2580 rest equals V5;174 extra points free. Refined design topology/UV/material indices exact. Setup only; no physical-cloth or visual acceptance.')
(folder/'shoulder_target_audit.json').write_text(json.dumps(record,indent=2));print('## Refined saved original goals and physical design verified',flush=True)

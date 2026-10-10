"""Independent saved120-goal/rest/controller gate for the fitted native route.

Also supplies the parent builder's required target-receipt artifact; the first
fitted adapter writes the initial shell receipt but omits that separate file.
This actual reopened verification is not a fabricated in-memory declaration.
"""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import anim_cookbook as ac
folder=Path(bpy.data.filepath).parent;root=folder.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
fixture=json.loads((root/'shoulder_v1/audited_target_fixture.json').read_text());data=np.load(root/'shoulder_v1/audited_target_fixture.npz')
assert sha(root/'shoulder_v1/audited_target_fixture.npz')==fixture['fixture_sha256']
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
weights={v.index:g.weight for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0};pins=sorted(weights)
assert np.array_equal(np.array(pins),data['pins']) and len(pins)==120 and all(w==1 for w in weights.values())
keys=cloth.data.shape_keys.key_blocks
targets=np.array([[tuple(keys[f'Neckline target {f:03d}'].data[i].co) for i in pins] for f in range(1,445)],dtype=np.float32)
assert np.array_equal(targets,data['positions'])
curves=[dict(path=f.data_path,index=f.array_index,keys=[dict(co=list(k.co),interpolation=k.interpolation) for k in f.keyframe_points]) for f in ac.channelbag(cloth.data.shape_keys.animation_data.action).fcurves]
assert curves==fixture['controller'] and cloth.parent is None and cloth.animation_data is None
assert np.array_equal(np.array(cloth.matrix_world),data['world_matrix'])
rest=np.array([tuple(v.co) for v in keys['Fixed connected fabric rest'].data],dtype=np.float32);fit=np.load(root/'rest_fit_v4/rest_fit.npz')
expected=data['rest'].copy();mask=np.arange(len(rest))<1491;mask[pins]=False;expected[mask]=fit['positions'][mask]
assert np.array_equal(rest,expected) and np.array_equal(rest[pins],data['rest'][pins]) and np.array_equal(rest[1491:],data['rest'][1491:])
assert cl.settings.quality==24 and abs(cl.settings.mass-.05)<1e-8
assert cl.collision_settings.use_collision and cl.collision_settings.use_self_collision and not cl.collision_settings.vertex_group_object_collisions and not cl.collision_settings.vertex_group_self_collisions
gate=json.loads((folder/'initial_fitted_rest_gate.json').read_text());assert gate['pass_initial_shell'] and not gate['contacts']
record=dict(kind='SAVED_FITTED_REST_EXACT_TARGET_EQUIVALENCE',setup_sha256=sha(bpy.data.filepath),
    pins=120,target_frames=444,reference_samples=649,direct_clearance_samples_this_gate=0,
    targets_world_controller_bitwise_equal=True,free_mantle_rest_intentionally_changed=True,
    anchors_lower_cape_rest_exact=True,new_rest_matches_fitted_input=True,weights_all_one=True,pass_targets=True,
    fixture_sha256=fixture['fixture_sha256'],initial_shell_gate_sha256=sha(folder/'initial_fitted_rest_gate.json'),
    scope='Actual reopened saved120 goals, all444 target keys, full controller/world transform equal previously649-time audited fixture. Free mantle rest equals explicitly fitted3D input; anchors/lower cape exact. No repeated point-distance sweep claimed. This independently supplies the parent target artifact; full native/saved body/cloth/floor/structure/visual checks remain required.')
(folder/'shoulder_target_audit.json').write_text(json.dumps(record,indent=2));print('## Saved fitted-rest targets/controller/inputs verified',flush=True)

"""Reopened actual initial-fit-only regression and exact43 target/controller gate."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import anim_cookbook as ac
candidate=Path(bpy.data.filepath);folder=candidate.parent;root=folder.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
fixture=np.load(root/'shoulder_v1/audited_target_fixture.npz');meta=json.loads((root/'shoulder_v1/audited_target_fixture.json').read_text())
assert sha(root/'shoulder_v1/audited_target_fixture.npz')==meta['fixture_sha256']
fit=np.load(root/'rest_self_fit_v1/rest_self_fit.npz')
original=np.load(root/'feasible_shoulders_v1/refined_physical_input.npz',allow_pickle=True)
expected=original['rest']+(fit['positions']-fit['initial']).astype(np.float32)
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
weights={v.index:g.weight for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0};pins=sorted(weights)
assert np.array_equal(pins,fit['fixed']) and len(pins)==43 and all(w==1 for w in weights.values())
keys=cloth.data.shape_keys.key_blocks
targets=np.array([[tuple(keys[f'Neckline target {f:03d}'].data[i].co) for i in pins] for f in range(1,445)],dtype=np.float32)
selection=[list(fixture['pins']).index(i) for i in pins]
assert np.array_equal(targets,fixture['positions'][:,selection])
free=np.ones(2754,dtype=bool);free[pins]=False
for key in keys:
    actual=np.array([tuple(p.co) for p in key.data],dtype=np.float32)
    assert np.array_equal(actual[free],expected[free]),key.name
assert np.array_equal(np.array([tuple(p.co) for p in keys['Fixed connected fabric rest'].data],dtype=np.float32),expected)
curves=[dict(path=f.data_path,index=f.array_index,keys=[dict(co=list(k.co),interpolation=k.interpolation) for k in f.keyframe_points]) for f in ac.channelbag(cloth.data.shape_keys.animation_data.action).fcurves]
assert curves==meta['controller'] and cloth.parent is None and cloth.animation_data is None
assert np.array_equal(np.array(cloth.matrix_world),fixture['world_matrix'])
design=np.load(folder/'refined_physical_input.npz',allow_pickle=True);original=np.load(root/'feasible_shoulders_v1/refined_physical_input.npz',allow_pickle=True)
assert np.array_equal(design['rest'],expected)
for name in ['faces','material_indices','uv']:assert np.array_equal(design[name],original[name]),name
assert [list(p.vertices) for p in cloth.data.polygons]==design['faces'].tolist()
assert np.array_equal(np.array([p.material_index for p in cloth.data.polygons]),design['material_indices'])
assert np.array_equal(np.array([tuple(p.uv) for p in cloth.data.uv_layers.active.data]),design['uv'])
assert np.array_equal(expected[1491:2580],original['rest'][1491:2580]) and np.array_equal(expected[pins],original['rest'][pins])
# Reuse the actual RNA serializer, preserving its failed first-version bytes.
inspection=(here/'audit_garment_mass_setup_v1.py').read_text();prefix=inspection[:inspection.index('B=snapshot();')]
prefix=prefix.replace('list(value) if p.is_array else value',"list(value) if getattr(p,'is_array',False) else value")
exec(compile(prefix,str(here/'audit_garment_mass_setup_v1.py'),'exec'),globals())
baseline=root/'feasible_shoulders_v1/Lord_Death_Unified_NATIVE_SETUP.blend'
B=snapshot();bpy.ops.wm.open_mainfile(filepath=str(baseline));A=snapshot()
differences={key:[name for name in set(A[key])|set(B[key]) if A[key].get(name)!=B[key].get(name)] for key in ['settings','contact','effectors','colliders']}
assert all(not values for values in differences.values()),differences
assert A['rest_rig']==B['rest_rig']
assert A['targets_sha256']!=B['targets_sha256'],'Expected only initial free-fabric coordinates to change'
record=dict(pass_setup=True,pins=43,exact_fixed_targets=43,target_frames=444,full_controller_exact=True,free_key_positions_match_fit=True,
    initial_rest_matches_fit=True,actual_settings_differences=differences,rest_rig_exact=True,topology_uv_material_layout_exact=True,
    lower_cape_exact=True,physical_pins_exact=False,setup_sha256=sha(candidate),baseline_setup_sha256=sha(baseline),
    fit_sha256=sha(root/'rest_self_fit_v1/rest_self_fit.npz'),
    scope='Reopened actual selected43 targets/all444 keys/controller exact; only free initial cloth coordinates change. Settings/contact/effectors/all active collider settings/rest rig exact. Topology/UV/material indices and lower cape unchanged. Setup proof, not completed simulation or visual acceptance.')
(folder/'self_clear_setup_audit.json').write_text(json.dumps(record,indent=2));print('## Self-clear initial-fit-only setup and43 full target/controller proof PASS',flush=True)

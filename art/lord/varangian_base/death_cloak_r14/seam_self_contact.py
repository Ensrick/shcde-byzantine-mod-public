"""Exact already-audited target equivalence and a twelve-vertex seam shim.

Only internal cloth self contact changes. Actual body/gear collision and final
whole-garment clearance remain mandatory. This is a controlled hypothesis.
"""
import bpy,json,numpy as np
from pathlib import Path
FIXTURE_FOLDER=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/shoulder_v1')
def compare_fixture_targets():
 assert sha(FIXTURE_FOLDER/'audited_target_fixture.json')=='bebc4aa2977e7be3583696bcb612bb363d8d8a114ee258297f7583cbb08d332c'
 fixture=json.loads((FIXTURE_FOLDER/'audited_target_fixture.json').read_text())
 assert sha(FIXTURE_FOLDER/'audited_target_fixture.npz')==fixture['fixture_sha256']
 assert sha(FIXTURE_FOLDER/'shoulder_saved_target_audit.json')==fixture['target_audit_sha256']
 assert sha(source)==fixture['source_sha256'] and fixture['samples_audited']==649
 data=np.load(FIXTURE_FOLDER/'audited_target_fixture.npz');keys=cloth.data.shape_keys.key_blocks
 actual=np.array([[tuple(keys[f'Neckline target {f:03d}'].data[i].co) for i in pins] for f in range(1,445)],dtype=np.float32)
 actual_rest=np.array([tuple(v.co) for v in keys['Fixed connected fabric rest'].data],dtype=np.float32)
 assert np.array_equal(np.array(pins),data['pins']) and np.array_equal(actual,data['positions']) and np.array_equal(actual_rest,data['rest'])
 assert cloth.parent is None and cloth.animation_data is None and np.array_equal(np.array(cloth.matrix_world),data['world_matrix'])
 curves=[dict(path=f.data_path,index=f.array_index,keys=[dict(co=list(k.co),interpolation=k.interpolation) for k in f.keyframe_points]) for f in ac.channelbag(cloth.data.shape_keys.animation_data.action).fcurves]
 assert curves==fixture['controller'] and len(actual_pins)==120 and all(w==1 for w in actual_pins.values())
 receipt=dict(kind='EXACT_TARGET_EQUIVALENCE',fixture_sha256=sha(FIXTURE_FOLDER/'audited_target_fixture.npz'),fixture_receipt_sha256=sha(FIXTURE_FOLDER/'audited_target_fixture.json'),reference_audit_sha256=fixture['target_audit_sha256'],reference_samples=649,direct_clearance_samples_this_gate=0,pins=120,target_frames=444,targets_rest_world_controller_bitwise_equal=True,pass_targets=True,
  scope='Every generated target coordinate, fixed rest, static world matrix, mass weights and complete linear controller equal the already649-time audited setup, on the identical immutable body source. This gate derives clearance by exact equivalence; it does not rerun649 distances. New saved and simulated garment audits remain required.')
 (out/'shoulder_target_audit.json').write_text(json.dumps(receipt,indent=2))
 print('## Exact audited target equivalence PASS; no repeated distance solve',flush=True)

def add_seam_self_contact_exclusion():
 assert sha(FIXTURE_FOLDER/'audited_target_fixture.json')=='bebc4aa2977e7be3583696bcb612bb363d8d8a114ee258297f7583cbb08d332c'
 fixture=json.loads((FIXTURE_FOLDER/'audited_target_fixture.json').read_text());ids=fixture['seam_vertices'];assert len(ids)==12
 cloth.data.calc_loop_triangles();tri=[tuple(t.vertices) for t in cloth.data.loop_triangles]
 excluded=[i for i,t in enumerate(tri) if set(t)<=set(ids)]
 assert 0<len(excluded)<=32 and fixture['eligible_seam_self_pairs']
 for pair in fixture['eligible_seam_self_pairs']:assert all(i in excluded for i in pair['triangles'])
 assert c.use_collision and c.use_self_collision and not c.vertex_group_object_collisions and not c.vertex_group_self_collisions
 group=cloth.vertex_groups.new(name='R14 tiny sewn collar self-contact exception');group.add(ids,1,'REPLACE');c.vertex_group_self_collisions=group.name
 weights={v.index:g.weight for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0}
 assert set(weights)==set(ids) and all(w==1 for w in weights.values()) and not c.vertex_group_object_collisions
 (out/'seam_self_contact_setup.json').write_text(json.dumps(dict(vertices=ids,excluded_self_triangles=excluded,formerly_eligible_pairs=len(fixture['eligible_seam_self_pairs']),body_collision_exclusion='',all_body_checks_retained=True,
  scope='Twelve vertices at the sub0.5mm sewn collar junction; only all-contained triangles excluded from internal cloth self contact. All actual body/equipment/floor collision and final whole-cloth gates remain active. Not a proven clipping correction.'),indent=2))
 print('## Tiny sewn-seam self contact exception',len(ids),'vertices',len(excluded),'triangles',flush=True)

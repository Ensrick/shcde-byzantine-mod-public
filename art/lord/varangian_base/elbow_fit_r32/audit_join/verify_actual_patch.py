"""Independent saved-array identity proof for exact source elbow additions.

Does not run Blender. Geometry-query receipts transfer only when their full
source surfaces and proposed patch paths match the freshly captured native
coordinates and triangles exactly. Any mismatch aborts rather than using the
proposed source-path receipts as actual-native evidence.
"""
import hashlib,json,sys
from pathlib import Path
import numpy as np

BASE=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
CAP=Path(sys.argv[1]);OUT=Path(sys.argv[2]);OUT.mkdir(parents=True,exist_ok=False)
PLAN=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_plan_v2/patch_plan.json')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
source=json.loads((BASE/'baseline.json').read_text());sr=json.loads((BASE/'receipt.json').read_text())
candidate=json.loads((CAP/'candidate.json').read_text());cr=json.loads((CAP/'receipt.json').read_text())
assert source['source_sha256']==candidate['source_sha256']==cr['source_sha256']=='6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
for fn in ['baseline.json','motion.npz']:assert sha(BASE/fn)==sr['files'][fn]
for fn,expected in cr['files'].items():assert sha(CAP/fn)==expected,(fn,'candidate capture changed')
assert sha(Path(candidate['candidate']))==candidate['candidate_sha256']==cr['candidate_sha256']
assert sha(PLAN)=='34c500119a2c998fc13b1ad8f2608800a81159d3f3abf13666cf4464f80ce704'
plan=json.loads(PLAN.read_text());s=np.load(BASE/'motion.npz');c=np.load(CAP/'motion.npz')
nonworld=[k for k in s.files if not k.startswith('world_')]
for k in nonworld:assert np.array_equal(s[k],c[k]),(k,'existing native landmark/rig path mismatch')
source_checks={}
for name,o in source['objects'].items():
    q=candidate['objects'][name]
    for k in ['state','triangles','edges','face_material_indices','matrix_world','visibility','source_id_attributes','modifiers']:
        assert o[k]==q[k],(name,k,'existing captured surface changed')
    a=s['world_'+str(o['index'])];b=c['world_'+str(q['index'])]
    assert a.shape==b.shape and np.isfinite(b).all() and np.array_equal(a,b),(name,'existing native world path differs')
    source_checks[name]={'vertices':a.shape[1],'phases':a.shape[0],'world_path_max_delta_m':0.0,
        'raw_topology_named_skin_binding_visibility_exact':True}
patch_checks={}
for name,p in plan['patches'].items():
    o=candidate['objects'][name];state=o['state'];src=source['objects'][p['source_object']]
    for field in ['co','faces','uv','weights','groups','materials']:
        assert state[field]==p['expected_'+field],(name,field,'native patch differs from exact plan')
    assert o['edges']==p['expected_edges']
    assert o['face_material_indices']==p['expected_material_indices']
    assert o['triangles']==p['expected_faces'],'Original selected faces are exact native triangles'
    assert o['modifiers']==p['expected_modifiers']
    assert o['source_id_attributes'][p['attribute_vertex']]==[i+1 for i in p['source_vertex_ids']]
    assert o['source_id_attributes'][p['attribute_face']]==[i+1 for i in p['source_face_ids']]
    expected=s['world_'+str(src['index'])][:,p['source_vertex_ids']]
    actual=c['world_'+str(o['index'])]
    assert actual.shape==expected.shape and np.isfinite(actual).all()
    assert np.array_equal(expected,actual),(name,'Source-subset path differs; actual geometric re-evaluation required')
    patch_checks[name]={'vertices':actual.shape[1],'faces':len(o['triangles']),'phases':actual.shape[0],
        'raw_source_face_co_uv_named_skin_edges_binding_exact':True,'world_source_subset_delta_m':0.0}
evidence_root=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_join')
paths=['patch_expected_v1/expected_source_union.json','patch_remaining_v1/remaining_source_rays.json','patch_expected_contacts_v1/contacts.json']
inherited={p:{'path':str(evidence_root/p),'sha256':sha(evidence_root/p)} for p in paths}
v1=json.loads(Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_plan_v1/patch_plan.json').read_text())
for name,p in plan['patches'].items():
    for field in ['source_vertex_ids','source_face_ids','expected_co','expected_faces','expected_uv','expected_weights','expected_materials']:
        assert p[field]==v1['patches'][name][field],(name,field,'Earlier source path plan does not transfer')
report={'status':'PASS ACTUAL NATIVE SOURCE-PATCH ARRAY/RAW IDENTITY; COVERAGE/CONTACT LIMITS REMAIN',
    'source_sha256':source['source_sha256'],'candidate_sha256':candidate['candidate_sha256'],
    'candidate_receipt_sha256':sha(CAP/'receipt.json'),'candidate_motion_sha256':sha(CAP/'motion.npz'),
    'patch_plan_sha256':sha(PLAN),'existing_surfaces':source_checks,'existing_landmark_array_keys_exact':nonworld,
    'actual_patch_source_identity':patch_checks,'transferred_geometric_evidence':inherited,
    'reason':'All real saved candidate adjoining surfaces and each new source subset path are bit-exact with the source/path query inputs; identical native triangles imply identical query results. No virtual fitting or hypothetical geometry substituted.',
    'limits':'Independent coordinate/raw identity proof only. The inherited ring/crossing diagnostics retain their documented limitations. Native visual seam, naturalness, garment laps, equipped cape, other actions and author acceptance remain separate.'}
(OUT/'identity_receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps({'status':report['status'],'source_surfaces':len(source_checks),'patches':patch_checks}),flush=True)

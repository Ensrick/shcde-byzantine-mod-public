"""Strict real saved-capture inputs for fitted-only new elbow patches."""
import hashlib,json
from pathlib import Path
import numpy as np

BASE=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
SOURCE='6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def load(cap,planpath):
    cap=Path(cap);planpath=Path(planpath)
    sm=json.loads((BASE/'baseline.json').read_text());sr=json.loads((BASE/'receipt.json').read_text())
    cm=json.loads((cap/'candidate.json').read_text());cr=json.loads((cap/'receipt.json').read_text())
    audit=json.loads((cap/'audit.json').read_text());assert audit['status']=='PASS'
    authority=json.loads((cap/'plan_authority.json').read_text());root_plan=json.loads((cap/'plan.json').read_text())
    assert sm['source_sha256']==cm['source_sha256']==cr['source_sha256']==SOURCE
    for fn in ['baseline.json','motion.npz']:assert sha(BASE/fn)==sr['files'][fn]
    for fn,digest in cr['files'].items():assert sha(cap/fn)==digest,(fn,'Saved capture changed')
    assert sha(cm['candidate'])==cm['candidate_sha256']==cr['candidate_sha256']
    assert authority['candidate_sha256']==cm['candidate_sha256']
    assert sha(cap/'plan.json')==authority['plan_file_sha256']
    assert sha(planpath)=='7a9ef71739f9364566fb381bfd3b5b1255491b2e50ef5e17187cc739647737f7','Expected specifically authorized frozen .72 donor plan'
    plan=json.loads(planpath.read_text());assert plan['source_sha256']==SOURCE
    s=np.load(BASE/'motion.npz');c=np.load(cap/'motion.npz');held={}
    for k in s.files:
        if not k.startswith('world_'):assert np.array_equal(s[k],c[k]),(k,'Protected rig/grip changed')
    for n,o in sm['objects'].items():
        q=cm['objects'][n]
        for k in ['state','triangles','edges','face_material_indices','matrix_world','visibility','source_id_attributes','modifiers']:
            assert o[k]==q[k],(n,k,'Existing captured surface changed')
        expected=s['world_'+str(o['index'])];actual=c['world_'+str(q['index'])]
        assert actual.shape==expected.shape and np.isfinite(actual).all() and np.array_equal(actual,expected),(n,'Existing world path changed')
        held[n]={'vertices':actual.shape[1],'phases':actual.shape[0],'native_world_delta_m':0.0}
    checks={}
    for name,p in plan['patches'].items():
        o=cm['objects'][name];q=o['state'];source=sm['objects'][p['source_object']];ids=p['source_vertex_ids']
        assert len(ids)>0 and len(set(ids))==len(ids) and len(p['source_face_ids'])>0
        for k in ['co','faces','uv','weights','groups','materials']:
            assert q[k]==p['expected_'+k],(name,k,'New patch not frozen fitted plan')
            assert q[k]==root_plan['objects'][name]['expected_state'][k],(name,k,'Native patch differs from selected root authority')
        assert root_plan['objects'][name]['source_vertex_ids']==ids
        assert root_plan['objects'][name]['source_face_ids']==p['source_face_ids']
        assert [list(row.items()) for row in q['weights']]==[list(row.items()) for row in p['expected_weights']]
        assert o['triangles']==p['expected_faces'] and o['edges']==p['expected_edges']
        assert o['face_material_indices']==p['expected_material_indices'] and o['modifiers']==p['expected_modifiers']
        assert o['source_id_attributes'][p['attribute_vertex']]==[i+1 for i in ids]
        assert o['source_id_attributes'][p['attribute_face']]==[i+1 for i in p['source_face_ids']]
        assert p['source_co']==[source['state']['co'][i] for i in ids]
        assert p['expected_weights']==[source['state']['weights'][i] for i in ids]
        assert p['expected_groups']==source['state']['groups']
        assert [[ids[i] for i in face] for face in p['expected_faces']]==[source['state']['faces'][i] for i in p['source_face_ids']]
        # Reconstruct the prescribed new-mesh-only inset from actual source
        # anatomy. Do not accept plan-provided centerlines as independent proof.
        side=['l','r'].index(name[-1]);S,E,W=np.array(sm['rest_heads_local'])[side]
        upper=(E-S)/np.linalg.norm(E-S);lower=(W-E)/np.linalg.norm(W-E)
        raw=np.array(p['source_co']);branch=((raw-E)@lower>=0).astype(int)
        axes=np.where(branch[:,None]==0,upper,lower);origins=np.where(branch[:,None]==0,S,E)
        axial=np.sum((raw-origins)*axes,axis=1);centers=origins+axial[:,None]*axes
        rule=p['fitting_rule'];factor=rule['factor']
        assert rule['kind']=='piecewise_bone_centerline_radial_inset' and factor==.72
        fitted=(centers+factor*(raw-centers)).astype(np.float32).astype(float)
        assert np.array_equal(fitted,np.array(q['co'])),(name,'New co is not direct source radial rule')
        assert np.max(abs(np.sum((fitted-raw)*axes,axis=1)))<1e-7
        actual=c['world_'+str(o['index'])];assert actual.shape==(len(s['frames']),len(ids),3) and np.isfinite(actual).all()
        original=s['world_'+str(source['index'])][:,ids]
        checks[name]={'vertices':len(ids),'triangles':len(o['triangles']),'phases':len(s['frames']),
            'source_co_uv_faces_skin_ids_and_binding_exact_except_prescribed_radial_inset':True,
            'radial_factor':factor,'max_raw_coordinate_delta_m':float(np.linalg.norm(fitted-raw,axis=1).max()),
            'max_native_delta_from_unfitted_original_source_path_m':float(np.linalg.norm(actual-original,axis=2).max())}
    return dict(source_meta=sm,candidate_meta=cm,source=s,candidate=c,plan=plan,
        existing_surface_checks=held,patch_checks=checks,source_sha256=SOURCE,
        candidate_sha256=cm['candidate_sha256'],capture_receipt_sha256=sha(cap/'receipt.json'),
        source_motion_sha256=sha(BASE/'motion.npz'),candidate_motion_sha256=sha(cap/'motion.npz'),
        fitted_plan_sha256=sha(planpath))

"""Reject stale/failed axe inputs and unapproved 3D source before sprite work."""
import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def validate(require_author=True):
    r=json.loads((OUT/'build_v3_receipt.json').read_bytes())
    assert sha(ROOT/r['source'])==r['source_sha256'], 'Protected source changed'
    assert sha(ROOT/r['candidate']['path'])==r['candidate']['sha256'], 'Candidate changed after saved checks'
    checks=json.loads((OUT/'saved_v3_checks.json').read_bytes())
    assert checks['reopened_samples']==769 and checks['bones']==65
    assert checks['passed_attachment'] and checks['belt_pivot_error_max_m']<1e-5
    assert checks['body_error_max']<2e-5 and checks['other_objects_error_max']<2e-5
    assert checks['all_mesh_uv_weight_material_slot_hashes_equal'] and checks['visibility_equal'] and checks['protected_action_assignments_equal']
    assert checks['contacts_sample_count']==97 and checks['contact_objects']
    assert not any(p['crossings'] for p in checks['contacts'])
    phases=json.loads((OUT/'native_guard.json').read_bytes())
    assert len(phases['candidate']['rows'])==64 and phases['baseline']['maximum_pivot_error_m']>.05
    assert phases['candidate']['maximum_pivot_error_m']<1e-5 and phases['candidate']['maximum_tilt_error_deg']<.01
    assert phases['candidate']['minimum_outward_dot']>.999 and phases['candidate']['loop_matrix_error']<2e-5
    manifest=json.loads((OUT/'manifest.json').read_bytes())
    assert manifest['candidate']==r['candidate'] and manifest['state'] in ('PROPOSED','AUTHOR_APPROVED')
    for p in manifest['evidence']:assert sha(ROOT/p['path'])==p['sha256'], 'Stale evidence '+p['path']
    assert manifest['visual_review']['complete_loop_inspected']
    if require_author:
        approval=H/'approval.json';assert approval.exists(), 'Corrected attachment awaits author 3D review'
        a=json.loads(approval.read_bytes());assert a['source']==r['candidate'] and a['author_approved'] and a['quote'].strip()
    return {'passed_offline':True,'candidate':r['candidate'],'author_required':require_author}
if __name__=='__main__':print(json.dumps(validate(),indent=2))

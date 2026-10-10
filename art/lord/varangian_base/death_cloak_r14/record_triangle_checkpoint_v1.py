"""Freeze reproduced surface mismatch and controller red/green evidence."""
from pathlib import Path
import json,hashlib
here=Path(__file__).parent;root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
failure=load(root/'self_clear_rest_v2/rejection.json');assert failure['frame']==140 and failure['crossings']=={'Lord_Helmet_Cylinder.001':4}
surface=load(root/'self_clear_rest_v2/tessellation_140.json');assert surface['rows']['initial']['helmet_pairs']==0 and surface['rows']['deformed']['helmet_pairs']==4
red=load(root/'triangle_setup_probe_v2/evaluated_fixed43_targets.json');assert not red['pass_evaluated_targets'] and red['maximum_error_m']>1
old_slot=load(root/'self_clear_slot_v1/action_slot.json');bad_slot=load(root/'triangle_slot_v2/action_slot.json');assert old_slot['slot'] and bad_slot['slot'] is None
case=root/'explicit_triangles_v3';layout=load(case/'explicit_triangle_setup_audit.json');motion=load(case/'evaluated_fixed43_targets.json')
assert layout['pass_setup'] and motion['pass_evaluated_targets'] and motion['samples']==768 and motion['pins']==43
assert sha(case/'Lord_Death_Unified_NATIVE_SETUP.blend')==layout['setup_sha256']==motion['setup_sha256']
regression=load(root/'triangle_retained140_regression_v1/retained_frame_regression.json');assert regression['pass_same_frame_surface']
protected=load(case/'protected_sources_recheck.json');assert protected['all_unchanged']
record=dict(state='CHECKPOINT_ONLY',authorApproved=False,exported=False,installed=False,
    previous_failure=failure,surface_comparison=surface,controller_red=dict(maximum_error_m=red['maximum_error_m'],action_slot_missing=True,receipt_sha256=sha(root/'triangle_setup_probe_v2/evaluated_fixed43_targets.json')),
    controller_green=motion,actual_native_layout=layout,retained_frame_regression=regression,protected_sources=protected,
    selected_native_directory='explicit_triangles_v3',
    full_animation_review_complete=False,
    recipes={p.name:sha(p) for p in here.iterdir() if p.suffix in ['.py','.ps1']},
    scope='Proven failed quad-surface mismatch and missing action-slot regression. Explicit generated topology retains all keys/groups/controller/UV/material mapping; actual evaluated43 targets pass768 times. Old raw140 surface clears without moving points. Full new native action, saved/visual gates and author review still required.')
dest=here/'EXPLICIT_TRIANGLE_INPUT_CHECKPOINT_V1.json';assert not dest.exists();dest.write_text(json.dumps(record,indent=2)+'\n');print('Actual triangle/controller regression checkpoint frozen.')

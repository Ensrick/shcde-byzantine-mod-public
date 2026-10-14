"""Publish a strict cloth actor manifest and bounded saved-rest review."""
import hashlib
import json
import sys
from pathlib import Path

OWN = Path(__file__).resolve().parent
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions')


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    assert not path.exists(), ('Do not replace a published receipt', str(path))
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


audit_path = WORK / 'rest_saved_audit_v1/RESULT.json'
wrapper_path = WORK / 'rest_saved_audit_v1.json'
result = read(audit_path)
wrapper = read(wrapper_path)
assert wrapper['status'] == 'COMPLETE saved rest audit stage' and wrapper['exit_code'] == 0
assert wrapper['result_sha256'] == sha(audit_path)
assert sha(result['source']) == result['source_sha256']
assert sha(result['candidate']) == result['candidate_sha256']
rows_path = audit_path.with_name('PHASES.jsonl')
assets_path = audit_path.with_name('ASSETS.json')
assert sha(rows_path) == result['phases_sha256'] and sha(assets_path) == result['assets_sha256']
rows = [json.loads(line) for line in rows_path.read_text().splitlines()]
assert len(rows) == result['sample_count'] == 181
assert result['native_range'] == [240, 420] and result['fps'] == 60
assert [row['frame'] for row in result['post_action_holds']] == [421, 450, 540]
manifest = dict(
    action_id='rest', actor_scene=result['candidate'], actor_sha256=result['candidate_sha256'],
    frame_start=240, frame_end=420, fps=60, loop=True,
    source_motion_provenance=(
        'Exact complete approved Varangian_Danish_Alert_Idle_R1 body action from '
        'D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Alert_Idle.blend '
        '(SHA2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7), '
        'source0–90@30Hz copied to native240–420@60Hz without changing elapsed time. '
        'Current protected R38 arm bases, original fists, neutral wrists, actual mace mount and '
        'geometry/materials/weights/rest remain unchanged; this is a carrying rest-body adaptation. '
        'Saved active main-body action Lord_R39_Current_Arms_Approved_Rest_Body_60Hz. '
        'All181 saved phases, original full protected categories and actions, R26/R28 guards, '
        'actual current two-hand/mace frames and final holds are verified in the saved audit '
        f'{audit_path.as_posix()} SHA{sha(audit_path)}. '
        'Decorative scale/torso overlap differences remain unclassified for local/visual review. '
        'Fresh quiet-standing cape, multiview pixels and author acceptance remain pending.'))
sys.path.insert(0, str(OWN.parent / 'cloth_pipeline'))
from contract import validate_manifest
validate_manifest(manifest)
manifest_path = OWN / 'REST_ACTOR_V1.json'
write(manifest_path, manifest)

differences = []
for arm, targets in result['original_entry_contacts']['arm_torso'].items():
    for torso, entry in targets.items():
        values = [row['contacts']['arm_torso'][arm][torso] for row in rows]
        if min(values) != entry or max(values) != entry:
            differences.append(dict(arm=arm, torso=torso, entry_pairs=entry,
                                    minimum_pairs=min(values), maximum_pairs=max(values)))
trace = [json.loads(line) for line in Path(wrapper['memory_trace']).read_text().splitlines()]
review = dict(
    status='COMPLETE saved body/static/native-grasp audit; cloth/pixels/author acceptance pending',
    actor_manifest=str(manifest_path), actor_manifest_sha256=sha(manifest_path),
    actor_scene=result['candidate'], actor_sha256=result['candidate_sha256'],
    audit_receipt=str(audit_path), audit_receipt_sha256=sha(audit_path),
    complete_native_samples=181, native_frames=[240, 420], native_fps=60,
    protected_original_categories_receipt=str(assets_path), protected_original_categories_sha256=sha(assets_path),
    maximum_source_body_pose_error=result['maximum_source_body_pose_error'],
    maximum_current_arm_basis_error=result['maximum_current_arm_basis_error'],
    maximum_actual_mace_grasp_matrix_error=result['maximum_grasp_matrix_error'],
    maximum_source_body_joint_step_deg=result['maximum_native_body_joint_step_deg'],
    actual_visible_mesh_loop_max_component_m=result['actual_visible_mesh_loop_max_component_m'],
    actual_sole_baseline_displacement_max_m=max(row['actual_sole_baseline_displacement_max_m'] for row in rows),
    actual_sole_floor_min_z_m=min(row['actual_sole_floor_z_min_m'] for row in rows),
    actual_mace_helmet_crossing_pairs=max(max(row['contacts']['mace_helmet'].values()) for row in rows),
    exact_final_actor_holds=result['post_action_holds'],
    unclassified_decorative_overlap_changes=differences,
    owned_child_pid=wrapper['pid'], owned_child_closed=True, owned_native_exit=wrapper['exit_code'],
    elapsed_seconds=wrapper['elapsed_seconds'], owned_process_peak_RSS_bytes=max(row['child'].get('working', 0) for row in trace),
    available_memory_min_bytes=min(row['available'] for row in trace),
    wrapper_receipt=str(wrapper_path), wrapper_receipt_sha256=sha(wrapper_path),
    coverage=result['limitations'])
review_path = OWN / 'REST_BODY_REVIEW.json'
write(review_path, review)
print(json.dumps(dict(manifest=str(manifest_path), manifest_sha256=sha(manifest_path),
                      review=str(review_path), review_sha256=sha(review_path)), indent=2), flush=True)

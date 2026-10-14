"""Freeze reviewed native attack recipes/complete input evidence, no launch."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
SOURCE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


writer = OWN / 'build_attack_diagnostic_v1.py'
assert sha(writer) == '05d9cd0e7155acb5001446950fd259af178c3ea0845160ebcf7899e7ef69ae10'
assert sha(SOURCE) == '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
dependencies = [SOURCE, writer, Path(__file__), OWN / 'dispatch_attack_diagnostic_v1.py', OWN / 'dispatch_light.py',
                OWN / 'arm_model.py', OWN / 'prepare_attack_diagnostic_v1.py', OWN / 'apply_attack_review_fixes_v1.py',
                OWN / 'ATTACK_DIAGNOSTIC_V1_DERIVATION.json', OWN / 'ATTACK_DIAGNOSTIC_V1_REVIEW_FIXES.json',
                REPO / 'art/tools/gear_kit.py', REPO / 'art/lord/varangian_base/arm_reset_r26/guard.py',
                REPO / 'art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py',
                REPO / 'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json',
                REPO / 'art/lord/varangian_base/skirt_restore_r29/model_signature.py',
                OWN.parent / 'mapping_review/capture_native_provenance.py',
                OWN.parent / 'mapping_review/contact_witness_geometry.py',
                WORK / 'inventory/INVENTORY.json', WORK / 'calm_walk/native_probe_v2/BASELINE.json',
                Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),
                OWN.parent / 'mapping_review/build_overhead_v8.py', OWN.parent / 'mapping_review/OVERHEAD_V8_FREEZE.json']
geometry_path = WORK / 'existing_actions/current_geometry_v1/RESULT.json'
geometry = load(geometry_path)
assert sha(geometry['surfaces_npz']) == geometry['surfaces_sha256']
dependencies.extend([geometry_path, Path(geometry['surfaces_npz'])])
actions = {}
for action in ('sweep', 'right_diagonal'):
    directory = WORK / ('existing_actions/reachable_' + action + ('_grip_v1' if action == 'sweep' else '_grip_v2'))
    plan_path = directory / 'PLAN.json'
    slide_path = directory / 'AXIAL_SLIDE_CONTRACT.json'
    rigid_path = directory / 'ACTUAL_RIGID_SURFACES.json'
    plan, slide, rigid = load(plan_path), load(slide_path), load(rigid_path)
    count = 177 if action == 'sweep' else 181
    assert plan['sample_count'] == len(plan['rows']) == rigid['samples'] == count
    assert not rigid['bad'] and slide['plan_sha256'] == rigid['plan_sha256'] == sha(plan_path)
    assert plan['source_body_unchanged'] and plan['native_bounds_unchanged'] and plan['entry_terminal_controls_exact']
    assert max(row['native_grasp_position_mm'] for row in plan['rows']) < .02
    assert max(row['native_grasp_axis_deg'] for row in plan['rows']) < .02
    metadata_path = WORK / ('existing_actions/samples_v2/' + action + '.json')
    metadata = load(metadata_path)
    assert sha(metadata['source']) == metadata['sha256'] and sha(metadata['samples_file']) == metadata['samples_sha256']
    dependencies.extend([plan_path, slide_path, rigid_path, metadata_path, Path(metadata['source']), Path(metadata['samples_file'])])
    actions[action] = dict(sample_count=count, native_range=[240, 240 + count - 1], fps=60,
                           source_original_action=next(obj['action'] for obj in metadata['animated_objects'] if obj['name'] == 'Shared_Humanoid_CC0_Rig'),
                           original_source=metadata['source'], original_source_sha256=metadata['sha256'],
                           plan_path=str(plan_path), plan_sha256=sha(plan_path), slide_sha256=sha(slide_path), rigid_sha256=sha(rigid_path))
for path in (writer, OWN / 'dispatch_attack_diagnostic_v1.py'):
    ast.parse(path.read_text())
freeze = OWN / 'ATTACK_DIAGNOSTIC_V1_FREEZE.json'
assert not freeze.exists()
result = dict(schema=1, status='FROZEN reviewed unlaunched native diagnostics; root resource grant still required',
              actions=actions, sha256={str(path): sha(path) for path in dependencies},
              source_sha256=sha(SOURCE), diagnostic_preview_only=True, production_accepted=False,
              attachment_scope='Exact triangle tuples already present between explicit source Scale/ProximalShoulderUnderlay and torso/cushion/collar at untouched sourceframe240. Novel tuples, other body or weapon/nonpalm contacts, guide4e-6 and all model/human/grasp gates still hard-refuse.',
              independent_review='Read-only child review confirmed timing/slot/retiming/signature/holds and exact tuple-scope corrections; native behavior not yet tested.',
              launch_contract='Only explicit root serial grant,6GiB sustained15s startup/live2GiB reserve,2threads/BelowNormal/hidden/600s owned-child bound with finally cleanup.',
              limits='No native run, new actor, saved/contact/pixel/cloth/author acceptance, game timing, sprites/export/install. All source files remain unchanged.')
freeze.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
print(json.dumps(dict(freeze=str(freeze), freeze_sha256=sha(freeze), dependencies=len(result['sha256']),
                      actions=actions, launched=False), indent=2), flush=True)

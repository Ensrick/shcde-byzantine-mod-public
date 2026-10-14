"""Freeze the actual saved greeting actor and a fresh quiet cloth case; no Blender."""
import argparse
import json
from pathlib import Path
import re

from case_common import (c, OWN, WORK, NATIVE, MODEL_SOURCE_SHA, PARENT,
                         PARENT_BINDING_SHA, PARENT_FREEZE, PARENT_FREEZE_SHA)

ACTOR_SCHEMA = 'lord_r41_greeting_actor/1'
ACTOR_STATUS = 'COMPLETE_CURRENT_GREETING_CAPELESS_SAVED; CLOTH_MEDIA_AUTHOR_PENDING'
ARM_RIG = 'Lord_R26_Original_Quaternius_Arm_Rig'
PRESERVATION = ('original_meshes_uv_weights', 'original_materials', 'original_action_data',
                'rig_rest_constraints_bindings', 'original_fists',
                'neutral_wrists_and_native_limits', 'approved_paired_carry_endpoints')


def validate_actor_receipt(receipt, receipt_path):
    """Bind the saved-motion receipt without treating its status as art approval."""
    c.require(receipt.get('schema') == ACTOR_SCHEMA, 'Exact saved greeting receipt schema required')
    c.require(receipt.get('status') == ACTOR_STATUS, 'Actual greeting saved-motion receipt incomplete')
    action = receipt['action']
    c.validate_manifest(action)
    c.require(action['action_id'] == 'greeting_r41' and action['loop'] is False,
              'Exact greeting one-shot manifest required')
    source, candidate, clock = receipt['source'], receipt['candidate'], receipt['clock']
    c.require(source['sha256'] == MODEL_SOURCE_SHA and c.sha(source['path']) == MODEL_SOURCE_SHA,
              'Greeting must preserve the exact dd831 capeless model')
    c.require(candidate['sha256'] == action['actor_sha256']
              and candidate['sha256'] != MODEL_SOURCE_SHA
              and Path(candidate['path']).resolve() == Path(action['actor_scene']).resolve()
              and c.sha(candidate['path']) == candidate['sha256'], 'Actual saved greeting candidate differs')
    c.require(clock == dict(frame_start=action['frame_start'], frame_end=action['frame_end'],
                            fps=60, fps_base=1.0), 'Greeting receipt and manifest clock differ')
    active = receipt['active_actions']
    c.require(isinstance(active, dict) and len(active) == 4 and c.RIG in active and ARM_RIG in active,
              'Exact active-action inventory for all four original rigs required')
    for name, assignment in active.items():
        c.require(isinstance(name, str) and bool(name), 'Invalid original rig identity')
        c.require(assignment is None or (set(assignment) == {'name', 'slot'}
                  and isinstance(assignment['name'], str) and bool(assignment['name'])
                  and (assignment['slot'] is None or (isinstance(assignment['slot'], str) and bool(assignment['slot'])))),
                  'Exact native action name/slot required:' + name)
    c.require(active[c.RIG] is not None and active[c.RIG]['name'] == 'Lord_R41_Greeting_Body'
              and active[ARM_RIG] is not None and active[ARM_RIG]['name'] == 'Lord_R41_Greeting_Arms',
              'Exact new greeting body/arm actions required')
    c.require(all(isinstance(active[name]['slot'], str) and active[name]['slot'] for name in (c.RIG, ARM_RIG)),
              'Explicit new greeting body/arm action slots required')
    preserved = receipt['preservation']
    c.require(set(preserved) == set(PRESERVATION) and all(preserved[key] is True for key in PRESERVATION),
              'Original model/material/action/fist/wrist/limit/paired-endpoint preservation incomplete')
    checks = receipt['checks']
    c.require(type(checks['actual_keyed_half_samples']) is int and checks['actual_keyed_half_samples'] == 565
              and checks['range'] == [0, 282] and checks['step'] == .5
              and checks['range'] == [action['frame_start'], action['frame_end']]
              and checks['saved_reopen'] is True, 'Complete actual565 saved keyed-half checks required')
    for key in ('source_fidelity_failures', 'dense_temporal_failures', 'keyed_temporal_failures', 'critical_violations'):
        c.require(type(checks[key]) is int and checks[key] == 0, 'Unresolved greeting source/temporal/contact quality failures:' + key)
    authorities = receipt['authorities']
    c.require(isinstance(authorities, dict) and bool(authorities), 'Required actual greeting authority inventory missing')
    actual = {Path(path).resolve(): digest for path, digest in authorities.items()}
    root = Path(receipt_path).resolve().parent
    c.require(root.is_relative_to(WORK.resolve()) and root != WORK.resolve(), 'Greeting receipt outside actual owned actor work')
    named = ('geometry/CAPTURE.json', 'ORIGINAL_STATIC_SIGNATURE.json', 'KEYED_STATIC_SIGNATURE.json',
             'CURRENT_SOURCE_PROOF.json', 'PAIRED_ENDPOINT_PROOF.json', 'SAVED_READBACK.json',
             'source_provenance/SOURCE_PROVENANCE.json', 'source_provenance/SOURCE_PROVENANCE.npz')
    for relative in (*named, *(f'critical_checks/phase_{phase:03}.json' for phase in range(565))):
        c.require((root / relative).resolve() in actual, 'Required greeting saved proof omitted:' + relative)
    native_freeze = receipt['native_freeze']
    freeze_path = Path(native_freeze['path']).resolve()
    c.require(freeze_path.is_relative_to(WORK.resolve()) and freeze_path.name == 'FREEZE.json'
              and actual.get(freeze_path) == native_freeze['sha256'], 'Actual saved-actor writer freeze authority missing')
    capture = c.read(root / 'geometry/CAPTURE.json')
    for key in ('files', 'critical_files'):
        c.require(isinstance(capture[key], dict) and bool(capture[key]), 'Actual saved greeting capture inventory empty:' + key)
        for basename, record in capture[key].items():
            c.require(Path(basename).name == basename and basename not in ('.', '..'), 'Invalid captured proof basename')
            c.require(actual.get((root / 'geometry' / basename).resolve()) == record['sha256'],
                      'Captured saved geometry/critical witness absent from actual authority set:' + basename)
    c.verify_files(authorities)
    return action


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--actor-receipt', type=Path, required=True)
    parser.add_argument('--actor-receipt-sha256', required=True)
    parser.add_argument('--case-name', default='cloth_r1')
    args = parser.parse_args()
    c.require(re.fullmatch('[a-z][a-z0-9_]{0,47}', args.case_name), 'Invalid owned cloth case name')
    c.require(not (OWN / 'ACTOR_BINDING.json').exists() and not (OWN / 'ACTOR.json').exists(),
              'Preserve existing source binding; create a separately versioned adapter')
    c.require(c.sha(args.actor_receipt) == args.actor_receipt_sha256, 'Greeting actor receipt drift')
    receipt = c.read(args.actor_receipt)
    action = validate_actor_receipt(receipt, args.actor_receipt)
    c.require(c.sha(PARENT / 'ACTOR_BINDING.json') == PARENT_BINDING_SHA
              and c.sha(PARENT_FREEZE) == PARENT_FREEZE_SHA, 'Original inspection lineage drift')
    appearance = c.read(PARENT / 'ACTOR_BINDING.json')
    c.require(appearance['actor_sha256'] == MODEL_SOURCE_SHA, 'Wrong preserved appearance source')
    c.verify_files(appearance['authorities'])
    c.require(c.read(PARENT_FREEZE)['profile'] == c.profile_for('quiet_standing'),
              'Greeting must preserve the complete .012-bend inspection quiet profile')
    with c.np.load(c.INPUT, allow_pickle=False) as pattern:
        c.validate_pattern(pattern)
    case = WORK / args.case_name
    c.require(not case.exists(), 'Preserve existing case/output evidence')
    native = NATIVE / action['action_id']
    c.require(not native.exists(), 'Preserve existing native greeting output')
    authorities = dict(appearance['authorities'])
    authorities.update(receipt['authorities'])
    authorities.update({str(PARENT / 'ACTOR_BINDING.json'): PARENT_BINDING_SHA,
                        str(PARENT_FREEZE): PARENT_FREEZE_SHA,
                        str(Path(receipt['source']['path']).resolve()): MODEL_SOURCE_SHA,
                        str(args.actor_receipt.resolve()): args.actor_receipt_sha256,
                        str(Path(action['actor_scene']).resolve()): action['actor_sha256']})
    c.verify_files(authorities)
    binding = dict(schema='lord_r41_greeting_cloth_binding/1',
        model_source=receipt['source']['path'], model_source_sha256=MODEL_SOURCE_SHA,
        actor=action['actor_scene'], actor_sha256=action['actor_sha256'],
        actor_receipt=str(args.actor_receipt.resolve()), actor_receipt_sha256=args.actor_receipt_sha256,
        active_actions=receipt['active_actions'], clock=receipt['clock'], authorities=authorities,
        authority_scope='Exact new saved greeting actor/clock and original appearance lineage; body quality and author approval are not inferred. Fresh cloth only.')
    c.write(OWN / 'ACTOR_BINDING.json', binding)
    manifest = OWN / 'ACTOR.json'
    c.write(manifest, action)
    deps, colliders = c.dependencies()
    case.mkdir(parents=True, exist_ok=False)
    freeze = dict(schema=1, action=action, profile=c.profile_for('quiet_standing'),
        cloth_profile='quiet_standing', native_floor=None, terminal_settle_frames=0,
        approved_cape=str(c.APPROVED), approved_cape_sha256=c.APPROVED_SHA,
        pattern=str(c.INPUT), pattern_sha256=c.INPUT_SHA,
        dependencies=deps, colliders=colliders, warmup=120, cycles=4,
        case=str(case), native_out=str(native), manifest_path=str(manifest.resolve()),
        manifest_sha256=c.sha(manifest), status='FROZEN; greeting imports/entry/native solve/saved contacts/pixels/author unrun')
    c.validate_freeze(freeze)
    c.write(case / 'FREEZE.json', freeze)
    duration = action['frame_end'] - action['frame_start']
    print(json.dumps(dict(freeze=str(case / 'FREEZE.json'), freeze_sha256=c.sha(case / 'FREEZE.json'),
        planned_native_samples=len(c.make_clock(action)), selected_native_samples=[120, 120 + duration],
        saved_integer_phases=duration + 1, saved_integer_half_replay_samples=2 * duration + 1,
        native_out=freeze['native_out'], native_launches=0), indent=2))


if __name__ == '__main__':
    main()

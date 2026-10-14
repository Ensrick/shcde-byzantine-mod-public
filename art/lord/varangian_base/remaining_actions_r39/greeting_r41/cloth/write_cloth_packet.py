"""Collect a final R41 cloth packet from completed actual receipts, without Blender.

This post-processing tool is outside the seven frozen native adapters. It writes
one fresh packet only after the existing completion contracts pass again.
"""
import argparse
import datetime
import json
from pathlib import Path
import sys
import time

ADAPTER = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/remaining_actions_r39/greeting_r41/cloth')
sys.path.insert(0, str(ADAPTER))
from case_common import c, OWN, WORK, PARENT
from prepare_case import validate_actor_receipt
import completed_output


def reference(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': c.sha(path)}


def process_receipt(path, stage, freeze_path):
    record = c.read(path)
    c.require(record['stage'] == stage and record['status'] == 'COMPLETED'
              and record['exit_code'] == record['caller_exit_code'] == 0
              and record['native_launches'] == 1 and record['source_writes'] == 0,
              'Actual complete native/caller process result required:' + stage)
    c.require(not any(key in record for key in ('termination', 'monitor_failure', 'exception_cleanup_owned_child_stopped')),
              'Stopped/refused process cannot certify a final packet:' + stage)
    c.require(record['minimum_available_ram_gib_observed'] >= 2 and record['memory_samples'] > 0
              and record['priority_readback'] == 'BelowNormal', 'Incomplete actual process resource observations:' + stage)
    c.require(record['freeze_sha256'] == c.sha(freeze_path), 'Actual process launch freeze drift:' + stage)
    if stage in ('prepare', 'solve'):
        c.require(record['source_hash_unchanged'] is True and record['freeze_snapshot_unchanged'] is True,
                  'Actual process source/freeze closure incomplete:' + stage)
    else:
        c.require(record['input_authority_revalidated'] is True and record['freeze_snapshot_unchanged'] is True,
                  'Actual saved observer input/freeze closure incomplete')
    c.verify_files(record['dispatcher_sources_sha256'])
    return record


def collect(case, audit, actor_path):
    started = time.monotonic()
    case, audit, actor_path = case.resolve(), audit.resolve(), actor_path.resolve()
    c.require(case.is_relative_to(WORK.resolve()) and case != WORK.resolve()
              and audit.is_relative_to(case), 'Packet must describe this owned actual greeting cloth case')
    actor = c.read(actor_path)
    action = validate_actor_receipt(actor, actor_path)
    parent_path = case / 'FREEZE.json'
    parent = c.read(parent_path)
    c.validate_freeze(parent)
    c.require(parent['action'] == action, 'Actual actor receipt and cloth case differ')
    binding_path = OWN / 'ACTOR_BINDING.json'
    binding = c.read(binding_path)
    c.require(Path(binding['actor_receipt']).resolve() == actor_path
              and binding['actor_receipt_sha256'] == c.sha(actor_path), 'Actual cloth actor binding drift')
    prepare_process = process_receipt(case / 'dispatch_prepare/COMPLETED.json', 'prepare', parent_path)
    prepare_gate = completed_output.prepare(parent, parent_path, prepare_process['freeze_sha256'])
    solve_path = case / 'dispatch_solve/SOLVE_FREEZE.json'
    solve = c.read(solve_path)
    c.validate_freeze(solve)
    c.validate_prepared(solve)
    c.require(solve['action'] == action, 'Actual solve and actor receipt differ')
    solve_process = process_receipt(case / 'dispatch_solve/COMPLETED.json', 'solve', solve_path)
    solve_gate = completed_output.solve(solve, solve_path, solve_process['freeze_sha256'])
    audit_job = audit.parent / (audit.name + '_dispatch')
    audit_freeze_path = audit_job / 'FREEZE.json'
    audit_freeze = c.read(audit_freeze_path)
    c.require(Path(audit_freeze['solve_freeze']).resolve() == solve_path
              and Path(audit_freeze['out']).resolve() == audit, 'Actual saved audit describes a different solve/case')
    c.verify_files(audit_freeze['files_sha256'])
    c.verify_files(audit_freeze['orchestration_sha256'])
    audit_process = process_receipt(audit_job / 'COMPLETED.json', 'saved_audit', audit_freeze_path)
    audit_gate = completed_output.saved_audit(audit_freeze, audit_process['freeze_sha256'])
    native = Path(solve['native_out'])
    build_path = native / 'RESULTS.json'
    build, observed = c.read(build_path), c.read(audit / 'RESULTS.json')
    setup, physics = c.read(native / 'SETUP.json'), c.read(native / 'PHYSICS_READBACK.json')
    c.require(setup['profile'] == solve['profile'] == c.profile_for('quiet_standing')
              and setup['cloth_profile'] == 'quiet_standing' and setup['native_floor'] is None
              and setup['actual_wind_strength'] == 0 and setup['bindings'] == c.PINS
              and setup['colliders'] == solve['colliders'], 'Actual setup/quiet profile/pins/colliders drift')
    c.require(abs(physics['actual_bending_stiffness'] - .012) < 1e-8
              and abs(physics['actual_self_distance_min'] - .002) < 1e-8,
              'Actual bending/self-distance readback differs')
    c.require(action['frame_start'] == 0 and action['frame_end'] == 282 and action['fps'] == 60
              and build['native_samples'] == 403 and build['selected'] == [120, 402]
              and observed['actual_saved_integer_contact_frames'] == observed['actual_self_frames'] == 283
              and observed['raw_replay_half_and_integer_samples'] == 565,
              'Actual greeting clock/sample coverage differs from the agreed complete case')
    static = c.read(audit / 'CAPTURED_STATIC.json')
    required = {
        'actor_receipt': actor_path, 'actor_binding': binding_path,
        'source': action['actor_scene'], 'candidate': build['candidate'],
        'raw': native / 'native_samples.npz', 'build': build_path,
        'setup': native / 'SETUP.json', 'physics_readback': native / 'PHYSICS_READBACK.json',
        'parent_freeze': parent_path, 'solve_freeze': solve_path,
        'prepare_completed': case / 'dispatch_prepare/COMPLETED.json',
        'solve_completed': case / 'dispatch_solve/COMPLETED.json',
        'audit': audit / 'RESULTS.json', 'audit_freeze': audit_freeze_path,
        'audit_completed': audit_job / 'COMPLETED.json',
        'captured_static': audit / 'CAPTURED_STATIC.json', 'raw_replay': audit / 'ACTUAL_HALF_REPLAY.json',
        'prepared_actor_phases': case / 'prepared/ACTOR_PHASES.json',
        'simulated_actor_phases': native / 'SIMULATED_ACTOR_PHASES.json',
        'prepared_entry_gate': case / 'prepared/ENTRY_GATE.json',
        'material_appearance_lineage': c.read(PARENT / 'ACTOR_BINDING.json')['material_proof'],
        'model_appearance_source': binding['model_source'],
        'prepare_started': case / 'dispatch_prepare/STARTED.json',
        'solve_started': case / 'dispatch_solve/STARTED.json', 'audit_started': audit_job / 'STARTED.json',
        'prepare_native_entry': case / 'prepared/NATIVE_ENTRY.json',
        'solve_native_entry': native / 'NATIVE_ENTRY.json', 'audit_native_entry': audit / 'NATIVE_ENTRY.json',
    }
    packet = dict(schema='lord_r41_greeting_cloth_packet/1',
        status='SCOPED_SAVED_GEOMETRY_PASS_MEDIA_AUTHOR_PENDING',
        collected_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        artifacts={name: reference(path) for name, path in required.items()},
        process_exit_codes={stage: {'native': record['exit_code'], 'caller': record['caller_exit_code']}
            for stage, record in (('prepare', prepare_process), ('solve', solve_process), ('saved_audit', audit_process))},
        revalidated_output_contracts={'prepare': prepare_gate, 'solve': solve_gate, 'saved_audit': audit_gate},
        coverage=dict(native_samples=build['native_samples'], raw_review_range=build['selected'],
            body_frame_range=[action['frame_start'], action['frame_end']], fps=action['fps'],
            review_duration_seconds=(action['frame_end'] - action['frame_start']) / action['fps'],
            raw_half_integer_replay_samples=observed['raw_replay_half_and_integer_samples'],
            actual_body_frames=observed['actual_saved_integer_contact_frames'], actual_self_frames=observed['actual_self_frames'],
            physical_surface_phase_observations=observed['physical_surface_phase_observations'],
            total_body_crossings=observed['total_body_crossings'], total_nonadjacent_self_crossings=observed['total_nonadjacent_self_crossings'],
            max_raw_replay_error_m=observed['maximum_raw_replay_error_m'], max_pin_error_m=observed['maximum_pin_error_m'],
            captured_static_categories=static['captured_categories'], rehashed_phase_receipts=len(observed['phase_receipts_sha256'])),
        declared_profile=solve['profile'], actual_cloth_settings=setup['actual_settings'],
        actual_bend_self_readback=physics, body_receipt_checks=actor['checks'], body_receipt_preservation=actor['preservation'],
        source_code_directory=str(OWN), packet_writer=reference(__file__),
        source_authorities_revalidated=True, author_approved=False, export_ready=False,
        pending=['Complete actual multiview pixels and artistic review', 'Author acceptance',
                 'Continuous and half-frame body/self contact coverage, coplanar and containment cases',
                 'All writable Blender controls/RNA beyond the five captured schemas', 'Sprite export and game acceptance'])
    c.verify_files(parent['dependencies'])
    c.verify_files(solve['prepared_sha256'])
    c.verify_files(observed['phase_receipts_sha256'])
    c.require(time.monotonic() - started < 180, 'Packet revalidation exceeded its180s work bound')
    packet['elapsed_collection_seconds'] = time.monotonic() - started
    return packet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', type=Path, required=True)
    parser.add_argument('--audit', type=Path)
    parser.add_argument('--actor-receipt', type=Path, default=WORK / 'actor_r1/ACTOR.json')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    case = args.case.resolve()
    audit = args.audit or case / 'saved_audit_v1'
    out = (args.out or case / 'FINAL_PHYSICS_PACKET.json').resolve()
    c.require(out.is_relative_to(case) and not out.exists(), 'Fresh actual packet destination inside this case required')
    packet = collect(case, audit, args.actor_receipt)
    with out.open('x', encoding='utf-8') as stream:
        json.dump(packet, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps({'status': packet['status'], 'packet': reference(out), 'coverage': packet['coverage'],
                      'native_launches': 0, 'native_saves': 0}, indent=2))


if __name__ == '__main__':
    main()

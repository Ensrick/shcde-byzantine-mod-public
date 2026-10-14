"""Bounded offline entry-contract checks. No Blender, scene save or output writes."""
import ast
import copy
import json
from unittest.mock import patch

from case_common import c, OWN, PIPE, WORK, MODEL_SOURCE_SHA, PARENT, PARENT_BINDING_SHA, PARENT_FREEZE, PARENT_FREEZE_SHA
from prepare_case import validate_actor_receipt, ACTOR_SCHEMA, ACTOR_STATUS, ARM_RIG, PRESERVATION
from native_bootstrap import stage_recipe


def main():
    c.require(c.sha(PARENT / 'ACTOR_BINDING.json') == PARENT_BINDING_SHA, 'Appearance lineage changed')
    c.require(c.sha(PARENT_FREEZE) == PARENT_FREEZE_SHA, 'Inspection .012 profile authority changed')
    parent = c.read(PARENT_FREEZE)
    c.require(c.profile_for('quiet_standing') == parent['profile'], 'Complete quiet profile changed')
    c.require(c.PROFILE['bending_stiffness'] == .012, 'Actual adapted contract bend differs')
    with c.np.load(c.INPUT, allow_pickle=False) as pattern:
        c.validate_pattern(pattern)
    for script in OWN.glob('*.py'):
        ast.parse(script.read_text(), filename=str(script))
    stages = {}
    for stage in ('prepare', 'solve', 'saved_audit'):
        recipe, text = stage_recipe(stage)
        ast.parse(text, filename=str(recipe))
        stages[stage] = {'original_path': str(recipe), 'adapted_source_compiles': True}
    action = dict(action_id='greeting_r41', actor_scene='D:/fixture_greeting.blend', actor_sha256='1' * 64,
        frame_start=0, frame_end=282, fps=60, loop=False, source_motion_provenance='Synthetic receipt guard fixture only')
    fixture = dict(schema=ACTOR_SCHEMA, status=ACTOR_STATUS, action=action,
        source={'path': 'D:/fixture_source.blend', 'sha256': MODEL_SOURCE_SHA},
        candidate={'path': action['actor_scene'], 'sha256': action['actor_sha256']},
        clock=dict(frame_start=0, frame_end=282, fps=60, fps_base=1.0),
        active_actions={c.RIG: {'name': 'Lord_R41_Greeting_Body', 'slot': 'OBbody'},
            ARM_RIG: {'name': 'Lord_R41_Greeting_Arms', 'slot': 'OBarms'},
            'hidden_reference1': {'name': 'Unchanged legacy reference', 'slot': None}, 'hidden_reference2': None},
        preservation={key: True for key in PRESERVATION},
        checks=dict(actual_keyed_half_samples=565, range=[0, 282], step=.5, saved_reopen=True,
            source_fidelity_failures=0, dense_temporal_failures=0, keyed_temporal_failures=0, critical_violations=0),
        authorities={})
    fixture_root = WORK / 'fixture_actor'
    fixture_receipt = fixture_root / 'ACTOR.json'
    names = ['geometry/CAPTURE.json', 'ORIGINAL_STATIC_SIGNATURE.json', 'KEYED_STATIC_SIGNATURE.json',
             'CURRENT_SOURCE_PROOF.json', 'PAIRED_ENDPOINT_PROOF.json', 'SAVED_READBACK.json',
             'source_provenance/SOURCE_PROVENANCE.json', 'source_provenance/SOURCE_PROVENANCE.npz']
    names += [f'critical_checks/phase_{phase:03}.json' for phase in range(565)]
    fixture['authorities'] = {str(fixture_root / name): '2' * 64 for name in names}
    fixture['native_freeze'] = {'path': str(fixture_root / 'writer/FREEZE.json'), 'sha256': '5' * 64}
    fixture['authorities'][fixture['native_freeze']['path']] = '5' * 64
    capture = {'files': {'actor.npz': {'sha256': '3' * 64}}, 'critical_files': {'critical.npz': {'sha256': '4' * 64}}}
    fixture['authorities'][str(fixture_root / 'geometry/actor.npz')] = '3' * 64
    fixture['authorities'][str(fixture_root / 'geometry/critical.npz')] = '4' * 64
    def fixture_sha(path):
        return MODEL_SOURCE_SHA if str(path).endswith('fixture_source.blend') else '1' * 64
    negatives = []
    probes = [
        ('wrong_greeting_schema', lambda value: value.update(schema='diagnostic/1')),
        ('incomplete_diagnostic_status', lambda value: value.update(status='PROPOSED: numerical diagnostic')),
        ('wrong_model_source', lambda value: value['source'].update(sha256='0' * 64)),
        ('wrong_candidate_identity', lambda value: value['candidate'].update(sha256='0' * 64)),
        ('wrong_saved_clock', lambda value: value['clock'].update(frame_end=283)),
        ('greeting_marked_loop', lambda value: value['action'].update(loop=True)),
        ('missing_main_action_slot', lambda value: value['active_actions'][c.RIG].update(slot='')),
        ('null_new_arm_action_slot', lambda value: value['active_actions'][ARM_RIG].update(slot=None)),
        ('incomplete_rig_inventory', lambda value: value['active_actions'].pop('hidden_reference2')),
        ('old_inspection_action', lambda value: value['active_actions'][c.RIG].update(name='Lord_R39_Inspection_Slow_Scan_R1')),
        ('unverified_original_materials', lambda value: value['preservation'].update(original_materials=False)),
        ('incomplete_keyed_half_checks', lambda value: value['checks'].update(actual_keyed_half_samples=283)),
        ('source_fidelity_failure', lambda value: value['checks'].update(source_fidelity_failures=1)),
        ('dense_temporal_failure', lambda value: value['checks'].update(dense_temporal_failures=1)),
        ('keyed_temporal_failure', lambda value: value['checks'].update(keyed_temporal_failures=1)),
        ('critical_contact_failure', lambda value: value['checks'].update(critical_violations=1)),
        ('saved_reopen_missing', lambda value: value['checks'].update(saved_reopen=False)),
        ('critical_phase_witness_omitted', lambda value: value['authorities'].pop(str(fixture_root / 'critical_checks/phase_564.json'))),
        ('writer_freeze_omitted', lambda value: value['authorities'].pop(value['native_freeze']['path'])),
        ('capture_file_omitted', lambda value: value['authorities'].pop(str(fixture_root / 'geometry/actor.npz'))),
    ]
    with patch.object(c, 'sha', side_effect=fixture_sha), patch.object(c, 'verify_files'), patch.object(c, 'read', return_value=capture):
        validate_actor_receipt(fixture, fixture_receipt)
        for name, mutate in probes:
            value = copy.deepcopy(fixture)
            mutate(value)
            try:
                validate_actor_receipt(value, fixture_receipt)
            except ValueError:
                negatives.append(name)
            else:
                raise AssertionError('Accepted incompatible receipt:' + name)
    clock = c.make_clock(action)
    c.require(len(clock) == 403 and c.np.array_equal(clock[120:], c.np.arange(283)), 'One-shot native clock changed')
    print(json.dumps(dict(status='PASS: offline adapter/profile/clock and strict greeting receipt refusals only',
        stages=stages, receipt_refusals=negatives, planned_native_samples=len(clock),
        pattern_vertices=1413, pattern_triangles=2629, pins=c.PINS,
        profile_exact_to_approved_inspection=True,
        core_contract_sha256=c.sha(PIPE / 'contract.py'),
        original_owned_monitor_copy_exact=c.sha(OWN / 'owned_process.py') == c.sha(PARENT / 'owned_process.py'),
        native_launches=0, native_solves=0, native_saves=0,
        limits='Fixture receipt checks are narrow guard tests. No greeting actor yet: native imports, actual saved actions/slots/clock, placement, entry/full-motion contacts, body/static preservation and drape remain unrun.'), indent=2))


if __name__ == '__main__':
    main()

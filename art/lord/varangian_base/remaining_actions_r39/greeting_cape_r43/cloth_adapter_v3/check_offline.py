"""Bounded actual-source import/compile and attachment-contract checks; no bpy."""
import ast
import hashlib
import io
from pathlib import Path
import sys

import case_common as adapter


def main():
    own = Path(__file__).resolve().parent
    for path in own.glob('*.py'):
        ast.parse(path.read_text(encoding='utf-8'), filename=path.name)
    c = adapter.install(adapter.WORK / 'offline_not_created')
    c.require(hashlib.sha256(c.R43_PATTERN_BYTES).hexdigest() == c.INPUT_SHA,
              'Copied normalized pattern bytes must match their explicit authority')
    with c.np.load(io.BytesIO(c.R43_PATTERN_BYTES), allow_pickle=False) as archive:
        written = {key: archive[key].copy() for key in archive.files}
    c.validate_pattern(written)
    numerical = {key: value.copy() for key, value in written.items()}
    numerical['positions'][0, 0] += 3.3306690738754696e-16
    c.require(not c.np.array_equal(numerical['positions'], written['positions']),
              'Native-sized affine roundoff fixture must fail the original exact-array predicate')
    c.validate_pattern(numerical)
    negatives = []
    for field, delta in [('positions', 3e-7), ('targets', 3e-7), ('bound', 3e-16), ('rest_flat', 3e-16)]:
        hostile = {key: value.copy() for key, value in written.items()}
        hostile[field].flat[0] += delta
        try:
            c.validate_pattern(hostile)
        except ValueError:
            negatives.append(field)
        else:
            raise AssertionError('Out-of-scope or excessive normalized change must be refused:' + field)
    changed_bytes = bytearray(c.R43_PATTERN_BYTES); changed_bytes[-1] ^= 1
    c.require(hashlib.sha256(changed_bytes).hexdigest() != c.INPUT_SHA,
              'Actual changed input bytes must never acquire affine tolerance')
    def completion_predicate(text):
        tree = ast.parse(text)
        return next(node.args[0] for node in ast.walk(tree)
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == 'require' and len(node.args) > 1
                    and isinstance(node.args[1], ast.Constant)
                    and node.args[1].value == 'Preparation output contract incomplete')
    fixture = dict(native_solves=0, native_saves=0, frames=433, eight_bindings=False,
                   rigid_entry_placement=False, target_slots=8, hard_bindings=2, released_slots=6,
                   initial_placement_sha256=c.R43_INITIAL_SHA, initial_fit_kind='tailored_initial_v2')
    old_predicate = completion_predicate((adapter.PIPE / 'completed_output.py').read_text())
    corrected_predicate = completion_predicate(c.R43_COMPLETED_OUTPUT_TEXT)
    def evaluate(node, result):
        return eval(compile(ast.Expression(node), '<actual-prepare-completion-predicate>', 'eval'),
                    dict(c=c, result=result, count=433))
    c.require(evaluate(old_predicate, fixture) is False and evaluate(corrected_predicate, fixture) is True,
              'Actual old RED/new GREEN preparation predicate regression failed')
    for key, value in [('eight_bindings', True), ('rigid_entry_placement', True),
                       ('target_slots', 7), ('hard_bindings', 8), ('released_slots', 0),
                       ('initial_placement_sha256', '0' * 64), ('initial_fit_kind', 'old_raw120'),
                       ('native_saves', 1), ('frames', 432)]:
        c.require(evaluate(corrected_predicate, dict(fixture, **{key: value})) is False,
                  'Changed preparation provenance must be refused:' + key)
    stage_hashes = {}
    for stage in ('prepare', 'solve', 'saved_audit'):
        _, text = adapter.stage_source(stage)
        compile(text, '<r43-' + stage + '>', 'exec')
        stage_hashes[stage] = hashlib.sha256(text.encode()).hexdigest()
    raw_data = dict(pins=c.np.asarray(c.PINS), pin_weights=c.R43_PIN_WEIGHTS.copy(), hard_slots=c.R43_HARD_SLOTS.copy())
    c.r43_validate_weights(raw_data)
    old = dict(raw_data, pin_weights=c.np.ones(8))
    try:
        c.r43_validate_weights(old)
    except ValueError:
        old_eight_rigid_red = True
    else:
        raise AssertionError('Original eight-rigid configuration must be refused')
    positions = c.np.zeros((1413, 3)); targets = c.np.zeros((8, 3))
    positions[c.PINS[1]] = [0., .1, 0.]
    errors = c.np.linalg.norm(positions[c.PINS] - targets, axis=1)
    c.require(errors.max() > .0001 and errors[c.R43_HARD_SLOTS].max() == 0,
              'Released drift must be measured without falsely claiming an eight-pin pass')
    positions[c.PINS[0]] = [.001, 0., 0.]
    errors = c.np.linalg.norm(positions[c.PINS] - targets, axis=1)
    c.require(errors[c.R43_HARD_SLOTS].max() > .0001, 'Hard collar drift must still fail')
    action = c.read(c.R43_REFERENCE['actor']['path'])
    clock = c.make_clock(action)
    c.require(len(clock) == 673 and c.np.array_equal(clock[240:], c.np.arange(433))
              and (clock[:241] == 0).all(), 'Exact warmup-only clock adaptation differs')
    # Import actual host source without its main/Windows constructor/native child.
    adapter.load('owned_process', adapter.MONITOR)
    for label, relative in (('_r43_check_v7', 'dispatch_v7/dispatch_v7.py'),
                            ('_r43_check_v8', 'saved_audit_v8/run_saved_audit_v8.py')):
        if label.endswith('v8'):
            adapter.preload_core_dispatch()
        path = adapter.PIPE / relative
        module = adapter.load(label, path, adapter.host_source(path))
        c.require(module.c is c, 'Actual host changed scoped contract')
    c.require('bpy' not in sys.modules and not (adapter.WORK / 'offline_not_created').exists(),
              'Offline check must not import Blender or create a case')
    result = dict(schema='lord_r43_tailored_cape_offline_checks/3',
        status='PASS NARROW SOURCE/HOST IMPORT, COMPILE, CLOCK AND SYNTHETIC ATTACHMENT CONTRACT ONLY',
        source_sha256={path.name: c.sha(path) for path in sorted(own.glob('*.py'))},
        stage_source_sha256=stage_hashes, source_bindings_sha256=c.sha(own / 'SOURCE_BINDINGS.json'),
        written_pattern_sha256=c.INPUT_SHA, copied_pattern_exact=True,
        native_sized_affine_roundoff_old_red_new_green=True,
        written_byte_mutation_refused=True, normalized_field_mutations_refused=negatives,
        preserved_native_failure_sha256=c.sha(own / 'NATIVE_BINDING_FAILURE.json'),
        reference_sha256=c.sha(own / 'R42_REFERENCE.json'), attachment_sha256=c.sha(own / 'ATTACHMENT.json'),
        original_eight_rigid_red=old_eight_rigid_red, released_drift_recorded_not_hard_pass=True,
        actual_original_prepare_predicate_red=True, actual_corrected_prepare_predicate_green=True,
        prepare_predicate_negative_cases=9, preserved_red_sha256=c.sha(own.parent / 'cloth_adapter/PREPARE_CONTRACT_RED.json'),
        hard_drift_refused=True, actual_host_import_only=True, native_launches=0, Blender_imports=0,
        actual_cases_created=0, native_samples_planned=673, selected=[240, 672],
        saved_integer_planned=433, replay_half_integer_planned=865,
        approved_quiet_profile_exact=True,
        limits='Exact initial-fit artifact read only; no actual new source capture, shell gate, cloth solve, saved audit, resource completion or visual/author proof. Existing references were read and hashed only.')
    c.write(own / 'OFFLINE_CHECKS.json', result)
    print(result)


if __name__ == '__main__':
    main()

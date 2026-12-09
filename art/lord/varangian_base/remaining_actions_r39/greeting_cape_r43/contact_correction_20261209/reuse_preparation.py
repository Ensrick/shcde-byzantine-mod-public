"""Reuse the exact measured R43 entry files for the second contact trial.

The original receipt continues to describe the original native execution. This
adapter never writes a new native entry or claims a fresh preparation.
"""
from pathlib import Path

from trial import BASE, BASE_FREEZE_SHA, BODY_SHA, require, read, sha, write_new


HERE = Path(__file__).resolve().parent
CASE = BASE.with_name('cloth_contact2_20261209')
ACTION = 'greeting_cape_r43_contact2'
NATIVE = Path('D:/CodexArtBackups/lord-varangian/greeting_cape_r43') / ACTION
PATTERN_SHA = 'ac6356357ce21f4c54658ac3f1f00453b0794a8bf0dd9ba1d1b8a1a915be767d'
ACTOR_BINDING_SHA = 'fa18fc4f31b06ad3ce782f6f8fa24de78cef042968155dbc3379195ecbc6848a'
PREPARED = {
    'input.npz': ('input_sha256', 'e8ba785633e513449012307441a7f992af3d26f3c1d804db0ac592a8c5a30b53'),
    'ENTRY_GATE.json': ('gate_sha256', '0cd6b3cb7f9c683e0e945883796ff8e5648bd608d3043b9d8a052197adc5a67f'),
    'ACTOR_PHASES.json': ('actor_sha256', '5299b21f3dca04002fb967eeb2c01e01cb2b52b3a97f75d9a4593ed57b8f0ac8'),
    'STATIC_SIGNATURE.json': ('static_sha256', 'd32d77df15008cb46afd0c308aa3007e5028eb0c0ff692a778366f9e8efbbb02'),
}
RESULT_SHA = '62467873ee6589b60f31df05b84cb80d9e4ede9cc93e8109287cf1cff0e1f333'
NATIVE_ENTRY_SHA = '9ff44ff8f3e9d24d31b148b82c58369ccf5e3d54e608569ed1e79772974ff594'
PREPARED_SHA = {name: digest for name, (_, digest) in PREPARED.items()}
PREPARED_SHA.update({'RESULTS.json': RESULT_SHA, 'NATIVE_ENTRY.json': NATIVE_ENTRY_SHA})
ARCHIVE = {BASE / 'FREEZE.json': BASE_FREEZE_SHA,
           BASE / 'dispatch_prepare/STARTED.json': 'a289baf44a2014a7e2b8e7747dfb7566cf269abcabde20c046dd5d21cfc0b355',
           BASE / 'ACTOR_BINDING.json': ACTOR_BINDING_SHA,
           BASE / 'TAILORED_PATTERN.npz': PATTERN_SHA,
           **{BASE / 'prepared' / name: digest for name, digest in PREPARED_SHA.items()}}
REUSE_FIELDS = {'prepared_sha256', 'parent_freeze', 'parent_freeze_sha256'}


def archive_pins():
    return {str(path.resolve()): digest for path, digest in ARCHIVE.items()}


def validate_archive(contract):
    contract.verify_files(archive_pins())
    origin_path = BASE / 'FREEZE.json'
    origin = read(origin_path)
    result = read(BASE / 'prepared/RESULTS.json')
    native = read(BASE / 'prepared/NATIVE_ENTRY.json')
    started = read(BASE / 'dispatch_prepare/STARTED.json')
    gate = read(BASE / 'prepared/ENTRY_GATE.json')
    actor = read(BASE / 'prepared/ACTOR_PHASES.json')
    source = origin['action']['actor_scene']
    require(started['freeze_sha256'] == result['freeze_sha256'] == result['native_entry_freeze_sha256']
            == native['freeze_sha256'] == BASE_FREEZE_SHA, 'Archive preparation freeze binding changed')
    require(result['native_entry_receipt_sha256'] == NATIVE_ENTRY_SHA and native == dict(
        stage='prepare', freeze_path=str(origin_path.resolve()), freeze_sha256=BASE_FREEZE_SHA,
        opened_path=source, opened_sha256=BODY_SHA, source_sha256=BODY_SHA),
        'Archive was not prepared by the expected native source')
    require(result['status'] == 'PASS: actual prepared entry; no animation/cloth approval'
            and result['source_sha256'] == BODY_SHA and result['native_solves'] == result['native_saves'] == 0
            and result['frames'] == 433 and result['rigid_entry_placement'] is False
            and result['eight_bindings'] is False and result['hard_bindings'] == 2
            and result['target_slots'] == 8 and result['released_slots'] == 6
            and result['initial_placement_sha256'] == contract.R43_INITIAL_SHA
            and result['initial_fit_kind'] == 'tailored_initial_v2', 'Archive preparation scope changed')
    for field, digest in PREPARED.values():
        require(result[field] == digest, 'Archive result does not bind ' + field)
    require(gate['status'] == 'PASS' and gate['total_crossing_pairs'] == 0
            and set(gate['targets']) == set(origin['colliders']) and gate['source_phase'] == 0
            and gate['source_sha256'] == BODY_SHA and gate['original_pattern_sha256'] == PATTERN_SHA
            and gate['input_sha256'] == PREPARED_SHA['input.npz'] and gate['shell_vertices'] == 2826
            and gate['shell_triangles'] == 5648, 'Archive is not the original physical entry guard')
    require(actor['source_sha256'] == BODY_SHA and actor['frames'] == list(range(433))
            and len(actor['hashes']) == 433 and len(actor['visible']) == 40 and len(actor['rigs']) == 4,
            'Archive actor phase scope changed')
    with contract.np.load(BASE / 'prepared/input.npz', allow_pickle=False) as arrays:
        contract.r43_validate_weights(arrays)
        contract.r43_reference_actor(actor['hashes'], arrays['transforms'], actor['visible'], actor['rigs'],
                                     read(BASE / 'prepared/STATIC_SIGNATURE.json'))
        require(contract.np.array_equal(arrays['positions'], contract.r43_initial_positions(arrays['transforms'])),
                'Archived entry positions differ from the fitted cape authority')
    return origin


def _validate_unchanged_entry(origin, target):
    """Check shared entry inputs without granting permission to use any path."""
    target_action = dict(target['action'], action_id=origin['action']['action_id'])
    require(target_action == origin['action'], 'Protected actor or timing changed')
    constant_fields = ('schema', 'approved_cape', 'approved_cape_sha256', 'pattern_sha256',
                       'colliders', 'warmup', 'cycles', 'cloth_profile', 'native_floor', 'terminal_settle_frames')
    require(all(target[field] == origin[field] for field in constant_fields),
            'Source garment, collider coverage, entry shell or clock changed')
    candidate_profile = dict(origin['profile'], self_distance_min=.003)
    require(target['profile'] == candidate_profile, 'Only the declared trial self-distance change may enter this cache')
    case = Path(target['case']).resolve()
    pattern = Path(target['pattern']).resolve()
    require(pattern == case.resolve() / 'TAILORED_PATTERN.npz' and sha(pattern) == PATTERN_SHA
            and sha(case / 'ACTOR_BINDING.json') == ACTOR_BINDING_SHA,
            'The actual pattern or actor binding bytes differ from the measured entry')
    stable_dependencies = dict(origin['dependencies'])
    stable_dependencies.pop(str((BASE / 'ACTOR_BINDING.json').resolve()))
    stable_dependencies.pop(str((BASE / 'TAILORED_PATTERN.npz').resolve()))
    mapped = target['dependencies']
    require(all(mapped.get(path) == digest for path, digest in stable_dependencies.items()),
            'A production preparation dependency changed')


def validate_equivalence(contract, origin, target):
    """Bind the original physical entry to the exact second trial."""
    contract.validate_freeze(target)
    case = CASE.resolve()
    native = NATIVE.resolve()
    require(case == BASE.parent.resolve() / CASE.name and native == NATIVE.parent.resolve() / NATIVE.name
            and Path(target['case']).resolve() == case and Path(target['native_out']).resolve() == native
            and target['action']['action_id'] == ACTION, 'Wrong or redirected preparation reuse destination')
    _validate_unchanged_entry(origin, target)


def binding(parent_path):
    return dict(schema='r43_exact_preparation_reuse/1',
                origin_freeze_sha256=BASE_FREEZE_SHA, origin_result_sha256=RESULT_SHA,
                target_parent_sha256=sha(parent_path), copied_sha256=PREPARED_SHA,
                native_preparation_runs=0,
                scope='Measured archived initial fit and full body authority; no new native preparation or contact verdict')


def prepared_pins(path, reuse_sha):
    return {**{str(path / name): digest for name, digest in PREPARED_SHA.items()},
            str(path / 'REUSE.json'): reuse_sha}


def materialize(contract, target, parent_path):
    """Copy one exact preparation package into one fresh authorized trial."""
    parent_path = Path(parent_path).resolve()
    require(parent_path == CASE.resolve() / 'FREEZE.json' and read(parent_path) == target,
            'Wrong trial parent for preparation reuse')
    origin = validate_archive(contract)
    validate_equivalence(contract, origin, target)
    destination = CASE.resolve() / 'prepared'
    destination.mkdir(exist_ok=False)
    for name, digest in PREPARED_SHA.items():
        source = BASE / 'prepared' / name
        with (destination / name).open('xb') as stream:
            stream.write(source.read_bytes())
        require(sha(destination / name) == digest, 'Changed preparation bytes while copying ' + name)
    reuse_path = destination / 'REUSE.json'
    record = binding(parent_path)
    write_new(reuse_path, record)
    return prepared_pins(destination, sha(reuse_path)), record


def install(contract):
    """Retain the existing validation for real native preparations."""
    original_dependencies = contract.dependencies
    original_validate_prepared = contract.validate_prepared

    def dependencies():
        files, colliders = original_dependencies()
        pins = {**archive_pins(), str(HERE / 'reuse_preparation.py'): sha(__file__)}
        require(all(files.get(path, digest) == digest for path, digest in pins.items()),
                'Original preparation dependency conflicts with a reuse pin')
        return {**files, **pins}, colliders

    def validate_prepared(freeze):
        prepared = CASE.resolve() / 'prepared'
        receipt = prepared / 'REUSE.json'
        if Path(freeze['case']).resolve() != CASE.resolve() or not receipt.is_file():
            return original_validate_prepared(freeze)
        parent_path = CASE.resolve() / 'FREEZE.json'
        require(REUSE_FIELDS <= set(freeze) and Path(freeze['parent_freeze']).resolve() == parent_path
                and sha(parent_path) == freeze['parent_freeze_sha256'], 'Reuse bound to a different parent freeze')
        parent = read(parent_path)
        require(parent == {key: value for key, value in freeze.items() if key not in REUSE_FIELDS},
                'Solve and reused preparation parent differ')
        origin = validate_archive(contract)
        validate_equivalence(contract, origin, parent)
        require(read(receipt) == binding(parent_path), 'Preparation reuse provenance changed')
        expected = prepared_pins(prepared, sha(receipt))
        require(freeze['prepared_sha256'] == expected, 'Incomplete prepared reuse pins')
        contract.verify_files(expected)

    contract.dependencies = dependencies
    contract.validate_prepared = validate_prepared

"""Explicit two-collar attachment trial; no Blender import or launch."""
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
PINS = [5, 6, 23, 24, 25, 26, 42, 43]
WEIGHTS = [1., 0., 0., 0., 0., 0., 0., 1.]
HARD = [0, 7]
BODY_SHA = '6d442b4e4a01992939c1c065efba8d5774eff2333c9b9bd7c1037b35a2f0b1bf'


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError('Unchanged core attachment anchor differs:' + before[:100])
    return text.replace(before, after)


def configure(c, case):
    from case_common import load, PIPE
    spec = c.read(OWN / 'ATTACHMENT.json')
    c.require(spec['target_vertex_ids'] == PINS and spec['weights'] == WEIGHTS
              and spec['hard_slots'] == HARD and spec['hard_vertex_ids'] == [5, 43]
              and spec['hard_attachment_tolerance_m'] == .0001,
              'Exact first R43 collar-release trial required')
    refs = c.read(OWN / 'R42_REFERENCE.json')['files']
    mapping = {row['path']: row['sha256'] for row in refs.values()}
    c.verify_files(mapping)
    source = c.read(refs['actor']['path'])
    build = c.read(refs['build']['path'])
    prior_audit = c.read(refs['audit']['path'])
    c.require(source['actor_sha256'] == BODY_SHA == build['source_sha256']
              and build['candidate_sha256'] == refs['candidate']['sha256']
              and build['selected'] == [120, 552] and build['native_samples'] == 553,
              'Actual preserved R42 source/cape clock differs')
    c.require(prior_audit['total_body_crossings'] == prior_audit['total_nonadjacent_self_crossings'] == 0
              and prior_audit['actual_saved_integer_contact_frames'] == 433,
              'Actual measured baseline reference absent; no inherited R43 clearance')
    c.R43_REFERENCE_FILES = mapping
    c.R43_REFERENCE = refs
    c.R43_PIN_WEIGHTS = c.np.asarray(WEIGHTS, dtype=float)
    c.R43_HARD_SLOTS = c.np.asarray(HARD, dtype=c.np.int64)
    tailored_spec = c.read(OWN / 'TAILORED_INPUT.json')
    for row in (tailored_spec['input'], tailored_spec['report']):
        c.require(c.sha(row['path']) == row['sha256'], 'Exact tailored input/report changed')
        mapping[row['path']] = row['sha256']
    fit_report = c.read(tailored_spec['report']['path'])
    c.require(fit_report['code_sha256'] == c.sha(OWN / 'make_initial_fit.py'),
              'Actual tailoring source differs from emitted input recipe')
    c.verify_files(fit_report['source_sha256'])
    mapping.update(fit_report['source_sha256'])
    with c.np.load(tailored_spec['input']['path'], allow_pickle=False) as archive:
        fitted = {key: archive[key].copy() for key in archive.files}
    with c.np.load(c.INPUT, allow_pickle=False) as archive:
        original_pattern = {key: archive[key].copy() for key in archive.files}
    for key in ('faces', 'triangles', 'uv', 'pins', 'source_pin_ids'):
        c.require(c.np.array_equal(fitted[key], original_pattern[key]),
                  'Tailoring changed protected topology/UV/reference identity:' + key)
    c.require(c.np.array_equal(fitted['pin_weights'], WEIGHTS)
              and c.np.array_equal(fitted['hard_slots'], HARD), 'Tailored active attachment authority differs')
    normalized = {key: value.copy() for key, value in original_pattern.items()}
    placement = fitted['original_placement']
    normalized['positions'] = (c.np.linalg.inv(placement) @ c.np.column_stack(
        [fitted['positions'], c.np.ones(1413)]).T).T[:, :3]
    normalized['rest_flat'] = fitted['rest_flat']
    normalized['bound'] = fitted['bound']
    normalized['targets'] = c.np.einsum('fij,pj->fpi', normalized['transforms'],
        c.np.column_stack([normalized['bound'], c.np.ones(8)]))[:, :, :3]
    # The host-written file is the authority, not this runtime's BLAS rounding
    # or ZIP/zlib encoding. Copy exact bytes; never regenerate a native hash.
    for row in (tailored_spec['normalized_pattern'], tailored_spec['normalization_origin_freeze']):
        c.require(c.sha(row['path']) == row['sha256'], 'Actual written normalization authority changed')
        mapping[row['path']] = row['sha256']
    c.R43_PATTERN_BYTES = Path(tailored_spec['normalized_pattern']['path']).read_bytes()
    c.INPUT = Path(case) / 'TAILORED_PATTERN.npz'
    c.INPUT_SHA = tailored_spec['normalized_pattern']['sha256']
    c.R43_INITIAL_SHA = tailored_spec['input']['sha256']

    def validate_pattern(data):
        c.require(set(data.keys()) == set(normalized), 'Exact tailored pattern schema required')
        for key, expected in normalized.items():
            if key in ('positions', 'targets'):
                c.require(data[key].shape == expected.shape and data[key].dtype == expected.dtype
                          and c.np.isfinite(data[key]).all() and c.np.isfinite(expected).all()
                          and c.np.max(c.np.abs(data[key]-expected)) < 2e-7,
                          'Written cape affine algebra differs at original tolerance:' + key)
            else:
                c.require(c.np.array_equal(data[key], expected), 'Exact tailored pattern authority differs:' + key)
        c.require(c.triangles_sha(data['triangles']) == c.TRI_SHA
                  and c.triangles_sha(data['faces']) == c.TRI_SHA,
                  'Tailored oriented connectivity differs')
        c.require(c.np.ptp(data['rest_flat'][:, 2]) < 1e-9
                  and c.np.max(c.np.abs(data['positions'][c.np.asarray(PINS)[HARD]]-data['targets'][0][HARD])) < 2e-7,
                  'Tailored planar rest or two hard local bindings differ')

    c.validate_pattern = validate_pattern

    def initial_positions(transforms):
        positions = fitted['positions'].copy()
        with c.np.load(refs['prepared_input']['path'], allow_pickle=False) as prepared:
            c.require(c.np.array_equal(transforms, prepared['transforms']),
                      'Cape-only trial changed protected complete body attachment phases')
        c.require(positions.shape == (1413, 3) and c.np.isfinite(positions).all(),
                  'Actual finite tailored phase-zero cape missing')
        return positions

    def reference_actor(hashes, transforms, visible, rigs, signature):
        authority = c.read(refs['phases']['path'])
        c.require(hashes == authority['hashes'] and visible == authority['visible']
                  and rigs == authority['rigs'] and authority['frames'] == list(range(433)),
                  'R43 must preserve every actual R42 source-body phase exactly')
        with c.np.load(refs['prepared_input']['path'], allow_pickle=False) as prepared:
            c.require(c.np.array_equal(transforms, prepared['transforms']),
                      'Protected R42 spine transform phases changed')
        c.require(json.loads(json.dumps(signature)) == c.read(refs['static']['path']),
                  'Protected R42 previously captured static schema changed')

    def validate_weights(data):
        c.require(c.np.array_equal(data['pins'], PINS)
                  and c.np.array_equal(data['pin_weights'], c.R43_PIN_WEIGHTS)
                  and c.np.array_equal(data['hard_slots'], c.R43_HARD_SLOTS),
                  'Actual prepared collar/released weight authority changed')

    c.r43_initial_positions = initial_positions
    c.r43_reference_actor = reference_actor
    c.r43_validate_weights = validate_weights
    # Original observer output gate remains intact except the renamed hard-only
    # field. Released-point drift is measured separately, never certified fixed.
    path = PIPE / 'completed_output.py'
    text = path.read_text(encoding='utf-8')
    if text.count("row['eight_pin_max_error_m']") != 2:
        raise ValueError('Original completed observer pin gate changed')
    text = text.replace("row['eight_pin_max_error_m']", "row['hard_pin_max_error_m']")
    text = replace_once(text,
        "and result['eight_bindings'] is True and result['rigid_entry_placement'] is True, 'Preparation output contract incomplete')",
        "and result['eight_bindings'] is False and result['rigid_entry_placement'] is False\n"
        "              and result['target_slots'] == 8 and result['hard_bindings'] == 2 and result['released_slots'] == 6\n"
        "              and result['initial_placement_sha256'] == c.R43_INITIAL_SHA\n"
        "              and result['initial_fit_kind'] == 'tailored_initial_v2', 'Preparation output contract incomplete')")
    output = load('completed_output', path, text)
    c.require(output.c is c, 'Scoped completed-output contract identity differs')
    base_prepare, base_solve, base_audit = output.prepare, output.solve, output.saved_audit

    def completed_prepare(freeze, freeze_path, launch_sha256):
        result = base_prepare(freeze, freeze_path, launch_sha256)
        with c.np.load(Path(freeze['case']) / 'prepared/input.npz', allow_pickle=False) as actual:
            validate_weights(actual)
            expected = initial_positions(actual['transforms'])
            c.require(c.np.array_equal(actual['positions'], expected),
                      'Completed fresh entry is not exact frozen tailored initial placement')
        return result

    def completed_solve(freeze, freeze_path, launch_sha256):
        result = base_solve(freeze, freeze_path, launch_sha256)
        out = Path(freeze['native_out'])
        setup, settle = c.read(out / 'SETUP.json'), c.read(out / 'COLLAR_SETTLE_READBACK.json')
        build = c.read(out / 'RESULTS.json')
        c.require(setup['actual_pin_weights'] == WEIGHTS and setup['hard_slots'] == HARD
                  and setup['hard_vertex_ids'] == [5, 43]
                  and setup['released_vertex_ids'] == [6, 23, 24, 25, 26, 42],
                  'Completed native solve lacks exact active/released attachment readback')
        c.require(build['collar_settle_sha256'] == c.sha(out / 'COLLAR_SETTLE_READBACK.json')
                  and settle['native_frame'] == 240 and settle['actor_phase'] == 0
                  and all(c.np.isfinite(settle[k]) and settle[k] >= 0 for k in ('step_max_m', 'step_rms_m'))
                  and len(settle['eight_reference_errors_m']) == 8,
                  'Completed native solve lacks actual selection-time settle measurement')
        result['attachment_scope'] = 'Two hard collar pins; six released reference points'
        return result

    def completed_audit(freeze, launch_sha256):
        result = base_audit(freeze, launch_sha256)
        out = Path(freeze['out']); observed = c.read(out / 'RESULTS.json')
        c.require(observed['hard_pin_vertex_ids'] == [5, 43], 'Saved observer hard-pin scope changed')
        for phase in range(433):
            row = c.read(out / ('FRAME_' + str(phase) + '.json'))
            errors = c.np.asarray(row['eight_reference_errors_m'])
            c.require(errors.shape == (8,) and c.np.isfinite(errors).all() and (errors >= 0).all()
                      and row['hard_vertex_ids'] == [5, 43]
                      and row['hard_pin_max_error_m'] == float(errors[HARD].max()),
                      'Saved hard-only attachment/readback scope incomplete')
        return result

    output.prepare, output.solve, output.saved_audit = completed_prepare, completed_solve, completed_audit
    c.R43_COMPLETED_OUTPUT_TEXT = text


def adapt_stage(stage, text):
    if stage == 'prepare':
        text = replace_once(text, 'positions = moved(pattern[\'positions\']); rest = moved(pattern[\'rest_flat\'])',
                            "positions = c.r43_initial_positions(transforms); rest = moved(pattern['rest_flat'])")
        text = replace_once(text, "np.max(np.abs(positions[c.PINS] - targets[0])) < 2e-7",
                            "np.max(np.abs(positions[np.asarray(c.PINS)[c.R43_HARD_SLOTS]] - targets[0][c.R43_HARD_SLOTS])) < 2e-7")
        text = replace_once(text, "                            placement=placement, frames=np.arange(start, end + 1))",
                            "                            placement=placement, frames=np.arange(start, end + 1),\n"
                            "                            pin_weights=c.R43_PIN_WEIGHTS, hard_slots=c.R43_HARD_SLOTS)")
        text = replace_once(text, "        c.write(out / 'STATIC_SIGNATURE.json', source_signature)",
                            "        c.r43_reference_actor(expected, transforms, visible, rigs, source_signature)\n"
                            "        c.write(out / 'STATIC_SIGNATURE.json', source_signature)")
        text = replace_once(text, 'frames=end - start + 1, eight_bindings=True, rigid_entry_placement=True,',
                            "frames=end - start + 1, eight_bindings=False, target_slots=8, hard_bindings=2, released_slots=6,\n"
                            "                      initial_placement_sha256=c.R43_INITIAL_SHA, initial_fit_kind='tailored_initial_v2',\n"
                            "                      rigid_entry_placement=False, initial_placement='Intrinsic front-gore tailoring and clasp fit; no replay projection; new entry checked',")
    elif stage == 'solve':
        text = replace_once(text, "        positions, rest, faces, pins, uv = (data[key] for key in ('positions', 'rest_flat', 'faces', 'pins', 'uv'))",
                            "        c.r43_validate_weights(data)\n"
                            "        positions, rest, faces, pins, uv = (data[key] for key in ('positions', 'rest_flat', 'faces', 'pins', 'uv'))")
        text = replace_once(text, "pin.add(pins.tolist(), 1., 'REPLACE')",
                            "\n        for vertex, weight in zip(pins, data['pin_weights']):\n"
                            "            if weight > 0:\n"
                            "                pin.add([int(vertex)], float(weight), 'REPLACE')\n"
                            "        actual_weights = []\n"
                            "        for vertex in pins:\n"
                            "            memberships = {entry.group: entry.weight for entry in cape.data.vertices[int(vertex)].groups}\n"
                            "            actual_weights.append(memberships.get(pin.index, 0.))\n"
                            "        c.require(np.array_equal(actual_weights, data['pin_weights']), 'Actual two hard collar weights differ')")
        text = replace_once(text, "'bindings': pins.tolist(), 'clock': clock.tolist(), 'material': c.MATERIAL,",
                            "'bindings': pins.tolist(), 'actual_pin_weights': actual_weights, 'hard_slots': c.R43_HARD_SLOTS.tolist(),\n"
                            "                                   'hard_vertex_ids': pins[c.R43_HARD_SLOTS].tolist(), 'released_vertex_ids': pins[data['pin_weights']==0].tolist(),\n"
                            "                                   'attachment_scope': 'Only two hard collar pins; six released reference slots have no drift pass criterion',\n"
                            "                                   'clock': clock.tolist(), 'material': c.MATERIAL,")
        text = replace_once(text, "            pin_error = float(np.linalg.norm(vertices[pins] - data['targets'][int(clock[frame])], axis=1).max())",
                            "            goal_errors = np.linalg.norm(vertices[pins] - data['targets'][int(clock[frame])], axis=1)\n"
                            "            pin_error = float(goal_errors[c.R43_HARD_SLOTS].max())")
        text = replace_once(text, "            raw.append(vertices.copy()); triangle_hashes.append(c.TRI_SHA)",
                            "            if frame == freeze['warmup']:\n"
                            "                displacement = np.linalg.norm(vertices-raw[-1], axis=1)\n"
                            "                c.write(out / 'COLLAR_SETTLE_READBACK.json', {'native_frame': frame, 'actor_phase': int(clock[frame]),\n"
                            "                    'step_max_m': float(displacement.max()), 'step_rms_m': float(np.sqrt(np.mean(displacement**2))),\n"
                            "                    'eight_reference_errors_m': goal_errors.tolist(), 'hard_vertex_ids': pins[c.R43_HARD_SLOTS].tolist(),\n"
                            "                    'scope': 'Actual four-second startup step measurement; no equilibrium claim'})\n"
                            "            raw.append(vertices.copy()); triangle_hashes.append(c.TRI_SHA)")
        text = replace_once(text, "raw_sha256=c.sha(out / 'native_samples.npz'), setup_sha256=c.sha(out / 'SETUP.json'),",
                            "raw_sha256=c.sha(out / 'native_samples.npz'), setup_sha256=c.sha(out / 'SETUP.json'),\n"
                            "                      collar_settle_sha256=c.sha(out / 'COLLAR_SETTLE_READBACK.json'),")
    elif stage == 'saved_audit':
        text = replace_once(text, "    c.validate_freeze(solve); c.validate_prepared(solve)",
                            "    c.validate_freeze(solve); c.validate_prepared(solve); c.r43_validate_weights(data)")
        text = replace_once(text, "            pin_error = float(np.linalg.norm(mid[data['pins']] - targets, axis=1).max())",
                            "            goal_errors = np.linalg.norm(mid[data['pins']] - targets, axis=1)\n"
                            "            pin_error = float(goal_errors[c.R43_HARD_SLOTS].max())")
        text = replace_once(text, "'raw_integer_error_m': replay_error, 'eight_pin_max_error_m': pin_error, 'shell_source_mapping_error_m': map_error,",
                            "'raw_integer_error_m': replay_error, 'hard_pin_max_error_m': pin_error,\n"
                            "                   'eight_reference_errors_m': goal_errors.tolist(), 'released_reference_max_error_m': float(goal_errors[data['pin_weights']==0].max()),\n"
                            "                   'hard_vertex_ids': data['pins'][c.R43_HARD_SLOTS].tolist(),\n"
                            "                   'attachment_scope': 'Two hard pins exact; six released points measured, no fixed-goal acceptance',\n"
                            "                   'shell_source_mapping_error_m': map_error,")
        text = replace_once(text, "maximum_pin_error_m=max(row['eight_pin_max_error_m'] for row in rows),",
                            "maximum_pin_error_m=max(row['hard_pin_max_error_m'] for row in rows),\n"
                            "                      hard_pin_vertex_ids=[5,43], released_reference_max_error_m=max(row['released_reference_max_error_m'] for row in rows),")
    else:
        raise ValueError('Explicit existing core stage required')
    return text

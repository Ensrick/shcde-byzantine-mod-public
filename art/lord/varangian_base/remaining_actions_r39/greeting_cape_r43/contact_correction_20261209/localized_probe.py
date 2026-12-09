"""Stop the exact narrow greeting solve at its genuine frame-300 checkpoint."""

from lean_checks import replace_once


MODES = {
    'margin3_normal': (.003, True),
    'margin6_no_normal': (.006, False),
}

CHECKPOINT = '''
            if frame == 300:
                lean_times['partial_simulation_with_actor_binding_checks'] = time.monotonic() - solve_started
                c.require(not action['loop'] and int(clock[frame]) == 60 and len(raw) == 301
                          and len(simulated_actor_hashes) == len(raw), 'Incomplete probe action prefix')
                c.verify_files(freeze['dependencies']); c.verify_files(freeze['prepared_sha256'])
                c.require(c.sha(action['actor_scene']) == action['actor_sha256']
                          and c.sha(freeze_path) == entry_sha256, 'Frozen probe input changed')
                setup = c.read(out / 'SETUP.json')
                physics = c.read(out / 'PHYSICS_READBACK.json')
                progress = c.read(out / 'PROGRESS.json')
                actors = c.read(out / 'SIMULATED_ACTOR_PHASES.json')
                margins = physics['outer_margin_per_collider']
                c.require(setup['sparse_binding_keys'] == 1298
                          and setup['local_hem_bending']['weighted_vertices'] == 39
                          and abs(setup['local_hem_bending']['max'] - .024) < 1e-8
                          and abs(physics['actual_self_distance_min'] - .002) < 1e-8
                          and physics['helmet_face_normal'] is PROBE_HELMET_NORMAL
                          and set(margins) == set(freeze['colliders'])
                          and all(abs(value - (PROBE_HELMET_MARGIN if name == HELMET else .003)) < 1e-8
                                  for name, value in margins.items()), 'Localized probe physics readback differs')
                c.require(progress['frame'] == 300 and progress['native_samples'] == 301
                          and actors['source_sha256'] == action['actor_sha256']
                          and actors['all_actual_steps_checked'] is True
                          and actors['frames'] == list(range(301))
                          and actors['binding_phase'] == clock[:301].tolist()
                          and actors['hashes'] == simulated_actor_hashes,
                          'Probe checkpoint or actor receipt differs')
                with np.load(out / 'checkpoint.npz', allow_pickle=False) as archive:
                    c.require(np.array_equal(archive['frames'], np.arange(301))
                              and archive['positions'].shape == (301, 1413, 3)
                              and np.array_equal(archive['triangles'], data['triangles'])
                              and archive['triangle_connectivity_sha256'].tolist() == triangle_hashes,
                              'Native checkpoint archive differs')
                c.require(result['native_save_count'] == 0, 'Diagnostic unexpectedly saved a blend')
                receipt_names = ('NATIVE_ENTRY.json', 'SETUP.json', 'PHYSICS_READBACK.json',
                                 'PROGRESS.json', 'SIMULATED_ACTOR_PHASES.json', 'checkpoint.npz')
                files = {name: c.sha(out / name) for name in receipt_names}
                lean_times['partial_checkpoint_and_input_recheck'] = (time.monotonic() - solve_started
                    - lean_times['partial_simulation_with_actor_binding_checks'])
                c.write(out / 'PROBE_PHASE_TIMING.json', {'seconds': lean_times,
                        'actual_simulated_actor_checks': len(simulated_actor_hashes), 'last_native_frame': frame})
                files['PROBE_PHASE_TIMING.json'] = c.sha(out / 'PROBE_PHASE_TIMING.json')
                result.update(status='COMPLETE: bounded native contact diagnostic', mode=PROBE_MODE,
                              helmet_outer_margin=PROBE_HELMET_MARGIN, helmet_face_normal=PROBE_HELMET_NORMAL,
                              source_sha256=action['actor_sha256'], native_samples=len(raw),
                              last_native_frame=frame, last_actor_phase=int(clock[frame]), files_sha256=files,
                              elapsed_seconds=time.monotonic() - started,
                              limits='Partial native geometry through phase 60; no replay save, audit or approval.')
                c.write(out / 'PROBE_RESULT.json', result)
                print('R43 localized native probe complete', PROBE_MODE, flush=True)
                return
'''


def adapt(source, mode):
    """Derive one fixed helmet contrast from ``trial.solve_source(source)``."""
    margin, normal = MODES[mode]
    for guard in (
        "lean_times['cloth_setup'] = solve_started - lean_started",
        "cs.vertex_group_bending = hem.name; cs.bending_stiffness_max = .024",
        'actual_actor = n.actor_hash(visible, rigs)',
        "c.require(actual_actor == expected[int(clock[frame])], 'Actual simulation actor/source clock differs:'+str(frame))",
        "c.require(np.array_equal(n.binding_transform(), data['transforms'][int(clock[frame])]), 'Actual simulation binding/source clock differs:'+str(frame))",
        'simulated_actor_hashes.append(actual_actor)',
        "np.savez_compressed(out / 'checkpoint.npz', positions=np.asarray(raw)",
        '        raw = []; triangle_hashes',
    ):
        if source.count(guard) != 1:
            raise ValueError('Expected exact narrow native recipe guard: ' + guard)
    source = replace_once(source, '        for name in freeze[\'colliders\']:\n',
        f'        PROBE_MODE = {mode!r}\n'
        f'        PROBE_HELMET_MARGIN = {margin!r}\n'
        f'        PROBE_HELMET_NORMAL = {normal!r}\n'
        '        for name in freeze[\'colliders\']:\n')
    source = replace_once(source, 'obj.collision.thickness_outer = HELMET_MARGIN if name == HELMET else .003;',
        'obj.collision.thickness_outer = PROBE_HELMET_MARGIN if name == HELMET else .003;')
    source = replace_once(source, 'obj.collision.use_normal = True',
        'obj.collision.use_normal = PROBE_HELMET_NORMAL')

    # Keep all per-step checks and cadence writes through frame 300. Physically
    # remove the replay builder so a diagnostic cannot write a candidate blend.
    begin = "            if action['loop'] and frame >= freeze['warmup'] + duration"
    end = '    except Exception as error:\n'
    if source.count(begin) != 1 or source.count(end) != 1:
        raise ValueError('Original checkpoint/replay boundary changed')
    prefix, tail = source.split(begin)
    removed, suffix = tail.split(end)
    if removed.count('bpy.ops.wm.save_as_mainfile') != 1:
        raise ValueError('Original candidate save boundary changed')
    # Move the inherited work cap immediately before the diagnostic cutoff.
    cap = "            c.require(time.monotonic() - solve_started < 1200, 'Native solve exceeded1200s work cap; genuine checkpoint retained')\n"
    if removed.count(cap) != 1:
        raise ValueError('Original native work cap changed')
    success = "    c.write(out / 'RESULTS.json', result)\n    print("
    if suffix.count(success) != 1:
        raise ValueError('Original native result boundary changed')
    failure_code = suffix.split(success)[0]
    return (prefix + cap + CHECKPOINT + "        raise RuntimeError('Native diagnostic did not reach frame 300')\n"
            + end + failure_code + '\n\nmain()\n')

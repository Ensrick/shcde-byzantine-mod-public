"""Avoid duplicate full scene traversals in a fresh R43 greeting solve.

The actual simulation still checks the full actor and spine at every step.
Final approval still needs the independent saved-scene audit on every phase.
"""


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Original solve guard changed: ' + old.splitlines()[0])
    return source.replace(old, new, 1)


def adapt(source):
    """Return the native recipe with scoped entry and reopen probes and timings."""
    # Refuse to adapt a native stream whose full actor, binding, or receipt
    # assertions have already changed. These lines are deliberately untouched.
    for guard in (
        'actual_actor = n.actor_hash(visible, rigs)',
        "c.require(actual_actor == expected[int(clock[frame])], 'Actual simulation actor/source clock differs:'+str(frame))",
        "c.require(np.array_equal(n.binding_transform(), data['transforms'][int(clock[frame])]), 'Actual simulation binding/source clock differs:'+str(frame))",
        'simulated_actor_hashes.append(actual_actor)',
    ):
        if source.count(guard) != 1:
            raise ValueError('Actual full actor stream guard changed: ' + guard)

    source = replace_once(source,
        "        expected = authority['hashes']\n"
        '        for phase in range(duration + 1):',
        "        c.require(start == 0 and end == 432 and action['fps'] == 60 and not action['loop']\n"
        "                  and freeze['warmup'] == 240 and freeze['terminal_settle_frames'] == 0,\n"
        "                  'Sampled repeated checks are limited to the frozen one-shot R43 greeting')\n"
        "        expected = authority['hashes']\n"
        '        lean_probes = (0, 48, 210, 432)\n'
        "        lean_times = {'entry_with_static_snapshot': time.monotonic() - started}\n"
        '        lean_started = time.monotonic()\n'
        '        for phase in lean_probes:')
    source = replace_once(source,
        "        clock = c.make_clock(action, terminal_settle=freeze['terminal_settle_frames']); final = len(clock) - 1",
        "        lean_times['original_actor_probes'] = time.monotonic() - lean_started\n"
        "        clock = c.make_clock(action, terminal_settle=freeze['terminal_settle_frames']); final = len(clock) - 1\n"
        "        c.require(clock.tolist() == [0] * 241 + list(range(1, 433)), 'Original native greeting clock differs')\n"
        '        lean_started = time.monotonic()')
    source = replace_once(source,
        '        for frame in range(freeze[\'warmup\'], min(final, freeze[\'warmup\'] + duration) + 1):',
        '        for phase in lean_probes:\n'
        "            frame = freeze['warmup'] + phase")
    source = replace_once(source,
        '        scene.frame_set(0); bpy.context.view_layer.update()\n'
        "        mesh = bpy.data.meshes.new('R39 actual accepted flat textile')",
        "        lean_times['temporary_clock_and_actor_probes'] = time.monotonic() - lean_started\n"
        '        lean_started = time.monotonic()\n'
        '        scene.frame_set(0); bpy.context.view_layer.update()\n'
        "        mesh = bpy.data.meshes.new('R39 actual accepted flat textile')")
    source = replace_once(source,
        '        solve_started = time.monotonic()\n',
        '        solve_started = time.monotonic()\n'
        "        lean_times['cloth_setup'] = solve_started - lean_started\n")
    source = replace_once(source,
        '        if selected is None:\n',
        "        lean_times['all_simulation_steps_with_actor_binding_checks'] = time.monotonic() - solve_started\n"
        '        lean_started = time.monotonic()\n'
        '        if selected is None:\n')
    source = replace_once(source,
        "        bpy.ops.wm.open_mainfile(filepath=action['actor_scene']); scene = bpy.context.scene\n",
        "        lean_times['archive_and_input_recheck'] = time.monotonic() - lean_started\n"
        '        lean_started = time.monotonic()\n'
        "        bpy.ops.wm.open_mainfile(filepath=action['actor_scene']); scene = bpy.context.scene\n")
    source = replace_once(source,
        '        for phase in range(duration + 1):\n'
        '            scene.frame_set(start + phase); bpy.context.view_layer.update()\n'
        "            c.require(n.actor_hash(visible, rigs) == expected[phase], 'Reopened actor differs:'+str(phase))\n",
        '        for phase in lean_probes:\n'
        '            scene.frame_set(start + phase); bpy.context.view_layer.update()\n'
        '            c.require(n.actor_hash(visible, rigs) == expected[phase]\n'
        "                      and np.array_equal(n.binding_transform(), data['transforms'][phase]),\n"
        "                      'Reopened actor/binding differs:'+str(phase))\n"
        "        lean_times['reopen_static_snapshot_and_actor_probes'] = time.monotonic() - lean_started\n"
        '        lean_started = time.monotonic()\n')
    return replace_once(source,
        "        gap = np.linalg.norm(raw[selected[0]] - raw[selected[1]], axis=1)\n",
        "        lean_times['replay_terminal_holds_save_and_input_recheck'] = time.monotonic() - lean_started\n"
        "        c.write(out / 'SOLVE_PHASE_TIMING.json', {'seconds': lean_times, 'duplicate_pass_probe_phases': list(lean_probes),\n"
        "            'actual_simulated_actor_checks': len(simulated_actor_hashes), 'required_saved_audit_actor_phases': 433,\n"
        "            'scope': 'Timed groups include their evaluations and receipts. Independent full saved audit remains mandatory.'})\n"
        "        gap = np.linalg.norm(raw[selected[0]] - raw[selected[1]], axis=1)\n")

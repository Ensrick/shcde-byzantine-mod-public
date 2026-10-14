"""Adapt an inspected complete shielded chop into the native fitted guard."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import AUTHORED, Guard, leg_pose, arm_frame, arm_angles, flex

SOURCE = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-mantle-head-r23-20261011/alert_m/inspection_frozen.blend')
SOURCE_SHA = '1f7692b15fe2bc9f49f6755587a0bfce6f2c3b782eed5555b75da47d1ebd2f7b'
DONOR = ART / 'reference_workflow/sources/kaykit_adventurers_1_0/Knight.glb'
DONOR_SHA = '60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168'
CLIP = '1H_Melee_Attack_Chop'
ACTION = 'Foot R27 | shielded overhead chop and recovery'
START, ACTIVE_END, END, FPS = 121, 181, 241, 30
BODY_MAP = dict(Hips='hips', Spine='spine', Spine1='chest', Spine2='chest',
                Neck='chest', Head='head', RightShoulder='chest', LeftShoulder='chest')
ARM_MAP = dict(clavicle_r='chest', upperarm_r='upperarm.r', lowerarm_r='lowerarm.r', hand_r='hand.r')


def grip_frame(source_slot, source_axis, native_hand, native_axis):
    native_in_slot = source_slot.inverted() @ native_hand
    alignment = (native_in_slot @ native_axis).rotation_difference(source_axis)
    return native_in_slot, alignment


def source_rows():
    assert sha(DONOR) == DONOR_SHA
    old_objects, old_actions = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(DONOR))
    imported = set(bpy.data.objects) - old_objects
    donor = next(o for o in imported if o.type == 'ARMATURE')
    action = next(a for a in set(bpy.data.actions) - old_actions if a.name == CLIP or a.name.startswith(CLIP + '.'))
    prior.ac.play(donor, action)
    assert abs(action.frame_range[0]) < 1e-5 and abs(action.frame_range[1] - 32) < 1e-5
    names = set(BODY_MAP.values()) | set(ARM_MAP.values()) | {'upperarm.l', 'hand.l', 'foot.l', 'foot.r'}
    rows, local_positions = [], {bone.name: [] for bone in donor.pose.bones}
    for phase in np.arange(0., 32.001, .25):
        frame(float(phase))
        rows.append({name: fit.world(donor, donor.pose.bones[name]).copy() for name in names})
        if float(phase).is_integer():
            for bone in donor.pose.bones:
                local_positions[bone.name].append(list(bone.location))
    translation = {}
    for name, values in local_positions.items():
        span = np.ptp(values, axis=0)
        if float(np.max(np.abs(span))) > 1e-7:
            translation[name] = list(span)
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    for action in set(bpy.data.actions) - old_actions:
        if not action.users:
            bpy.data.actions.remove(action)
    return rows, translation


def sample(rows, phase):
    x = max(0., min(len(rows) - 1., phase * 4))
    a, b = rows[math.floor(x)], rows[math.ceil(x)]
    u = x % 1
    return {name: Matrix.LocRotScale(a[name].translation.lerp(b[name].translation, u),
            a[name].to_quaternion().slerp(b[name].to_quaternion(), u), None) for name in a}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--amplitude', type=float, default=1.)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--reference-sha')
    parser.add_argument('--timing-trace', type=Path)
    parser.add_argument('--weapon-frames', type=Path)
    parser.add_argument('--weapon-frames-sha')
    parser.add_argument('--assets-reference', type=Path)
    parser.add_argument('--assets-reference-sha')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert 0 < args.amplitude <= 1.
    assert sha(SOURCE) == SOURCE_SHA
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'build_chop.py').write_bytes(Path(__file__).read_bytes())
    (args.out / 'arm_target.py').write_bytes(Path(__file__).with_name('arm_target.py').read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    frame(START)
    ready, limits = pose(rig), prior.limits(rig)
    if args.assets_reference:
        assert sha(args.assets_reference) == args.assets_reference_sha
        cached_assets = json.loads(args.assets_reference.read_text())
        assert cached_assets['source_sha256'] == SOURCE_SHA and not cached_assets['source_original_asset_deficits']
        assert sha(Path(cached_assets['candidate'])) == cached_assets['candidate_sha256']
        assets = cached_assets['source_asset_hashes']
    else:
        assets = compact_assets()
    ready_world = {b.name: fit.world(rig, b).copy() for b in rig.pose.bones}
    for action in bpy.data.actions:
        action.use_fake_user = True
    for obj in scene.objects:
        for modifier in obj.modifiers:
            if modifier.type in ('CLOTH', 'COLLISION'):
                modifier.show_viewport = modifier.show_render = False
    gear = list(dict.fromkeys(SWORD + json.loads(scene['r9_shields'])['templar_heater']['objects'] +
                ['R6 shield | templar_heater | Handle', 'R6 shield | templar_heater | Strap']))
    mounts, sockets = {}, {}
    for name in gear:
        obj = bpy.data.objects[name]
        obj.hide_viewport = False
        obj.hide_set(False)
        bone = 'RightHand' if name in SWORD else 'LeftHand'
        mounts[name] = dict(bone=bone, matrix=[list(row) for row in
            fit.world(rig, rig.pose.bones[P + bone]).inverted() @ obj.matrix_world])
        assert len(obj.constraints) == 1
        constraint = obj.constraints[0]
        assert constraint.type == 'CHILD_OF' and constraint.target == rig
        assert constraint.subtarget == P + bone and constraint.influence == 1
        sockets[name] = dict(name=constraint.name, bone=constraint.subtarget,
            inverse=[list(row) for row in constraint.inverse_matrix], basis=[list(row) for row in obj.matrix_basis])
        obj.animation_data_clear()
    if args.reference:
        assert args.reference_sha and sha(args.reference) == args.reference_sha
        cached = json.loads(args.reference.read_text())
        assert cached['source_sha256'] == DONOR_SHA and cached['action'] == CLIP
        assert cached['fps'] == 30 and cached['step'] == .25 and len(cached['rows']) == 129
        donors = [{name: Matrix(value) for name, value in row.items()} for row in cached['rows']]
        translations = cached['native_translation_spans']
    else:
        donors, translations = source_rows()
        dump(args.out / 'donor_reference.json', dict(source_sha256=DONOR_SHA, action=CLIP,
            fps=30, step=.25, native_translation_spans=translations,
            rows=[{name: [list(r) for r in matrix] for name, matrix in row.items()} for row in donors]))
    rig.animation_data_clear()
    restore(rig, ready)
    guard = Guard(rig)
    guard.check()
    reference = donors[0]
    arm_solver = None
    weapon_reference = None
    baseline_arm = None
    if args.weapon_frames:
        assert args.weapon_frames_sha and sha(args.weapon_frames) == args.weapon_frames_sha
        weapon_reference = json.loads(args.weapon_frames.read_text())
        assert weapon_reference['donor_sha256'] == DONOR_SHA and weapon_reference['dense']
        assert weapon_reference['candidate_sha256'] == sha(args.weapon_frames.with_name('inspection_precloth.blend'))
        assert weapon_reference['source_binding']['parent_bone'] == 'handslot.r'
        assert len(weapon_reference['source']) == len(donors)
        for index, row in enumerate(weapon_reference['source']):
            assert row['frame'] == index * .25
            assert np.abs(np.array(row['hand']) - np.array(donors[index]['hand.r'])).max() < 2e-6
        axes = np.array([row['slot_local_axis'] for row in weapon_reference['source']])
        assert np.ptp(axes, axis=0).max() < 1e-5, 'Source weapon is not rigid at its recorded grip'
        assert np.abs(np.array(weapon_reference['target']['hand']) - np.array(ready_world[P + 'RightHand'])).max() < 2e-6
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from arm_target import ArmTarget
        arm_solver = ArmTarget(rig, guard)
        baseline_arm = arm_solver.solve(ready_world[P + 'RightHand'].translation, ready_world[P + 'RightHand'].to_quaternion())
        guard.check()
        assert baseline_arm['projected_position_error'] < 2e-5
        restore(rig, ready)
        source_slot = Matrix(weapon_reference['source'][0]['slot']).to_quaternion()
        native_blade = Vector(weapon_reference['target']['hand_local_axis'])
        slot_blade = Vector(weapon_reference['source'][0]['slot_local_axis'])
        native_in_slot, grip_alignment = grip_frame(source_slot, slot_blade,
            ready_world[P + 'RightHand'].to_quaternion(), native_blade)
        source_reach = sum((reference[b].translation - reference[a].translation).length
                           for a, b in (('upperarm.r', 'lowerarm.r'), ('lowerarm.r', 'hand.r')))
        hand_ratio = sum(arm_solver.lengths) / source_reach
        source_chest = reference['chest']
        source_hand_local = source_chest.inverted() @ reference['hand.r'].translation
        native_chest = ready_world[P + 'Spine2']
        native_hand_offset = ready_world[P + 'RightHand'].translation - native_chest.translation
    timing_progress, timing_source = [0., .4, .5333333333333333, 1.], [0., 12., 18., 32.]
    timing_receipt = None
    if args.timing_trace:
        trace = json.loads(args.timing_trace.read_text())
        previous_build = json.loads(args.timing_trace.with_name('build.json').read_text())
        assert trace['candidate_sha256'] == previous_build['candidate_sha256']
        assert sha(Path(previous_build['candidate'])) == trace['candidate_sha256']
        assert previous_build['source_sha256'] == SOURCE_SHA
        assert previous_build['donor']['sha256'] == DONOR_SHA and previous_build['donor']['amplitude'] == args.amplitude
        phases = np.arange(START, ACTIVE_END + .001, .5)
        assert [row['frame'] for row in trace['rows']] == list(phases[1:])
        old = {row['frame']: row['donor_frame'] for row in previous_build['samples']}
        timing_source = [old[float(phase)] for phase in phases]
        steps = np.array([row['maximum_degrees'] for row in trace['rows']])
        assert np.isfinite(steps).all() and (steps >= 0).all()
        if weapon_reference is not None:
            def grip_rotation(phase):
                x = min(128., max(0., phase * 4))
                a, b = [weapon_reference['source'][index] for index in (math.floor(x), math.ceil(x))]
                return Matrix(a['slot']).to_quaternion().slerp(Matrix(b['slot']).to_quaternion(), x % 1)
            rotations = [grip_rotation(phase) for phase in timing_source]
            blade_steps = [math.degrees(a.rotation_difference(b).angle) for a, b in zip(rotations, rotations[1:])]
            steps = np.maximum(steps, np.minimum(blade_steps, 360 - np.array(blade_steps)))
        timing_progress = np.r_[0., np.cumsum(steps + .5)]
        timing_progress /= timing_progress[-1]
        assert timing_source[0] == 0 and timing_source[-1] == 32 and np.all(np.diff(timing_source) > 0)
        timing_receipt = dict(path=str(args.timing_trace), sha256=sha(args.timing_trace),
                              basis='Whole-body maximum native joint arc plus positive time floor; original source order retained')
    def observed(row):
        return {name: row[source] for name, source in ARM_MAP.items()}
    arm_reference = arm_frame(observed(reference))
    reference_flex = flex(observed(reference))
    parent = ready_world[P + 'RightShoulder'].to_quaternion()
    upper_local = parent.inverted() @ ready_world[P + 'RightArm'].to_quaternion()
    hinge_local = guard.calibration['upper_rest'].inverted() @ guard.calibration['normal']
    hinge = (upper_local @ hinge_local).normalized()
    direction = (parent.inverted() @ (ready_world[P + 'RightForeArm'].translation -
                                      ready_world[P + 'RightArm'].translation)).normalized()
    abduction_axis = hinge.cross(direction).normalized()
    ratio = ready_world[P + 'Hips'].translation.z / reference['hips'].translation.z
    assert .5 < ratio < 20
    planted = {side: (ready_world[P + side + 'Foot'].translation,
                       ready_world[P + side + 'Foot'].to_quaternion()) for side in ('Right', 'Left')}
    keyed, prop_keys, previous, records = {}, {name: {} for name in gear}, {}, []
    previous_flexion = None
    maximum_mount = 0.
    first_raw_reach_failure = None
    for phase in np.arange(1., END + .001, .5):
        restore(rig, ready)
        donor_phase = float(np.interp((phase - START) / (ACTIVE_END - START), timing_progress, timing_source))
        row = sample(donors, donor_phase)
        if START < phase < ACTIVE_END:
            for name, source in BODY_MAP.items():
                delta = row[source].to_quaternion() @ reference[source].to_quaternion().inverted()
                delta = Quaternion().slerp(delta, args.amplitude)
                fit.set_rotation(rig, rig.pose.bones[P + name], delta @ ready_world[P + name].to_quaternion())
            hips = rig.pose.bones[P + 'Hips']
            displacement = (row['hips'].translation - reference['hips'].translation) * ratio * args.amplitude
            hips.location = Vector(ready[hips.name]['location']) + pelvis_local_shift(rig, displacement)
            fit.update()
            if arm_solver is None:
                theta, phi = arm_angles(arm_reference, observed(row), previous_flexion)
                previous_flexion = theta
                orientation = Quaternion(hinge, theta * args.amplitude) @ Quaternion(abduction_axis, phi * args.amplitude) @ upper_local
                fit.set_rotation(rig, rig.pose.bones[P + 'RightArm'],
                                 fit.world(rig, rig.pose.bones[P + 'RightShoulder']).to_quaternion() @ orientation)
                rig.pose.bones[P + 'RightForeArm'].rotation_quaternion = (
                    Quaternion(ready[P + 'RightForeArm']['rotation']) @ Quaternion(Vector((0, 0, -1)),
                    (flex(observed(row)) - reference_flex) * args.amplitude))
            fit.update()
            lower_by = 0.
            raw_reach = {}
            for side, (target, _) in planted.items():
                upper, lower = [rig.pose.bones[P + side + name] for name in ('UpLeg', 'Leg')]
                head = fit.position(rig, upper)
                length = (upper.tail - upper.head).length + (lower.tail - lower.head).length
                distance = (head - target).length
                raw_reach[side] = dict(distance=distance, summed_native_lengths=length)
                reach = .97 * length
                horizontal = (head.x - target.x)**2 + (head.y - target.y)**2
                assert horizontal < reach * reach, 'Horizontal donor displacement exceeds native leg reach'
                lower_by = max(lower_by, head.z - target.z - math.sqrt(reach * reach - horizontal))
                if distance >= length - 1e-5 and first_raw_reach_failure is None:
                    first_raw_reach_failure = dict(frame=float(phase), side=side, **raw_reach[side])
            hips.location += pelvis_local_shift(rig, (0, 0, -lower_by))
            fit.update()
            for side, (target, orientation) in planted.items():
                try:
                    leg_pose(rig, side, target, fit.position(rig, rig.pose.bones[P + side + 'Leg']), orientation)
                except Exception as error:
                    dump(args.out / 'rejected_leg.json', dict(frame=float(phase), side=side,
                        donor_frame=donor_phase, raw_reach=raw_reach, pelvis_lowering=lower_by,
                        error=str(error), pose=pose(rig)))
                    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / 'rejected_leg.blend'), compress=True)
                    raise
            if arm_solver is not None:
                x = min(128., max(0., donor_phase * 4))
                left, right = [weapon_reference['source'][index] for index in (math.floor(x), math.ceil(x))]
                slot = Matrix(left['slot']).to_quaternion().slerp(Matrix(right['slot']).to_quaternion(), x % 1)
                envelope = math.sin(math.pi * donor_phase / 32)**2
                hand_orientation = slot @ Quaternion().slerp(grip_alignment, envelope) @ native_in_slot
                source_hand_delta = source_chest.to_quaternion() @ (
                    row['chest'].inverted() @ row['hand.r'].translation - source_hand_local)
                chest_now = fit.world(rig, rig.pose.bones[P + 'Spine2'])
                body_turn = chest_now.to_quaternion() @ native_chest.to_quaternion().inverted()
                hand_target = chest_now.translation + body_turn @ (native_hand_offset + source_hand_delta * hand_ratio)
                try:
                    arm_metric = arm_solver.solve(hand_target, hand_orientation)
                except Exception as error:
                    dump(args.out / 'rejected_arm.json', dict(frame=float(phase), donor_frame=donor_phase,
                        target=list(hand_target), orientation=list(hand_orientation), error=str(error), pose=pose(rig)))
                    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / 'rejected_arm.blend'), compress=True)
                    raise
        try:
            metric = guard.check()
        except Exception as error:
            dump(args.out / 'rejected_pose.json', dict(frame=float(phase), donor_frame=donor_phase,
                error=str(error), pose=pose(rig)))
            bpy.ops.wm.save_as_mainfile(filepath=str(args.out / 'rejected_pose.blend'), compress=True)
            raise
        for name, socket in sockets.items():
            obj = bpy.data.objects[name]
            obj.matrix_basis = Matrix(socket['basis'])
            obj.rotation_mode = 'QUATERNION'
            for path, value in (('location', obj.location), ('rotation_quaternion', obj.rotation_quaternion), ('scale', obj.scale)):
                put(prop_keys[name], path, value, float(phase))
        fit.update()
        for name, mount in mounts.items():
            actual = fit.world(rig, rig.pose.bones[P + mount['bone']]).inverted() @ bpy.data.objects[name].matrix_world
            maximum_mount = max(maximum_mount, float(np.abs(np.array(actual) - np.array(mount['matrix'])).max()))
        assert maximum_mount < 2e-5
        for bone in rig.pose.bones:
            rotation = np.asarray(bone.rotation_quaternion, dtype=np.float64)
            if bone.name in AUTHORED and bone.name in previous and float(rotation @ previous[bone.name]) < 0:
                rotation = -rotation
            previous[bone.name] = rotation.copy()
            for path, value in (('rotation_quaternion', rotation), ('location', bone.location), ('scale', bone.scale)):
                put(keyed, f'pose.bones["{bone.name}"].' + path, value, float(phase))
        records.append(dict(frame=float(phase), donor_frame=donor_phase, anatomy=metric,
                            pelvis_support_lowering=lower_by if START < phase < ACTIVE_END else 0.,
                            arm_target=arm_metric if arm_solver is not None and START < phase < ACTIVE_END else None))
        if phase % 30 == 0 or START < phase < ACTIVE_END and phase % 5 == 0:
            print('R27 CHOP KEYED', phase, arm_metric if arm_solver is not None and START < phase < ACTIVE_END else '', flush=True)
    action = prior.ac.write_keys(ACTION, rig, keyed)
    for name, bank in prop_keys.items():
        prior.ac.write_keys('Foot R27 | unchanged hand socket | ' + name, bpy.data.objects[name], bank)
    scene.frame_start, scene.frame_end, scene.render.fps = START, ACTIVE_END, FPS
    frame(START)
    assert prior.limits(rig) == limits
    after = compact_assets()
    deficits = [(category, name) for category, items in assets.items() for name, value in items.items()
                if after.get(category, {}).get(name) != value]
    assert not deficits, deficits
    target = args.out / 'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    dump(args.out / 'build.json', dict(candidate=str(target), candidate_sha256=sha(target),
        source=str(SOURCE), source_sha256=SOURCE_SHA, action=action.name,
        start=START, end=ACTIVE_END, padded_end=END, fps=FPS,
        source_pose=ready, ready_pose=ready, source_asset_hashes=assets, native_limits=limits,
        mounts=mounts, socket_constraints=sockets, maximum_mount_matrix_error=maximum_mount,
        raw_unadapted_leg_reach_red=first_raw_reach_failure,
        authored_bones=sorted(AUTHORED), samples=records, source_original_asset_deficits=deficits,
        arm_target_baseline=baseline_arm, source_weapon_frame_sha256=args.weapon_frames_sha,
        native_hand_travel_ratio=hand_ratio if arm_solver else None,
        source_assets_reference_sha256=args.assets_reference_sha,
        donor=dict(path=str(DONOR), sha256=DONOR_SHA, action=CLIP, range=[0, 32], fps=30,
                   native_translation_spans=translations, pelvis_height_ratio=ratio,
                   time_map=[[float(source), float(START + phase * (ACTIVE_END - START))]
                             for source, phase in zip(timing_source, timing_progress)],
                   timing_receipt=timing_receipt, amplitude=args.amplitude),
        limitations=['Source-informed native-hinge adaptation, not a complete direct retarget or donor-fidelity pass.',
            'Native wrist/fingers and shield forearm stay fixed; shoulder/hip source translations beyond pelvis are not yet adapted.',
            'Source feet remain planted; native fixed-length legs solve to the original foot targets.',
            'Actual equipped surfaces, saved intermediate motion, cloth and native render pending.'],
        author_status='MOTION CANDIDATE; not approved'))
    print('R27 CHOP BODY SAVED', sha(target), flush=True)


if __name__ == '__main__':
    main()

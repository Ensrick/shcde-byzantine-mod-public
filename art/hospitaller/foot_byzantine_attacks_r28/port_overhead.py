"""Transfer the complete approved Varangian cut into protected native joints."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard, leg_pose, flex
HERE = Path(__file__).resolve().parent

SOURCE = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-mantle-head-r23-20261011/alert_m/inspection_frozen.blend')
SOURCE_SHA = '1f7692b15fe2bc9f49f6755587a0bfce6f2c3b782eed5555b75da47d1ebd2f7b'
DONOR_SHA = '707b84f5308e1f185429ed7f2dfbbb414fd630c16aba7a010019fb3c0739a045'
DONORS = {
    DONOR_SHA: dict(action='Varangian_R4_Deep_Overhead_Backswing',frames=[25,73],weapon='Varangian_Core_sword_shield_Weapon',label='Varangian overhead'),
    '93d809bbd42bdb12c41681e17e035a3742ddc550b3cf03110cb7eeff855c6de5':
        dict(action='Vanguard_Approved_Guard_Stepping_Thrust_R49',frames=[1,49],weapon='Vanguard_Sword',label='Vanguard stepping thrust'),
}
START, END, PAD, FPS = 121, 193, 241, 30
BODY = {n: MAP[n] for n in ('Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'RightShoulder', 'LeftShoulder')}


def arm_space(row):
    parent = row['clavicle_r'].to_quaternion().inverted()
    up = (parent @ (row['lowerarm_r'].translation - row['upperarm_r'].translation)).normalized()
    lo = (parent @ (row['hand_r'].translation - row['lowerarm_r'].translation)).normalized()
    return native.frame(up.cross(lo).normalized(), up).to_quaternion()


def protected_signature(rig):
    import hashlib
    result = dict(bones={}, meshes={}, materials={}, images={})
    limits = prior.limits(rig)
    for b in rig.data.bones:
        pb = rig.pose.bones[b.name]
        result['bones'][b.name] = dict(rest=[list(r) for r in b.matrix_local], parent=b.parent.name if b.parent else None,
            length=b.length, mode=pb.rotation_mode, constraints=limits.get(b.name))
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.hide_render or any(w in o.name.lower() for w in ('mantle', 'cloak', 'cape')):
            continue
        mesh = o.data
        h = hashlib.sha256()
        for attribute, count, width in ((mesh.vertices, len(mesh.vertices), 3),):
            values = np.empty(count * width, dtype=np.float32)
            attribute.foreach_get('co', values)
            h.update(values.tobytes())
        h.update(json.dumps([(tuple(p.vertices), p.material_index) for p in mesh.polygons]).encode())
        for uv in mesh.uv_layers:
            values = np.empty(len(uv.data) * 2, dtype=np.float32)
            uv.data.foreach_get('uv', values)
            h.update(values.tobytes())
        h.update(json.dumps([[(g.group, g.weight) for g in v.groups] for v in mesh.vertices]).encode())
        result['meshes'][o.name] = dict(data_sha256=h.hexdigest(), groups=[g.name for g in o.vertex_groups],
            materials=[m.name if m else None for m in mesh.materials], parent=o.parent.name if o.parent else None,
            parent_type=o.parent_type, parent_bone=o.parent_bone)
    for mat in bpy.data.materials:
        if mat.use_nodes:
            nodes = []
            for node in mat.node_tree.nodes:
                sockets = []
                for side in ('inputs', 'outputs'):
                    for socket in getattr(node, side):
                        if hasattr(socket, 'default_value'):
                            value = socket.default_value
                            try:
                                value = list(value)
                            except TypeError:
                                pass
                            sockets.append((side, socket.identifier, value))
                nodes.append((node.name, node.type, sockets, node.image.name if hasattr(node, 'image') and node.image else None))
            result['materials'][mat.name] = [nodes, [(l.from_node.name, l.from_socket.identifier,
                l.to_node.name, l.to_socket.identifier) for l in mat.node_tree.links]]
    for image in bpy.data.images:
        result['images'][image.name] = dict(size=list(image.size), filepath=image.filepath,
            packed_sha256=hashlib.sha256(image.packed_file.data).hexdigest() if image.packed_file else None)
    return json.loads(json.dumps(result))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--reference', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--method', choices=['plane', 'grip', 'axis', 'shoulder'], default='plane')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    reference = json.loads(a.reference.read_text())
    donor_spec = DONORS[reference['sha256']]
    assert reference['frames'] == donor_spec['frames'] and reference['action'] == donor_spec['action']
    assert sha(Path(reference['source'])) == reference['sha256']
    assert sha(SOURCE) == SOURCE_SHA
    a.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    frame(START)
    ready = pose(rig)
    limits = prior.limits(rig)
    assets = protected_signature(rig)
    world = {b.name: fit.world(rig, b).copy() for b in rig.pose.bones}
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH', 'COLLISION'):
                mod.show_viewport = mod.show_render = False
    for action in bpy.data.actions:
        action.use_fake_user = True
    rig.animation_data_clear()
    restore(rig, ready)
    guard = Guard(rig)
    guard.check()
    donor = [{n: Matrix(m) for n, m in r['bones'].items()} for r in reference['rows']]
    first = donor[0]
    parent = world[P + 'RightShoulder'].to_quaternion()
    ready_upper = parent.inverted() @ world[P + 'RightArm'].to_quaternion()
    source_arm = arm_space(first)
    source_flex = flex(first)
    native_flex = math.radians(native.observation(rig, guard.calibration)['signed_flex'])
    # Source extension reaches four degrees; this rig retains its existing five-degree floor.
    flex_scale = (native_flex - math.radians(5)) / (source_flex - math.radians(4))
    solver = None
    if a.method in ('grip', 'axis', 'shoulder'):
        sys.path.insert(0, str(HERE.parent / 'foot_attacks_r27'))
        from arm_target import ArmTarget
        solver = ArmTarget(rig, guard)
        if a.method == 'shoulder':
            sys.path.insert(0, str(HERE))
            from closest_arm import ClosestArmTarget
            solver = ClosestArmTarget(rig, guard)
        blade_points = fit.evaluated(bpy.data.objects[SWORD[0]])[0]
        guard_points = fit.evaluated(bpy.data.objects[SWORD[1]])[0]
        blade_axis = (sum(blade_points, Vector()) / len(blade_points) - sum(guard_points, Vector()) / len(guard_points)).normalized()
        native_axis = world[P+'RightHand'].to_quaternion().inverted() @ blade_axis
        if a.method == 'axis':
            sys.path.insert(0, str(HERE))
            from grip_axis_target import GripAxisTarget
            solver = GripAxisTarget(rig, guard, native_axis)
        source_axis = (Matrix(reference['rows'][0]['props'][donor_spec['weapon']]).to_3x3() @ Vector((0,0,1))).normalized()
        source_axis = first['hand_r'].to_quaternion().inverted() @ source_axis
        in_source = first['hand_r'].to_quaternion().inverted() @ world[P+'RightHand'].to_quaternion()
        grip_alignment = (in_source @ native_axis).rotation_difference(source_axis)
        arm_ratio = sum(solver.lengths) / sum(reference['bones'][n]['length'] for n in ('upperarm_r','lowerarm_r'))
        source_hand_local = first['spine_03'].inverted() @ first['hand_r'].translation
        native_hand_offset = world[P+'RightHand'].translation - world[P+'Spine2'].translation
    leg_ratio = sum(rig.data.bones[P + 'Right' + n].length for n in ('UpLeg', 'Leg')) / sum(
        reference['bones'][n]['length'] for n in ('thigh_r', 'calf_r'))
    gear = list(dict.fromkeys(SWORD + json.loads(scene['r9_shields'])['templar_heater']['objects'] +
        ['R6 shield | templar_heater | Handle', 'R6 shield | templar_heater | Strap']))
    sockets, mounts = {}, {}
    for name in gear:
        o = bpy.data.objects[name]
        o.hide_viewport = False
        o.hide_set(False)
        c = o.constraints[0]
        assert len(o.constraints) == 1 and c.type == 'CHILD_OF' and c.target == rig and c.influence == 1
        bone = 'RightHand' if name in SWORD else 'LeftHand'
        assert c.subtarget == P + bone
        sockets[name] = dict(name=c.name, bone=c.subtarget, inverse=[list(r) for r in c.inverse_matrix],
            basis=[list(r) for r in o.matrix_basis])
        mounts[name] = dict(bone=bone, matrix=[list(r) for r in world[P + bone].inverted() @ o.matrix_world])
        o.animation_data_clear()
    keyed, prop_keys, records, previous = {}, {n: {} for n in gear}, [], {}
    recovery_pose = None
    review_end = END+24 if a.method == 'shoulder' else END
    for f in np.r_[1., START-.5, np.arange(START, review_end + .001, .25), PAD]:
        f = float(f)
        restore(rig, ready)
        phase = 25 + max(0., min(1., (f - START) / (END - START))) * 48
        index = (phase - 25) * 4
        lo, hi = math.floor(index), min(len(donor) - 1, math.ceil(index))
        u = index - lo
        row = {n: Matrix.LocRotScale(donor[lo][n].translation.lerp(donor[hi][n].translation, u),
            donor[lo][n].to_quaternion().slerp(donor[hi][n].to_quaternion(), u), None) for n in first}
        if START < f < END:
            for n, source in BODY.items():
                delta = row[source].to_quaternion() @ first[source].to_quaternion().inverted()
                fit.set_rotation(rig, rig.pose.bones[P + n], delta @ world[P + n].to_quaternion())
            shift = (row['pelvis'].translation - first['pelvis'].translation) * leg_ratio
            rig.pose.bones[P + 'Hips'].location = Vector(ready[P + 'Hips']['location']) + pelvis_local_shift(rig, shift)
            fit.update()
            if a.method == 'plane':
                arm_delta = arm_space(row) @ source_arm.inverted()
                fit.set_rotation(rig, rig.pose.bones[P + 'RightArm'],
                    fit.world(rig, rig.pose.bones[P + 'RightShoulder']).to_quaternion() @ arm_delta @ ready_upper)
                rig.pose.bones[P + 'RightForeArm'].rotation_quaternion = Quaternion(ready[P + 'RightForeArm']['rotation']) @ Quaternion(
                    Vector((0, 0, -1)), (flex(row) - source_flex) * flex_scale)
            fit.update()
            left = rig.pose.bones[P + 'LeftArm']
            src_parent0, src_parent = first['clavicle_l'].to_quaternion(), row['clavicle_l'].to_quaternion()
            delta = (src_parent.inverted() @ row['upperarm_l'].to_quaternion()) @ (
                src_parent0.inverted() @ first['upperarm_l'].to_quaternion()).inverted()
            native_local = world[P + 'LeftShoulder'].to_quaternion().inverted() @ world[left.name].to_quaternion()
            fit.set_rotation(rig, left, fit.world(rig, left.parent).to_quaternion() @ delta @ native_local)
            for side, suffix in (('Right', 'r'), ('Left', 'l')):
                target = world[P + side + 'Foot'].translation + (row['foot_' + suffix].translation - first['foot_' + suffix].translation) * leg_ratio
                q = row['foot_' + suffix].to_quaternion() @ first['foot_' + suffix].to_quaternion().inverted() @ world[P + side + 'Foot'].to_quaternion()
                guide = world[P + side + 'Leg'].translation + shift + Vector((0, -.4, 0))
                leg_pose(rig, side, target, guide, q)
            if solver:
                envelope = smooth((phase-25)/8) * smooth((73-phase)/8)
                orientation = row['hand_r'].to_quaternion() @ Quaternion().slerp(grip_alignment, envelope) @ in_source
                source_delta = first['spine_03'].to_quaternion() @ (row['spine_03'].inverted() @ row['hand_r'].translation - source_hand_local)
                chest = fit.world(rig, rig.pose.bones[P+'Spine2'])
                turn = chest.to_quaternion() @ world[P+'Spine2'].to_quaternion().inverted()
                target = chest.translation + turn @ (native_hand_offset + source_delta*arm_ratio)
                if a.method in ('axis', 'shoulder'):
                    source_reach = (row['hand_r'].translation-row['upperarm_r'].translation)*arm_ratio
                    initial_reach = (first['hand_r'].translation-first['upperarm_r'].translation)*arm_ratio
                    offset = world[P+'RightHand'].translation-world[P+'RightArm'].translation-initial_reach
                    target = fit.position(rig, rig.pose.bones[P+'RightArm']) + source_reach + (1-envelope)*offset
                try:
                    arm_metric = solver.solve(target, orientation)
                except Exception as error:
                    dump(a.out/'rejected_arm.json',dict(frame=f,donor_frame=phase,error=str(error),pose=pose(rig)))
                    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'rejected_arm.blend'),compress=True)
                    raise
            if a.method == 'shoulder':
                recovery_pose = pose(rig)
        elif a.method == 'shoulder' and END <= f < review_end:
            from mathutils import Euler
            progress = smooth((f-(END-.25))/(review_end-(END-.25)))
            up = rig.pose.bones[P+'RightArm']
            fore = rig.pose.bones[P+'RightForeArm']
            up.rotation_quaternion = Quaternion(recovery_pose[up.name]['rotation']).slerp(Quaternion(ready[up.name]['rotation']),progress)
            qa = Quaternion(recovery_pose[fore.name]['rotation']).to_euler('XYZ')
            qb = Quaternion(ready[fore.name]['rotation']).to_euler('XYZ',qa)
            fore.rotation_quaternion = Euler(tuple(x+(y-x)*progress for x,y in zip(qa,qb)),'XYZ').to_quaternion()
            fit.update()
        try:
            metric = guard.check()
        except Exception as error:
            dump(a.out / 'rejected.json', dict(frame=f, donor_frame=phase, error=str(error), pose=pose(rig)))
            bpy.ops.wm.save_as_mainfile(filepath=str(a.out / 'rejected.blend'), compress=True)
            raise
        for name, values in sockets.items():
            obj = bpy.data.objects[name]
            obj.matrix_basis = Matrix(values['basis'])
            obj.rotation_mode = 'QUATERNION'
            for path, value in (('location', obj.location), ('rotation_quaternion', obj.rotation_quaternion), ('scale', obj.scale)):
                put(prop_keys[name], path, value, f)
        for b in rig.pose.bones:
            q = np.asarray(b.rotation_quaternion, dtype=np.float64)
            if b.name in previous and q @ previous[b.name] < 0:
                q = -q
            previous[b.name] = q.copy()
            for path, value in (('rotation_quaternion', q), ('location', b.location), ('scale', b.scale)):
                put(keyed, f'pose.bones["{b.name}"].' + path, value, f)
        records.append(dict(frame=f, donor_frame=phase-25+reference['frames'][0], anatomy=metric,
            arm=arm_metric if solver and START < f < END else None))
        if f % 20 == 0:
            print('R28 PORT', f, phase, flush=True)
    action = prior.ac.write_keys('Foot R28 | '+donor_spec['label']+' transfer and recovery', rig, keyed)
    for name, keys in prop_keys.items():
        prior.ac.write_keys('Foot R28 | original socket | ' + name, bpy.data.objects[name], keys)
    frame(START)
    assert prior.limits(rig) == limits
    assert protected_signature(rig) == assets
    scene.frame_start, scene.frame_end, scene.render.fps = START, review_end, FPS
    target = a.out / 'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    dump(a.out / 'build.json', dict(candidate=str(target), candidate_sha256=sha(target),
        source=str(SOURCE), source_sha256=SOURCE_SHA, action=action.name, start=START, end=review_end, donor_end=END, fps=FPS,
        source_pose=ready, ready_pose=ready, native_limits=limits, mounts=mounts, socket_constraints=sockets,
        protected_signature=assets, donor_reference=str(a.reference), donor_reference_sha256=sha(a.reference),
        donor_sha256=reference['sha256'], donor_spec=donor_spec, leg_ratio=leg_ratio, flex_scale=flex_scale, method=a.method, samples=records,
        author_status='PROPOSED body transfer, not approved',
        limitations=['Different rigs: donor65/target78. Relative donor anatomical arm-plane and body transfer, not direct action assignment.',
            'Native right grip/wrist and left forearm/grip remain original; four-degree source delivery fitted to native five-degree extension limit.',
            'Uniform 1.5x source duration, complete source preparation/delivery/recovery retained.',
            'Cloth excluded pending body motion review; no cloth bake, sprite export or install.']))
    print('R28 SAVED', sha(target), flush=True)


if __name__ == '__main__':
    main()

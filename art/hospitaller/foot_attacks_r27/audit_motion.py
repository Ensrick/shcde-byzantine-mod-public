"""Reopen the complete equipped action; do not infer motion from keyed endpoints."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard
sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_gate import complete_motion


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    build = json.loads(args.source.with_name('build.json').read_text())
    assert sha(args.source) == build['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    frame(build['start'])
    guard = Guard(rig)
    for name in guard.fixed:
        values = build['source_pose'][name]
        guard.fixed[name] = tuple(values['rotation']), tuple(values['location']), tuple(values['scale'])
    guard.locations = {name: tuple(values['location']) for name, values in build['source_pose'].items()}
    guard.origin = Vector(build['source_pose'][P + 'Hips']['location'])
    assert prior.limits(rig) == build['native_limits']
    body, helmet, board = [bpy.data.objects[name] for name in ('Foot R1 | body', 'Helmet', 'R9 board | templar_heater')]
    for obj in [body, helmet, board, *(bpy.data.objects[name] for name in SWORD)]:
        obj.hide_viewport = False
        obj.hide_set(False)
    region = prior.regions.selection
    soles = {side: region(body, [side + 'Foot', side + 'ToeBase'], .55)[2]
             for side in ('Right', 'Left')}
    sole_ids = {}
    for side in soles:
        groups = {group.index for group in body.vertex_groups if group.name in (P + side + 'Foot', P + side + 'ToeBase')}
        sole_ids[side] = [vertex.index for vertex in body.data.vertices
                         if sum(weight.weight for weight in vertex.groups if weight.group in groups) > .5]
        assert len(sole_ids[side]) > 20
    for name, expected in build['socket_constraints'].items():
        obj = bpy.data.objects[name]
        assert len(obj.constraints) == 1
        constraint = obj.constraints[0]
        assert constraint.type == 'CHILD_OF' and constraint.target == rig and constraint.influence == 1
        assert constraint.name == expected['name'] and constraint.subtarget == expected['bone']
        assert [list(row) for row in constraint.inverse_matrix] == expected['inverse']
    frame(build['start'])
    initial = {bone.name: np.array(fit.world(rig, bone)) for bone in rig.pose.bones}
    planted = {side: fit.position(rig, rig.pose.bones[P + side + 'Foot']).copy() for side in ('Right', 'Left')}
    initial_body_points = fit.evaluated(body)[0]
    reference_feet = {side: np.array([list(initial_body_points[index]) for index in ids])
                      for side, ids in sole_ids.items()}
    rows, failures, previous = [], [], None
    maximum_step = maximum_mount = maximum_ankle = 0.
    for phase in np.arange(build['start'], build['end'] + .001, .5):
        frame(float(phase))
        anatomy = guard.check()
        current = pose(rig)
        for name, values in current.items():
            if 'Hand' in name or name == P + 'LeftForeArm':
                assert values == build['source_pose'][name], ('Changed raw grip', phase, name)
        if previous is not None:
            changes = [math.degrees(Quaternion(values['rotation']).rotation_difference(
                       Quaternion(previous[name]['rotation'])).angle) for name, values in current.items()]
            maximum_step = max(maximum_step, max(min(value, 360 - value) for value in changes))
        previous = current
        for name, record in build['mounts'].items():
            actual = fit.world(rig, rig.pose.bones[P + record['bone']]).inverted() @ bpy.data.objects[name].matrix_world
            maximum_mount = max(maximum_mount, float(np.abs(np.array(actual) - record['matrix']).max()))
        for side in planted:
            maximum_ankle = max(maximum_ankle, (fit.position(rig, rig.pose.bones[P + side + 'Foot']) - planted[side]).length)
        surfaces = {name: fit.evaluated(obj) for name, obj in [('body', body), ('helmet', helmet), ('shield', board)]}
        glove = region(body, ['RightHand', 'RightHandThumb', 'RightHandIndex', 'RightHandMiddle', 'RightHandRing', 'RightHandPinky'], .35)
        torso = region(body, ['Spine'], .55)
        arms = {side: region(body, [side + 'ForeArm'], .55) for side in ('Right', 'Left')}
        assert glove[2]['vertices'] > 20 and torso[2]['vertices'] > 50
        assert all(value[2]['vertices'] > 20 for value in arms.values())
        metals = {}
        for name in SWORD:
            if name.endswith('Hild_low'):
                continue
            surface = fit.evaluated(bpy.data.objects[name])
            metals[name] = {role: len(fit.crossings(*surface, *target)) for role, target in surfaces.items()}
            metals[name]['glove'] = len(fit.crossings(*surface, *glove[:2]))
        row = dict(frame=float(phase), anatomy=anatomy, sword=metals,
                   shield_body=len(fit.crossings(*surfaces['shield'], *surfaces['body'])),
                   shield_helmet=len(fit.crossings(*surfaces['shield'], *surfaces['helmet'])),
                   forearm_torso={side: len(fit.crossings(*value[:2], *torso[:2])) for side, value in arms.items()})
        row['actual_feet'] = {}
        for side, ids in sole_ids.items():
            points = np.array([list(surfaces['body'][0][index]) for index in ids])
            row['actual_feet'][side] = dict(selected_vertices=len(ids), minimum_z=float(points[:, 2].min()),
                baseline_minimum_z=float(reference_feet[side][:, 2].min()),
                maximum_source_foot_surface_drift=float(np.linalg.norm(points - reference_feet[side], axis=1).max()))
        if row['shield_body'] or row['shield_helmet'] or any(row['forearm_torso'].values()) or any(
                value for metal in metals.values() for value in metal.values()):
            failures.append(row)
        rows.append(row)
        if phase % 10 == 0:
            print('R27 EQUIPPED MOTION', phase, len(failures), flush=True)
    endpoint = max(float(np.abs(np.array(fit.world(rig, bone)) - initial[bone.name]).max()) for bone in rig.pose.bones)
    original = compact_assets()
    deficits = [(category, name) for category, items in build['source_asset_hashes'].items() for name, value in items.items()
                if original.get(category, {}).get(name) != value]
    complete_clear = complete_motion(deficits, failures, maximum_step, maximum_mount, maximum_ankle, endpoint)
    result = dict(candidate_sha256=sha(args.source), status='PASS equipped motion' if complete_clear else 'FAIL equipped motion',
                  samples=len(rows), sample_step=.5, maximum_half_frame_degrees=maximum_step,
                  maximum_mount_matrix_error=maximum_mount, maximum_planted_ankle_error=maximum_ankle,
                  recovery_world_error=endpoint, original_asset_deficits=deficits, rows=rows, failures=failures,
                  selected_sole_regions=soles,
                  limitations=['Actual triangle intersections are not full solid containment or strap compression proof.',
                    'Right native anatomy guard; left forearm/grip fixed, not a universal left ROM profile.',
                    'Body-only candidate; no cloth, source-fidelity, appearance, game cadence or author acceptance.'])
    dump(args.out, result)
    assert complete_clear, (len(deficits), len(failures), maximum_step, maximum_mount, maximum_ankle, endpoint)
    print('R27 EQUIPPED MOTION PASS', len(rows), maximum_step, maximum_mount, endpoint, flush=True)


if __name__ == '__main__':
    main()

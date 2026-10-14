"""Measure the real rigid blade axis at both fitted hand sockets."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import *


def axis(points, hand):
    values = np.array([list(point) for point in points])
    _, _, basis = np.linalg.svd(values - values.mean(0), full_matrices=False)
    result = Vector(basis[0])
    if result.dot(Vector(values.mean(0)) - hand) < 0:
        result.negate()
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dense', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    donor = ART / 'reference_workflow/sources/kaykit_adventurers_1_0/Knight.glb'
    bpy.context.scene.render.fps = 30
    bpy.ops.import_scene.gltf(filepath=str(donor))
    rig = next(obj for obj in bpy.data.objects if obj.type == 'ARMATURE')
    action = bpy.data.actions['1H_Melee_Attack_Chop']
    prior.ac.play(rig, action)
    source_rows = []
    for phase in (np.arange(0., 32.001, .25) if args.dense else (0., 6., 12., 16., 18., 24., 32.)):
        frame(phase)
        hand = fit.world(rig, rig.pose.bones['hand.r'])
        direction = axis(fit.evaluated(bpy.data.objects['1H_Sword'])[0], hand.translation)
        slot = fit.world(rig, rig.pose.bones['handslot.r'])
        source_rows.append(dict(frame=phase, blade_axis=list(direction),
            hand_local_axis=list(hand.to_quaternion().inverted() @ direction), hand=[list(row) for row in hand],
            slot=[list(row) for row in slot], slot_local_axis=list(slot.to_quaternion().inverted() @ direction)))
    donor_gear = bpy.data.objects['1H_Sword']
    donor_binding = dict(parent=donor_gear.parent.name if donor_gear.parent else None,
        parent_type=donor_gear.parent_type, parent_bone=donor_gear.parent_bone,
        weighted_groups=sorted({donor_gear.vertex_groups[group.group].name for vertex in donor_gear.data.vertices
                               for group in vertex.groups if group.weight > 0}))
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    frame(121)
    rig = bpy.data.objects['Templar']
    hand = fit.world(rig, rig.pose.bones[P + 'RightHand'])
    points = fit.evaluated(bpy.data.objects[SWORD[0]])[0]
    guard_points = fit.evaluated(bpy.data.objects[SWORD[1]])[0]
    direction = (sum(points, Vector()) / len(points) - sum(guard_points, Vector()) / len(guard_points)).normalized()
    dump(args.out, dict(donor_sha256=sha(donor), candidate_sha256=sha(args.source), source=source_rows,
        source_binding=donor_binding, dense=args.dense,
        target=dict(blade_axis=list(direction), hand_local_axis=list(hand.to_quaternion().inverted() @ direction),
                    hand=[list(row) for row in hand]),
        boundary='Actual evaluated weapon meshes; PCA sign fixed toward the blade from its hand. Not a motion pass.'))
    print('R27 ACTUAL BLADE FRAMES', [row['blade_axis'] for row in source_rows], list(direction), flush=True)


if __name__ == '__main__':
    main()

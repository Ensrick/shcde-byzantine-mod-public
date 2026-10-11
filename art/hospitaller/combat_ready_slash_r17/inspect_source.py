"""Read-only original rig, source sockets and original donor observations."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_r17 import *


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True, exist_ok=False)
    scene, rig = open_source()
    guard = native.RestGuard(rig)
    baseline = guard.check()
    rest = pose(rig)
    selected = {n: dict(head=list(fit.position(rig, rig.pose.bones[P+n])),
        tail=list(fit.position(rig, rig.pose.bones[P+n], True)),
        world=[list(row) for row in fit.world(rig, rig.pose.bones[P+n])],
        local=rest[P+n]) for n in MAP}
    mounts = {name: [list(row) for row in
        (fit.world(rig, rig.pose.bones[P+'RightHand']).inverted()@bpy.data.objects[name].matrix_world)]
        for name in SWORD}
    assert sha(DONOR) == DONOR_SHA
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(DONOR))
    donor = next(o for o in set(bpy.data.objects)-before if o.type == 'ARMATURE')
    observations = {}
    for action in ('Sword_Idle', 'Sword_Attack'):
        prior.ac.play(donor, bpy.data.actions[action])
        rows = []
        for t in (0, 10, 15, 20, 26, 36, float(donor.animation_data.action.frame_range[1])):
            frame(t)
            rows.append(dict(frame=t, bones={n: dict(head=list(fit.position(donor, b)),
                tail=list(fit.position(donor, b, True)), world=[list(row) for row in fit.world(donor,b)])
                for n in MAP.values() for b in [donor.pose.bones[n]]}))
        observations[action] = rows
    dump(args.out/'inspection.json', dict(source=str(SOURCE), source_sha256=SOURCE_SHA,
        baseline_guard=baseline, rig_world=[list(row) for row in rig.matrix_world],
        rest_pose=rest, selected=selected, right_mounts=mounts, donor=observations,
        donor_world=[list(row) for row in donor.matrix_world]))
    print('SOURCE AND HUMAN DONOR OBSERVATIONS SAVED', baseline, flush=True)


if __name__ == '__main__':
    main()

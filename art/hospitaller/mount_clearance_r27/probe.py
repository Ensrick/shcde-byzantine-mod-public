"""Read-only local translation clearance screen, with rigid sheath angle fixed."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'mounted_posture_r14'))
import fit

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--frames', type=int, nargs='+', default=[1, 12, 24, 36, 42, 48, 54, 60, 72, 83, 89, 96, 101, 108, 120, 132, 144])
p.add_argument('--elbows', type=float, nargs='+', default=[0])
p.add_argument('--offsets', type=float, nargs='+', default=[0, .01, .02, .03, .04, .05, .06, .08, .10, .12])
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
carrier = bpy.data.objects['R21 | sheathed longsword carrier']
props = [carrier, *list(carrier.children)]
for o in scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
targets = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and o not in props]
rows = []
for frame in a.frames:
    scene.frame_set(frame)
    fit.update()
    hip = fit.world(rig, rig.pose.bones['mixamorig:Hips'])
    bases = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    shoulder = fit.position(rig, rig.pose.bones['mixamorig:LeftArm'])
    elbow = fit.position(rig, rig.pose.bones['mixamorig:LeftForeArm'])
    wrist = fit.position(rig, rig.pose.bones['mixamorig:LeftHand'])
    hand_q = fit.world(rig, rig.pose.bones['mixamorig:LeftHand']).to_quaternion()
    relative = hip.inverted() @ carrier.matrix_world
    inverse = carrier.matrix_world.inverted()
    local = [(o.name, np.array([list(inverse @ v) + [1] for v in fit.evaluated(o)[0]]), fit.evaluated(o)[1]) for o in props]
    surfaces = [(o.name, *fit.evaluated(o)) for o in targets]
    trees = [(n, BVHTree.FromPolygons(pp, ff, all_triangles=True), pp, ff) for n, pp, ff in surfaces]
    trials = []
    for arm_angle, offset_m in ((arm, off) for arm in a.elbows for off in a.offsets):
        for name, matrix in bases.items():
            rig.pose.bones[name].matrix_basis = matrix
        fit.update()
        if arm_angle:
            guide = shoulder + Quaternion((wrist - shoulder).normalized(), math.radians(arm_angle)) @ (elbow - shoulder)
            fit.limb(rig, 'Left', 'arm', wrist, guide, foot_q=hand_q)
        if len(a.elbows) > 1:
            surfaces = [(o.name, *fit.evaluated(o)) for o in targets]
            trees = [(n, BVHTree.FromPolygons(pp, ff, all_triangles=True), pp, ff) for n, pp, ff in surfaces]
        mount = relative.copy()
        mount.translation.x += offset_m / hip.to_scale().x
        transform = np.array(hip @ mount)
        hits = {}
        locations = {}
        min_z = 10
        for name, co, faces in local:
            points = [Vector(v) for v in (co @ transform.T)[:, :3]]
            min_z = min(min_z, min(v.z for v in points))
            tree = BVHTree.FromPolygons(points, faces, all_triangles=True)
            for other, other_tree, pp, ff in trees:
                if not tree.overlap(other_tree):
                    continue
                pairs = fit.crossings(points, faces, pp, ff)
                if pairs:
                    key = name + ' / ' + other
                    hits[key] = len(pairs)
                    i, j = pairs[0]
                    locations[key] = list(sum((pp[k] for k in ff[j]), Vector()) / 3)
        trials.append(dict(elbow_degrees=arm_angle, outward_m=offset_m, contacts=hits, locations=locations, min_z=min_z))
    row = dict(frame=frame, trials=trials)
    rows.append(row)
    print('PHASE', frame, [(t['outward_m'], sum(t['contacts'].values())) for t in trials], flush=True)
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(dict(source_sha256=hashlib.sha256(a.scene.read_bytes()).hexdigest(), phases=rows), indent=2))

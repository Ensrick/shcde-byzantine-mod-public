"""Bounded pivot diagnostic; endpoints retain the exact standing orientation."""
import argparse
import itertools
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'mounted_posture_r14'))
import fit

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--fixed-arm', action='store_true')
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
for o in bpy.context.scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
body = bpy.data.objects['R21 | transfer body and dependent drape']
carrier = bpy.data.objects['R21 | sheathed longsword carrier']
props = [carrier, *list(carrier.children)]
targets = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and o not in props]
scene.frame_set(1)
fit.update()
hip = fit.world(rig, rig.pose.bones['mixamorig:Hips'])
relative = hip.inverted() @ carrier.matrix_world
mouth = Vector((0, 0, max(v.co.z for v in carrier.data.vertices)))
pivot = relative @ mouth
inverse = carrier.matrix_world.inverted()
local = [(o.name, np.array([list(inverse @ v) + [1] for v in fit.evaluated(o)[0]]), fit.evaluated(o)[1]) for o in props]
rows = []
phase_candidates = []
for frame in (1, 8, 12, 16, 20, 24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 83, 89, 96, 101, 108, 114, 120, 126, 132, 138, 144):
    scene.frame_set(frame)
    fit.update()
    bases = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    source_forearm = fit.world(rig, rig.pose.bones['mixamorig:LeftForeArm']).copy()
    upper = rig.pose.bones['mixamorig:LeftArm']
    shoulder = fit.position(rig, upper)
    elbow = fit.position(rig, rig.pose.bones['mixamorig:LeftForeArm'])
    hand = rig.pose.bones['mixamorig:LeftHand']
    wrist = fit.position(rig, hand)
    hand_q = fit.world(rig, hand).to_quaternion()
    axis = (wrist - shoulder).normalized()
    hip = fit.world(rig, rig.pose.bones['mixamorig:Hips'])
    stable = [(o.name, *fit.evaluated(o)) for o in targets if o != body]
    best = None
    phase = []
    rotations = [(0, 0)] if frame in (1, 144) else list(itertools.product((-20, -10, 0, 10, 20, 30, 40), (0, 10, 20, 30, 40)))
    arm_angles = (0,) if frame in (1, 101, 144) or a.fixed_arm else (-30, -15, 0, 15, 30)
    for arm_angle in arm_angles:
        for name, matrix in bases.items():
            rig.pose.bones[name].matrix_basis = matrix
        fit.update()
        guide = shoulder + Quaternion(axis, math.radians(arm_angle)) @ (elbow - shoulder)
        limb = None if a.fixed_arm else fit.limb(rig, 'Left', 'arm', wrist, guide, foot_q=hand_q)
        delta = fit.world(rig, rig.pose.bones['mixamorig:LeftForeArm']) @ source_forearm.inverted()
        # The source forearm was recorded before any pole option; stored boards
        # stay on the horse, held straps move with the actual corrected forearm.
        surfaces = [(name, [delta @ v for v in pp] if frame > 101 and name.startswith('R21 transfer | ') and 'lance' not in name.lower() and 'pennon' not in name.lower() else pp, ff)
                    for name, pp, ff in stable] + [(body.name, *fit.evaluated(body))]
        trees = [(name, BVHTree.FromPolygons(pp, ff, all_triangles=True), pp, ff) for name, pp, ff in surfaces]
        for pitch, outward in rotations:
            swing = Matrix.Rotation(math.radians(outward), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X')
            mount = Matrix.Translation(pivot) @ swing @ Matrix.Translation(-pivot) @ relative
            transform = np.array(hip @ mount)
            hits = {}
            minimum_z = 10
            for name, coords, faces in local:
                points = [Vector(v) for v in (coords @ transform.T)[:, :3]]
                minimum_z = min(minimum_z, min(v.z for v in points))
                tree = BVHTree.FromPolygons(points, faces, all_triangles=True)
                for other, target, pp, ff in trees:
                    if tree.overlap(target):
                        contacts = fit.crossings(points, faces, pp, ff)
                        if contacts:
                            hits[name + ' / ' + other] = len(contacts)
            score = (minimum_z < .005, sum(hits.values()), pitch * pitch + outward * outward + arm_angle * arm_angle * .2)
            if best is None or score < best['score']:
                best = dict(frame=frame, pitch=pitch, outward=outward, elbow_pole=arm_angle,
                            contacts=hits, min_z=minimum_z, score=score, limb=limb)
            phase.append(dict(frame=frame, pitch=pitch, outward=outward, elbow_pole=arm_angle,
                              contacts=hits, min_z=minimum_z, score=score))
    rows.append(best)
    phase_candidates.append(phase)
    print('PIVOT', json.dumps(best), flush=True)
costs = []
parents = []
for i, phase in enumerate(phase_candidates):
    layer = []
    parent = []
    for candidate in phase:
        local_cost = (1e9 if candidate['min_z'] < .005 else 0) + 1e7 * sum(candidate['contacts'].values()) + .01 * (candidate['pitch'] ** 2 + candidate['outward'] ** 2)
        if i == 0:
            layer.append(local_cost)
            parent.append(None)
        else:
            values = [costs[-1][j] + ((candidate['pitch'] - previous['pitch']) ** 2
                                     + (candidate['outward'] - previous['outward']) ** 2
                                     + (candidate['elbow_pole'] - previous['elbow_pole']) ** 2) / (candidate['frame'] - previous['frame'])
                      for j, previous in enumerate(phase_candidates[i - 1])]
            index = min(range(len(values)), key=values.__getitem__)
            layer.append(local_cost + values[index])
            parent.append(index)
    costs.append(layer)
    parents.append(parent)
index = min(range(len(costs[-1])), key=costs[-1].__getitem__)
path = []
for i in range(len(phase_candidates) - 1, -1, -1):
    path.append(phase_candidates[i][index])
    index = parents[i][index]
path.reverse()
a.out.write_text(json.dumps(dict(local_best=rows, continuous_path=path, grid=phase_candidates), indent=2))
print('PATH', json.dumps(path), flush=True)

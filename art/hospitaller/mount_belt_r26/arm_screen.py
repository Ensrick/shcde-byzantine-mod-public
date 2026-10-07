"""Test bounded elbow-pole clearance while preserving the actual palm transform."""
import argparse
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
from mathutils import Quaternion
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'mounted_posture_r14'))
import fit

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
for o in bpy.context.scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
rig = bpy.data.objects['Templar']
body = bpy.data.objects['R21 | transfer body and dependent drape']
props = [bpy.data.objects['R21 | sheathed ' + name] for name in
         ('SwordGrip_low', 'SwordPommel_low', 'SwordGuard_low')]
rows = []
for frame in (1, 24, 48, 72, 83, 96, 108, 120, 132, 144):
    bpy.context.scene.frame_set(frame)
    fit.update()
    bases = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    upper = rig.pose.bones['mixamorig:LeftArm']
    elbow = fit.position(rig, rig.pose.bones['mixamorig:LeftForeArm'])
    shoulder = fit.position(rig, upper)
    hand = rig.pose.bones['mixamorig:LeftHand']
    target = fit.position(rig, hand)
    q = fit.world(rig, hand).to_quaternion()
    axis = (target - shoulder).normalized()
    surfaces = [fit.evaluated(o) for o in props]
    tests = []
    for degrees in (-45, -30, -15, 0, 15, 30, 45):
        for name, matrix in bases.items():
            rig.pose.bones[name].matrix_basis = matrix
        fit.update()
        guide = shoulder + Quaternion(axis, math.radians(degrees)) @ (elbow - shoulder)
        observation = fit.limb(rig, 'Left', 'arm', target, guide, foot_q=q)
        bp, bf = fit.evaluated(body)
        hits = [len(fit.crossings(pp, pf, bp, bf)) for pp, pf in surfaces]
        tests.append(dict(degrees=degrees, contacts=hits, limb=observation))
    rows.append(dict(frame=frame, tests=tests))
    print('ARM', frame, [(t['degrees'], t['contacts']) for t in tests], flush=True)
a.out.write_text(json.dumps(rows, indent=2))

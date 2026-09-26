"""Check saved lineup rigs, full-body motion, and lamellar skinning."""
import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from outfit_common import UNITS, gk

roots = [o for o in bpy.data.objects if o.get('sol_unit')]
assert len(roots) == len(UNITS)
found = {}
for root in roots:
    unit = root['sol_unit']
    rig = next(o for o in root.children_recursive if o.type == 'ARMATURE')
    assert rig.animation_data and rig.animation_data.action
    assert max(abs(x - 1.0) for x in (*root.scale, *rig.scale)) < 1e-5
    coat = next((o for o in root.children_recursive
                 if o.type == 'MESH' and o.name.startswith('Sol_Lamellar_Coat')), None)
    if unit in ('Vanguard', 'Cataphract', 'Varangian', 'Fire_Siphoner'):
        assert coat is not None
        influence, error = gk.influence_stats(coat)
        assert influence <= 4 and error < 1e-5
    else:
        influence, error = 0, 0
    found[unit] = {'rig': rig, 'influences_max': influence, 'weight_error_max': error}
assert set(found) == set(UNITS)

names = [p.name for p in found['Hoplite']['rig'].pose.bones
         if not p.name.startswith(('thumb_', 'index_', 'middle_', 'ring_', 'pinky_'))]
angles = {unit: {n: [] for n in names} for unit in UNITS}
for f in range(61):
    bpy.context.scene.frame_set(f)
    for unit in UNITS:
        rig = found[unit]['rig']
        for n in names:
            angles[unit][n].append(rig.pose.bones[n].rotation_quaternion.copy())

report = {}
for unit in UNITS:
    a = angles[unit]
    active = sum(max(math.degrees(q.rotation_difference(a[n][0]).angle) for q in a[n]) > 0.25
                 for n in names)
    max_step = max(math.degrees(q.rotation_difference(p).angle)
                   for n in names for p, q in zip(a[n], a[n][1:]))
    seam = max(math.degrees(a[n][-1].rotation_difference(a[n][0]).angle) for n in names)
    assert active >= 12 and max_step < 15 and seam < 12, (unit, active, max_step, seam)
    report[unit] = {'active_body_bones': active,
                    'max_step_deg': round(max_step, 3), 'loop_seam_deg': round(seam, 3),
                    'weight_influences_max': found[unit]['influences_max'],
                    'weight_sum_error_max': found[unit]['weight_error_max']}
print('VALIDATION', json.dumps(report, sort_keys=True))

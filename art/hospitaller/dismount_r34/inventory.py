"""Read-only current source inventory before reversing any animation channels."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
assert not a.out.exists()
assert hashlib.sha256(a.scene.read_bytes()).hexdigest() == 'a156275612588e9cbfc9fae68f7bca513c897df565ec240e9acce44cc89b2fcf'
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
owners = [*bpy.data.objects, *bpy.data.shape_keys]
actions = {}
drivers = []
nla = []
for owner in owners:
    ad = owner.animation_data
    if ad is None:
        continue
    if ad.nla_tracks:
        nla.append(owner.name)
    for fc in ad.drivers:
        drivers.append(dict(owner=owner.name, path=fc.data_path, expression=fc.driver.expression))
    if ad.action:
        actions.setdefault(ad.action.name, dict(owners=[], action=ad.action))['owners'].append(owner.name)
rows = []
for name, row in actions.items():
    curves = [fc for layer in row['action'].layers for strip in layer.strips
              for bag in strip.channelbags for fc in bag.fcurves]
    rows.append(dict(name=name, owners=row['owners'], curves=len(curves),
        interpolations=sorted({k.interpolation for fc in curves for k in fc.keyframe_points}),
        modifiers=sorted({m.type for fc in curves for m in fc.modifiers}),
        key_bounds=[min(k.co.x for fc in curves for k in fc.keyframe_points),
                    max(k.co.x for fc in curves for k in fc.keyframe_points)] if curves else None))
report = dict(source_sha256=hashlib.sha256(a.scene.read_bytes()).hexdigest(),
              actions=rows, nla_owners=nla, drivers=drivers,
              actual_contacts=[o.name for o in bpy.data.collections['R33 isolated contacts mantle_bound'].objects])
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(report, indent=2) + '\n')
print('R34_INVENTORY', len(rows), 'actions;', len(nla), 'NLA owners;', len(drivers), 'drivers', flush=True)
print('R34_ACTION_TYPES', sorted({v for r in rows for v in r['interpolations']}),
      'modifiers', sorted({v for r in rows for v in r['modifiers']}), flush=True)

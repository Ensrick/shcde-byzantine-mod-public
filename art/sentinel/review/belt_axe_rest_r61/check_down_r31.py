"""R61 belt axe on the approved down shot. R58-R61 checked the down shot as R52's sweep did,
`Sentinel_Downward_Bow_R30` (superseded); the approved down shot is `Sentinel_Direct_Down_Bow_R31`,
which is not in the R48 baseline scene. Its action is appended in RAM from the approved R31 scene
(hash-checked) and checked by the same rule as check.json (16 samples, skirt/leg lean, contacts),
written to check_down_r31.json.

  blender -b -t 2 --python-exit-code 1 --python check_down_r31.py
"""
import importlib.util, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r61m', HERE / 'r61.py')
r61 = importlib.util.module_from_spec(sp)
sp.loader.exec_module(r61)
r60 = r61.r60
r59, r58, belt = r60.r59, r60.r58, r60.belt
import bpy
import hashlib
ACTION = 'Sentinel_Direct_Down_Bow_R31'
SOURCE = HERE.parent / 'direct_down_r31/Sentinel_Direct_Down_Bow_R31.blend'
SOURCE_SHA = '357fddab2c5cf0f98d299e08531268f61a39f838a8ce9614f255dd78a6a183e0'   # CURRENT_REVIEW approved R31 down
r60.use_r60()
r59.use_r59()
sen = belt.setup()
if ACTION not in bpy.data.actions:
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_SHA, 'R31 down scene changed'
    with bpy.data.libraries.load(str(SOURCE), link=False) as (src, dst):
        dst.actions = [ACTION]
assert ACTION in bpy.data.actions, ACTION + ' missing'
sen.tt.rotation_euler.z = 0
objs = belt.targets(sen)
holder, fit = r58.holder_for(sen)
r59.lowered_loop()
rows = []
for j in range(16):
    t = j / 15
    belt.play(sen, ACTION, t)
    w, _ = holder.world()
    rel, before, after, deg = r58.hook_swing(sen, w, objs)
    rows.append({'t': round(t, 4), 'lean_deg': deg, 'legs_hard_skirt_rigid': before, 'contacts': r58.contacts_at(sen, w @ rel, objs)})
    print('R61 DOWN31', rows[-1], flush=True)
(HERE / 'check_down_r31.json').write_text(json.dumps({'action': ACTION, 'source_sha256': SOURCE_SHA, 'rows': rows,
                                                      'coverage': '16 samples; same lean rule and contact sets as check.json'},
                                                     indent=2) + '\n', encoding='utf-8', newline='\n')

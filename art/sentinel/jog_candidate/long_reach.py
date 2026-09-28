"""Read-only leg-reach and foot-path measures for a longer Sentinel jog."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core_common as c

ctx = c.b1.Ctx()
c.ac.play(c.RIG, c.bpy.data.actions['Sentinel_Run'])
rows = []
for f in range(1, 33):
    c.bpy.context.scene.frame_set(f)
    mw = c.RIG.matrix_world
    hips = {s: mw @ c.RIG.pose.bones[f'thigh_{s}'].head for s in 'lr'}
    ankles = {s: mw @ c.RIG.pose.bones[f'foot_{s}'].head for s in 'lr'}
    if f == 1:
        for s in 'lr':
            t, k, a = (c.RIG.pose.bones[n].head for n in (f'thigh_{s}', f'calf_{s}', f'foot_{s}'))
            print('LEG', s, round((k-t).length, 3), round((a-k).length, 3))
    rows.append((f, *(round(1000*(c.b1.sole_min(ctx,s)-c.b1.GROUND_Z),1) for s in 'lr'),
                 *(round(ankles[s].y - hips[s].y, 3) for s in 'lr')))
for row in rows: print('FRAME', *row)

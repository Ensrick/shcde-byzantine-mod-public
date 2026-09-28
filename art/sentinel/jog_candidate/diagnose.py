"""Read-only foot-contact trace for the Sentinel walk and run actions."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core_common as c

ctx = c.b1.Ctx()
for state in ('Walk', 'Run'):
    c.ac.play(c.RIG, c.bpy.data.actions['Sentinel_' + state])
    print('STATE', state)
    for i in range(1, 33):
        c.bpy.context.scene.frame_set(i)
        soles = [1000 * (c.b1.sole_min(ctx, side) - c.b1.GROUND_Z) for side in 'lr']
        pelvis = c.RIG.matrix_world @ c.RIG.pose.bones['pelvis'].head
        print(i, *(round(v, 1) for v in soles), round(pelvis.z, 3))

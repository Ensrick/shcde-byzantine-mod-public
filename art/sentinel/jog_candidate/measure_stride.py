"""Read-only contact-speed trace for a Sentinel jog candidate Blender file."""
import statistics
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core_common as c

ctx = c.b1.Ctx()
c.ac.play(c.RIG, c.bpy.data.actions['Sentinel_Run'])
rows = []
for frame in range(1, 33):
    c.bpy.context.scene.frame_set(frame)
    feet = {}
    for side in 'lr':
        sole = 1000 * (c.b1.sole_min(ctx, side) - c.b1.GROUND_Z)
        ankle = c.RIG.matrix_world @ c.RIG.pose.bones[f'foot_{side}'].head
        feet[side] = {'sole_mm': round(sole, 1), 'y': ankle.y}
    rows.append(feet)
velocities = []
for i, row in enumerate(rows):
    side = min('lr', key=lambda s: row[s]['sole_mm'])
    nxt = rows[(i+1) % 32]
    if row[side]['sole_mm'] < 10 and nxt[side]['sole_mm'] < 10:
        velocities.append(nxt[side]['y'] - row[side]['y'])
    print(i+1, side, round(row['l']['sole_mm'],1), round(row['r']['sole_mm'],1),
          round(row['l']['y'],3), round(row['r']['y'],3))
print('CONTACT_SPEED', len(velocities), round(statistics.median(velocities),4) if velocities else None,
      round(min(velocities),4) if velocities else None,
      round(max(velocities),4) if velocities else None)

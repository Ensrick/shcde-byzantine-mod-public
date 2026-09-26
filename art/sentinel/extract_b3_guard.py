"""Sample B3 draw-1 in memory, leaving the cavalry agent's files untouched."""
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'b3'))
import build_shot as b3

sen = b3.Sentinel()
phases = b3.shot_phases('level')
poses = [sen.body_pose(spec, pitch)[0] for _block, _phase, spec, pitch in phases]
prm = json.loads((HERE / 'b3' / 'data' / 'shot.json').read_text('utf8'))['heights']['level']['checks']['grip']
bows, _draw_points, _reports = sen.solve_arms(phases, poses, prm)
sen.apply(poses[0])
rig = sen.rig
rot = {name: list(pb.rotation_quaternion) for name, pb in rig.pose.bones.items()}
loc = {name: list(pb.location) for name, pb in rig.pose.bones.items() if name in ('root', 'pelvis')}
bow = sen.H @ bows[0] @ b3.SOL_BOW
out = {'description': 'B3 Sentinel level shot, draw phase 1; sampled in memory',
       'rotation_quaternion': rot, 'location': loc,
       'bow_matrix_world': [list(row) for row in bow],
       'grip': prm}
path = HERE / 'b3_guard.json'
if path.exists():
    n = 1
    while path.with_name(path.name + f'.bak.v{n}').exists(): n += 1
    path.rename(path.with_name(path.name + f'.bak.v{n}'))
path.write_text(json.dumps(out, indent=2), encoding='utf8')
print('B3_GUARD', path, 'bow', list(bow.translation), 'bones', len(rot))

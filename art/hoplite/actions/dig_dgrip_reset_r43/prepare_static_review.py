"""Pin the saved diagnostic and true neutral-root anatomical cameras."""
import hashlib
import json
import re
from pathlib import Path

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p, value):
    p.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')

scene = H / 'out/fresh_end_grip_u.blend'
checks = H / 'out/saved_u_pose_checks.json'
c = json.loads(checks.read_text())
assert c['passed'] and c['sha256'] == sha(scene)
assert not c['equipped_geometry_passed']
directions = H / 'out/directions_u.json'
save(directions, {
    'schema': 'hoplite_r43_neutral_root_cameras/1',
    'source_scene_sha256': sha(scene),
    'basis': 'Saved hip heads left-minus-right is +X; forward is -Y. Native orthographic profiles.',
    'camera_heading_basis': 'Native neutral root: hip lateral +X, facing -Y; fixed cardinal orthographic cameras',
    'camera_directions': {'front': [0,-1,0], 'back': [0,1,0], 'left': [1,0,0], 'right': [-1,0,0]},
})
save(H / 'static_review.json', {
    'schema': 'hoplite_r43_static_diagnostic/1',
    'status': 'UNAPPROVED_POSE_DIAGNOSTIC_CONTACTS_OPEN',
    'motion_scope': 'checkpoint', 'fps': 60, 'duration': 0,
    'phase_times': {'start': 0},
    'static_validation_receipt': {'path': checks.relative_to(ROOT).as_posix(), 'sha256': sha(checks)},
    'limitations': ['Costume intersections open', 'Actual fingers on new tool not verified', 'No animation or game promotion'],
})
renderer = H / 'render_static.py'
s = renderer.read_text()
s = s.replace("DIRECTION_RECEIPT = HOP / 'review/dig_reset_r34/author_four_directions_r1/full_equipped/direction_receipt.json'", "DIRECTION_RECEIPT = H / 'out/directions_u.json'")
s = re.sub(r"DIRECTION_SHA = '[0-9a-f]+'", "DIRECTION_SHA = '" + sha(directions) + "'", s)
renderer.write_text(s, encoding='utf-8')
print('Pinned static diagnostic; costume and grasp checks remain open.')

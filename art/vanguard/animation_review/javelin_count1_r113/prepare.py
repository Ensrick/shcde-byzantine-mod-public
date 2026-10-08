"""Create scoped R113 recipes from the checked R112 visibility-only operation."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'javelin_count2_r112'
for name in ('build.py', 'verify.py', 'render.py', 'compose.py'):
    text = (SOURCE / name).read_text()
    text = text.replace('R112', 'R113').replace('r112', 'r113')
    text = text.replace('two-javelin', 'last-javelin').replace('javelin2', 'javelin1')
    if name == 'build.py':
        text = text.replace('javelin_arm_plane_r111', 'javelin_count2_r112')
        text = text.replace('Vanguard_Javelin_Left_C', 'Vanguard_Javelin_Left_B')
        text = text.replace('Hidden_Spare_C', 'Hidden_Spare_B').replace('spare C', 'spare B')
        text = text.replace('vanguard-javelin-count2-r113/final', 'vanguard-javelin-count1-r113')
    if name == 'verify.py':
        text = text.replace('Spare C uses', 'Spare B uses').replace('spare C hidden', 'spare B hidden')
    if name == 'render.py':
        text = text.replace('javelin_arm_plane_r111', 'javelin_count2_r112')
    dest = HERE / name
    assert not dest.exists(), dest
    dest.write_text(text)

approve = '''"""Record exact author approval for the displayed R112 two-javelin throw."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
AR = HERE.parent
m = json.loads((HERE / 'manifest.json').read_text())
assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest() == m['sha256']
receipt = {
    'state': '3D-APPROVED', 'date': '2026-10-07',
    'author_quote': 'Ok good, next', 'scene': m['scene'], 'sha256': m['sha256'],
    'review_commit': '4c0937c1',
    'scope': 'Displayed complete R112 two-javelin throw, front-quarter and throwing-arm side. Exact approved R111 motion with spare C hidden. No export, installation, native ammo handoff or game acceptance.'
}
(HERE / 'approval.json').write_text(json.dumps(receipt, indent=2) + '\\n')
p = AR / 'CURRENT_REVIEW.json'
d = json.loads(p.read_text())
item = d['javelin_count2_throw_r112']
assert item['sha256'] == receipt['sha256']
item.update(status='3D-APPROVED two-javelin throw; no export/install', author_review=receipt['author_quote'], approval='javelin_count2_r112/approval.json')
p.write_text(json.dumps(d, indent=2) + '\\n')
p = AR.parent / 'APPROVALS.md'
s = p.read_text()
old = next(r for r in s.splitlines() if r.startswith('| Two-javelin throw derivative (R112) |'))
new = '| Two-javelin throw derivative (R112) | 3D-APPROVED | animation_review/javelin_count2_r112/approval.json; exact saved scene/hash, review commit 4c0937c1 | Author: "Ok good, next" (2026-10-07), after complete two-view clips | Source R111 motion unchanged; spare C hidden. Native count/release mapping, export and game QA remain open. |'
p.write_text(s.replace(old, new, 1))
print('R112 exact source approval recorded; no native/game acceptance.')
'''
p = SOURCE / 'approve.py'
assert not p.exists()
p.write_text(approve)

repo = HERE.parents[3]
marker = b'Vanguard last-javelin throw R113 and R112 author approval'
p = repo / 'WORK_LOG.md'
raw = p.read_bytes()
assert marker not in raw
row = b'| 2026-10-07 | Sol (Codex, Vanguard chat) | Vanguard last-javelin throw R113 and R112 author approval | art/vanguard/animation_review/javelin_count1_r113/, own approval/checklist rows and U-VAN-02 evidence | ACTIVE: preserve approved R112; hide spare B only, complete checks and material review before author preview |'
p.write_bytes(raw.rstrip() + b'\n' + row + b'\n')
print('R113 visibility-only recipes and row-owned claim prepared.')

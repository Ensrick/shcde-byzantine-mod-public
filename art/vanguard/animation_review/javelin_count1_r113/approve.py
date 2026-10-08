"""Record exact author approval for the displayed R113 last-javelin throw."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
AR = HERE.parent
m = json.loads((HERE / 'manifest.json').read_text())
assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest() == m['sha256']
receipt = {
    'state': '3D-APPROVED', 'date': '2026-10-07',
    'author_quote': 'Good! Next?', 'scene': m['scene'], 'sha256': m['sha256'],
    'review_commit': '146c8c6e',
    'scope': 'Displayed complete R113 last-javelin throw, front-quarter and throwing-arm side. Exact approved R111 motion with both spare B and C hidden. No export, installation, native ammo handoff or game acceptance.'
}
(HERE / 'approval.json').write_text(json.dumps(receipt, indent=2) + '\n')
p = AR / 'CURRENT_REVIEW.json'
d = json.loads(p.read_text())
item = d['javelin_count1_throw_r113']
assert item['sha256'] == receipt['sha256']
item.update(status='3D-APPROVED last-javelin throw; no export/install', author_review=receipt['author_quote'], approval='javelin_count1_r113/approval.json')
p.write_text(json.dumps(d, indent=2) + '\n')
p = AR.parent / 'APPROVALS.md'
s = p.read_text()
old = next(r for r in s.splitlines() if r.startswith('| Last-javelin throw derivative (R113) |'))
new = '| Last-javelin throw derivative (R113) | 3D-APPROVED | animation_review/javelin_count1_r113/approval.json; exact saved scene/hash, review commit 146c8c6e | Author: "Good! Next?" (2026-10-07), after complete two-view clips | Source R111 motion unchanged; both spare B and C hidden. Native count/release mapping, export and game QA remain open. |'
p.write_text(s.replace(old, new, 1))
print('R113 exact source approval recorded; no native/game acceptance.')

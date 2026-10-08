"""Record the author's exact R111 visual verdict without approving export or game QA."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
AR = HERE.parent
manifest = json.loads((HERE / 'manifest.json').read_text())
assert hashlib.sha256(Path(manifest['scene']).read_bytes()).hexdigest() == manifest['sha256']
approval = {
    'state': '3D-APPROVED',
    'date': '2026-10-07',
    'author_quote': "Excellent! What's next?",
    'scene': manifest['scene'],
    'sha256': manifest['sha256'],
    'review_commit': '434436a9',
    'scope': 'Displayed R111 full javelin throw with revised right arm, wider step and quicker recovery. Native migration, reduced-count kits, export, installation and in-game acceptance remain pending.'
}
(HERE / 'approval.json').write_text(json.dumps(approval, indent=2) + '\n')
p = AR / 'CURRENT_REVIEW.json'
d = json.loads(p.read_text())
item = d['javelin_arm_plane_r111']
assert item['sha256'] == approval['sha256']
item.update(status='3D-APPROVED complete R111 javelin throw; no export/install', author_review=approval['author_quote'], approval='javelin_arm_plane_r111/approval.json')
p.write_text(json.dumps(d, indent=2) + '\n')
p = AR.parent / 'APPROVALS.md'
s = p.read_text()
old = next(r for r in s.splitlines() if r.startswith('| Revised arm-plane javelin throw (R111) |'))
new = '| Revised arm-plane javelin throw (R111) | 3D-APPROVED | animation_review/javelin_arm_plane_r111/approval.json; exact scene/hash and review commit 434436a9 | Author: "Excellent! What\'s next?" (2026-10-07), after complete front-quarter and throwing-side clips | Reduced-count coverage, native migration/release mapping, export and game QA remain open. Original rejection history and numerical/media receipts preserved. |'
p.write_text(s.replace(old, new, 1))
p = AR / 'GAME_STATE_CHECKLIST.md'
s = p.read_text()
old = next(r for r in s.splitlines() if r.startswith('| Javelin throw |'))
new = '| Javelin throw | 1496–1751; release phase20 | R109/R110 full motion rejected; R111 complete throwing-arm correction 3D-approved 2026-10-07 | Native phase/release mapping, reduced-count kit export and game QA remain open |'
p.write_text(s.replace(old, new, 1))
p = REPO / 'PROJECT_WORK_ITEMS.json'
d = json.loads(p.read_text())
item = next(i for parent in d['deliverables'] if parent['id'] == 'U-VAN' for i in parent['items'] if i['id'] == 'U-VAN-02')
assert item['status'] == 'open'
item['evidence'] = 'R105 grip/relaxed idle, R108 attentive idle and complete R111 revised throw 3D-approved. R107 ranged-combat only; rejected R109/R110 preserved. Corrected carry composites and reduced-count coverage/native export remain open; no current throw install or game acceptance.'
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
print('R111 author approval recorded; U-VAN-02 remains open for carry/count/native coverage.')

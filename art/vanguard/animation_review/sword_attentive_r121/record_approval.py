"""Bind the author's R121 approval to the reviewed scene and displayed media."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
AR = HERE.parent
REPO = HERE.parents[3]
read = lambda p: json.loads(p.read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def write(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

m = read(HERE / 'manifest.json')
media = read(HERE / 'media_review.json')
assert sha(m['scene']) == m['sha256'] == media['sha256']
for view in media['views'].values():
    for item in view:
        assert sha(item['path']) == item['sha256']
approval = {
    'state': '3D-APPROVED', 'date': '2026-10-08',
    'author_quote': 'This one is approved',
    'scene': m['scene'], 'sha256': m['sha256'],
    'review_commit': '6fb082fd',
    'displayed_media': [v[0] for v in media['views'].values()],
    'scope': 'Complete R121 no-javelin attentive sword/shield idle shown from front, sword side and rear. Native mapping/export, installation and in-game acceptance remain open.'
}
write(HERE / 'approval.json', approval)
status = '3D-APPROVED complete attentive sword/shield idle; author 2026-10-08: This one is approved; no native export/install.'
m.update(status=status, author_review='approved', approval='approval.json')
write(HERE / 'manifest.json', m)
media.update(state='3D-APPROVED', author_review='approved', approval='approval.json')
write(HERE / 'media_review.json', media)
p = AR / 'CURRENT_REVIEW.json'
d = read(p)
d['sword_attentive_r121'].update(status=status, author_review='approved', approval='sword_attentive_r121/approval.json')
write(p, d)
p = AR.parent / 'APPROVALS.md'
s = p.read_text(encoding='utf-8')
old = next(r for r in s.splitlines() if r.startswith('| Attentive sword/shield idle (R121) |'))
new = '| Attentive sword/shield idle (R121) | 3D-APPROVED | animation_review/sword_attentive_r121/approval.json; scene SHA256 ' + m['sha256'] + '; review commit 6fb082fd | Author: "This one is approved" (2026-10-08) | Complete quiet no-javelin sword/shield idle. Original fists/assets preserved; native mapping/export and game QA remain open. |'
p.write_text(s.replace(old, new, 1), encoding='utf-8')
p = AR / 'GAME_STATE_CHECKLIST.md'
s = p.read_text(encoding='utf-8')
old = next(r for r in s.splitlines() if r.startswith('| Alert/relaxed idle without javelin |'))
new = '| Alert/relaxed idle without javelin | 1240–1495 | R37 relaxed look-around and R121 complete current-model attentive sword/shield idle 3D-approved; combat guard is separate | Exact attentive/relaxed native routing, export and game review remain; no repeat idle review without a new correction |'
p.write_text(s.replace(old, new, 1), encoding='utf-8')
p = REPO / 'PROJECT_WORK_ITEMS.json'
d = read(p)
i = next(i for parent in d['deliverables'] if parent['id'] == 'U-VAN' for i in parent['items'] if i['id'] == 'U-VAN-01')
i['evidence'] = 'R90 walk/R92 sprint/R94 climb and corrected deaths 3D-approved; melee mapping remains. R121 complete current-model no-javelin attentive sword/shield idle 3D-approved by author: This one is approved (2026-10-08), exact scene/media bound to review commit 6fb082fd. Native routing/export and game acceptance remain open; do not repeat this idle review absent a new correction.'
write(p, d)
p = REPO / 'WORK_LOG.md'
raw = p.read_bytes()
rows = [r for r in raw.splitlines() if b'Vanguard sword attentive idle R121' in r]
assert len(rows) == 1
new = b'| 2026-10-08 | Sol (Codex, Vanguard chat) | ~~Vanguard sword attentive idle R121~~ | art/vanguard/animation_review/sword_attentive_r121/, owned approvals/checklist rows and U-VAN-01 evidence | 3D-APPROVED: author This one is approved; exact reviewed scene/media preserved. No repeat idle review without a correction. Native/export/game and corrected dig remain open; no install |'
p.write_bytes(raw.replace(rows[0], new, 1))
print('R121 author approval recorded; native/export/game acceptance unchanged')

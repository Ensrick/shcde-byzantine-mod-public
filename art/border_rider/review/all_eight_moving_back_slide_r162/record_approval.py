"""Freeze the author's R162 verdict; prepare only owned ledger rows."""
import hashlib
import json
import subprocess
from pathlib import Path

O = Path(__file__).resolve().parent
R = O.parents[3]
P = O.relative_to(R).as_posix()
git = lambda *a: subprocess.check_output(['git', '-C', str(R), *a])
sha = lambda p: hashlib.file_digest(p.open('rb'), 'sha256').hexdigest()
m = json.loads((O / 'review_manifest.json').read_bytes())
sources = []
for a in m['bank']:
    assert sha(R / a['candidate']) == a['candidate_sha256'], a['id']
    sources.append({k: a[k] for k in ('index', 'id', 'label', 'candidate', 'candidate_sha256')})
media = [a for a in m['media'] if a['file'].endswith('.gif')]
assert len(sources) == 8 and len(media) == 3
for a in media:
    assert sha(R / a['file']) == a['sha256'], a['file']
remaining = [
    'Finish and check sling, cuffs, cape and equipment contacts/continuity.',
    'Resolve independent horse-gait and rider-shot clocks, layer membership and seat anchors; eliminate double rider/flicker.',
    'Export all required facings and 8-by-8 relative bow combinations, six horse coats, accepted Sentinel round-shield patterns, 3D team masks and shadows.',
    'Wire approved states, transitions, attack/release phases, deaths and disease variant; verify native melee-first hybrid gameplay.',
    'Committed guarded installation and author game QA: variants/pools, recruitment/editor, stock isolation, save/load, dialogue and balance.'
]
receipt = {
    'date': '2026-10-14',
    'author_words': "That's good, approved! What work remains?",
    'status': '3D-APPROVED shown all-eight relative riding-shot carry comparison',
    'scope': 'Shown complete R162 eight-direction riding shots, including seven new carried-lance fits and unchanged previously approved forward shot. Original rider/horse/shot motion and prior standing approvals preserved. Does not grant independent-clock, final gear/cloth contact, sprite export, installation or live-game acceptance.',
    'source_commit': '15127cfcd9',
    'preview_manifest': P + '/review_manifest.json',
    'preview_manifest_sha256': sha(O / 'review_manifest.json'),
    'sources': sources,
    'media': media,
    'remaining': remaining,
    'active_source': False,
    'installed': False
}
(O / 'approval.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')

def find(v):
    if isinstance(v, dict):
        if v.get('id') == 'U-BOR-01':
            return v
        for a in v.values():
            hit = find(a)
            if hit:
                return hit
    elif isinstance(v, list):
        for a in v:
            hit = find(a)
            if hit:
                return hit

item = find(json.loads(git('show', 'HEAD:PROJECT_WORK_ITEMS.json')))
assert item['status'] == 'open'
extra = ' R162 all-eight riding author approval (2026-10-14): author That\'s good, approved! What work remains? credits shown complete eight relative riding shots and carried-lance fits; unchanged forward source retained. Exact eight scene/three media hashes and reviewed commit15127cfcd9: ' + P + '/approval.json. Standing R160 approval retained. Independent clocks/layers/double-rider fix, full gear/cloth contacts, complete six-coat/round-shield/facing export, native hybrid behavior, installation and author live acceptance remain OPEN. No new motion, active source or game write; Claude general ownership retained.'
rows = [{'path': 'PROJECT_WORK_ITEMS.json', 'text': '', 'replace': [[json.dumps(item['evidence'], ensure_ascii=False)[1:-1], json.dumps(item['evidence'] + extra, ensure_ascii=False)[1:-1]]]}]
anchor = '  "all_eight_moving_back_slide_r162": {'
entry = '  "all_eight_moving_back_slide_r162_author_approval": {"date":"2026-10-14","status":"3D-approved shown all-eight riding-shot carries","receipt":"' + P + '/approval.json","active_source":false,"installed":false},\n'
rows.append({'path': 'art/border_rider/CURRENT_ART.json', 'text': '', 'replace': [[anchor, entry + anchor]]})
rows.append({'path': 'art/border_rider/APPROVALS.md', 'after': None, 'text': '## 2026-10-14 - R162 all-eight riding-shot carries approved\n\nAuthor: "That\'s good, approved! What work remains?" Approves the shown complete eight relative riding shots and carried-lance fits. [Exact approval receipt](review/all_eight_moving_back_slide_r162/approval.json) binds all eight scenes, three shown GIFs and source commit15127cfcd9. Prior standing/forward approvals and frozen files retained. Independent clocks/layers, full gear/cloth contacts, complete variants/facings/export, runtime verification, installation and author live acceptance remain OPEN. No active source or installation; Claude general owner retained.'})
rows.append({'path': 'art/border_rider/ANIMATION_CHECKLIST.md', 'after': None, 'text': '### R162 all-eight riding-shot author verdict - 2026-10-14\n\nAuthor: "That\'s good, approved! What work remains?" All eight shown relative riding shots/carry fits are now 3D-APPROVED; exact sources/media: review/all_eight_moving_back_slide_r162/approval.json. Standing R160 and all prior source approvals retained. Main motion sources exist; remaining delivery gates: full sling/cuff/cape contacts and equipment continuity; independent horse/rider clocks, layer membership and seat anchoring (double rider/flicker); complete8x8 bow/facing and six-coat/accepted-round-shield variant export with 3D team masks/shadows; native timing/state/transition/death/disease integration; melee-first gameplay and committed install/live QA including recruitment/editor/save/stock isolation/dialogue/balance. No manual bow/lance swap animation required. U-BOR-01 remains OPEN for delivery, not for this author verdict. No new motion or game writes.'})
claim = '2026-10-14 Sol CLAIM R162 APPROVAL RECORD: author approves shown all-eight riding-shot preview and asks remaining work. Own only new R162 approval receipt/script and exact additive approval/current/checklist/U-BOR-01/work-log/mirror rows. Preserve frozen reviewed sources/media and all foreign changes. Status reconciliation only; no new motion/export/runtime/install/game/desktop work.'
result = '2026-10-14 Sol R162 APPROVAL RECORD RESULT, CLAIM RELEASED: author That\'s good, approved! What work remains? credits complete shown all-eight relative riding-shot carry bank. Eight native scene and three shown media SHA256 values reverified; exact receipt ' + P + '/approval.json, source15127cfcd9. Frozen review/scene/media unchanged; prior standing and all other source approvals preserved. Current/checklist/U-BOR-01 evidence reconciled without closing full delivery. Independent clocks/layers/flicker, gear/cloth contacts, full variants/facings/export, gameplay verification and install/live acceptance remain OPEN. No animation/runtime/install/game/desktop changes.'
rows.extend([{'path': 'WORK_LOG.md', 'after': None, 'text': claim}, {'path': 'WORK_LOG.md', 'after': None, 'text': result}])
spec = {'whole': [P + '/approval.json', P + '/record_approval.py'], 'rows': rows}
(O / '_work' / 'approval_spec.json').write_text(json.dumps(spec, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
(O / '_work' / 'approval_message.txt').write_text('docs(border-rider): record all-eight riding-shot approval\n\nBind author verdict to eight reviewed scenes and three movies.\nPreserve source approvals and distinguish remaining export,\nclock/layer, gameplay, installation and live acceptance gates.\n\nAgent: Sol (ChatGPT Codex)\n', encoding='utf8')
print('Verified 8 scenes and 3 movies; prepared narrow author-approval receipt and rows.')

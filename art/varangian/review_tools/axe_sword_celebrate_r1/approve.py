"""Record the author's displayed-motion verdict; preserve prepared scene/media."""
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys

R = Path(__file__).resolve().parents[4]
H = Path(__file__).resolve().parent
sys.path.insert(0, str(R / 'art/varangian/review_tools/axe_overhead_r1'))
from safe_rows import commit

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def head(path):
    return subprocess.check_output(['git', '-C', str(R), 'show', 'HEAD:' + path], text=True, encoding='utf-8')

def row(path, prefix):
    found = [s for s in head(path).splitlines() if s.startswith(prefix)]
    assert len(found) == 1, (path, prefix)
    return found[0]

receipt = H / 'REVIEW_RECEIPT.json'
x = json.loads(receipt.read_text())
assert sha(R / x['candidate']) == x['candidate_sha256']
for section in ['files', 'current_helpers', 'preserved_failed_initial_mount_files']:
    for path, digest in x[section].items():
        assert sha(R / path) == digest, path
O = (R / x['candidate']).parent
for video in x['videos'].values():
    assert sha(O / video['file']) == video['sha256']

quote = "Great! What's next?"
next_action = 'Weighted axe/shield death: adapt the approved sword fall with axe-specific release/contact checks; disease without blood and melee with blood. Then arrow death and ladder climb.'
approval = {
    'recorded_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'author_date': '2026-10-14 America/Chicago', 'author_quote': quote,
    'state': '3D-APPROVED_DISPLAYED_COMPLETE_ONE_HAND_AXE_SHIELD_CELEBRATION_R1',
    'candidate': x['candidate'], 'candidate_sha256': x['candidate_sha256'],
    'videos': x['videos'], 'prepared_receipt_sha256': sha(receipt),
    'prepared_files_verified_unchanged': len(x['files']),
    'scope': ['Displayed complete axe/shield celebration R1 using approved sword R2 body motion and timing.',
              'Original normal local hands/wrists, fitted forearm shield/hardware and approved rigid axe mount retained.',
              'Motion approval only; physical fitting and full-unit acceptance remain open.'],
    'still_open': ['Garment/cloak contacts, boot/floor and combat-idle transition fitting; current cloak is kinematic.',
                   'Other axe actions, sprite export/install/runtime and author in-game acceptance.'],
    'next_action': next_action,
}
ap = H / 'AUTHOR_APPROVAL_2026-10-14.json'
assert not ap.exists()
ap.write_text(json.dumps(approval, indent=2) + '\n')

cp = 'art/varangian/CHECKLIST_ONE_HAND_AXE.md'
old = row(cp, '| 5 | Celebrate |')
new = old.replace('PROPOSED complete displayed motion; author pending. Current kinematic-cloth and physical fitting limits recorded; prior approvals retained', 'Displayed complete motion 3D-APPROVED2026-10-14: ' + quote + '; physical fitting and kinematic-cloth limits remain open').replace('Author verdict on celebration; then deaths. No export/install/game acceptance', 'Freeze approved R1; weighted death next, disease without blood and melee with blood. No export/install/game acceptance')
assert new != old
summary = row(cp, 'approvals: 3 of 9 ')
newsummary = 'approvals: 4 of 9 displayed required motions (combat idle R1 A, overhead R2, horizontal R1 and celebration R1; historical rest/inspection approvals retained). [Latest exact verdict](review_tools/axe_sword_celebrate_r1/AUTHOR_APPROVAL_2026-10-14.json). Physical fitting, export/install and in-game acceptance remain open.'
replacements = [[old, new], [summary, newsummary]]
for prefix in ['| 2 | Idle |', '| 3 | Melee 1, overhead chop |', '| 4 | Melee 2 |']:
    a = row(cp, prefix)
    b = a.replace('celebrate next using actual approved sword R2 motion', 'celebration also approved; weighted death next').replace('celebrate next', 'celebration approved; weighted death next')
    assert a != b
    replacements.append([a, b])

approvals = 'art/varangian/APPROVALS.md'
olda = row(approvals, '| 2026-10-14 | Sol, axe exact sword celebration R1 |')
newa = olda.replace('PROPOSED; author pending', 'Displayed complete motion 3D-APPROVED: ' + quote).replace('Current kinematic-cloth/physical fitting limits recorded; source approvals retained; no export/install/game acceptance', '[Exact author verdict](review_tools/axe_sword_celebrate_r1/AUTHOR_APPROVAL_2026-10-14.json). Current kinematic-cloth/physical fitting limits remain open; no export/install/game acceptance')

board = 'PROJECT_WORK_ITEMS.json'
lines = head(board).splitlines()
i = next(i for i, s in enumerate(lines) if '"id": "U-VAR-02"' in s)
j = next(j for j in range(i + 1, len(lines)) if lines[j].strip().startswith('"evidence":'))
a = lines[j]
value = json.loads('{' + a.strip().rstrip(',') + '}')['evidence']
value += ' October14 author verdict: "' + quote + '" approves displayed complete axe/shield celebration R1, candidate ' + x['candidate_sha256'] + '. All' + str(len(x['files'])) + ' preparation pins, current helper hashes, preserved failure evidence and3 displayed clip hashes verified unchanged. Exact scope art/varangian/review_tools/axe_sword_celebrate_r1/AUTHOR_APPROVAL_2026-10-14.json. Freeze prepared scene/media; sword9/9 and prior axe approvals retained, axe now4/9 displayed required motions approved. Physical fitting/export/install/game acceptance remain open. Next: ' + next_action
b = a[:len(a) - len(a.lstrip())] + '"evidence": ' + json.dumps(value, ensure_ascii=False) + ','
readme = H / 'README.md'
text = readme.read_text().replace('PROPOSED complete motion preview, author pending.', '3D-APPROVED displayed complete motion, 2026-10-14: "' + quote + '".\nExact scope: AUTHOR_APPROVAL_2026-10-14.json. Physical fitting remains open.').replace('Sword9/9 and axe3/9 displayed approvals remain protected; celebration author pending.', 'Sword9/9 and axe4/9 displayed motion approvals are retained; physical fitting and full-unit acceptance remain open.')
readme.write_text(text)
claim = row('WORK_LOG.md', '2026-10-14 Sol CLAIM record axe celebration R1 author approval:')
release = '2026-10-14 Sol COMPLETE/RELEASE axe celebration R1 approval: "' + quote + '" approves displayed complete motion ' + x['candidate_sha256'] + ';' + str(len(x['files'])) + ' preparation pins/current helpers/preserved failure evidence and3 clips unchanged. Axe4/9 displayed motions approved; sword9/9 retained. Physical fitting/export/install/game acceptance remain open. ' + next_action
spec = {
    'whole': [(H / n).relative_to(R).as_posix() for n in ['approve.py', ap.name, 'README.md']],
    'rows': [
        {'path': cp, 'text': '', 'replace': replacements},
        {'path': approvals, 'text': '', 'replace': [[olda, newa]]},
        {'path': board, 'text': '', 'replace': [[a, b]]},
        {'path': 'WORK_LOG.md', 'text': '', 'replace': [[claim, claim.replace(' Sol CLAIM ', ' Sol RELEASED CLAIM ', 1)]]},
        {'path': 'WORK_LOG.md', 'after': None, 'text': release},
    ],
}
commit(R, spec, 'record: approve displayed Varangian axe celebration R1\n\nKeep motion approval separate from physical fitting and in-game acceptance; weighted death next.\n\nAgent: Sol (ChatGPT Codex)\n')

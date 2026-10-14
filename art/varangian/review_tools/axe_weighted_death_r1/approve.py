"""Record the author's two displayed-motion approvals without changing assets."""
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
    return subprocess.check_output(['git', '-C', str(R), 'show', 'HEAD:' + path],
                                   text=True, encoding='utf-8')


def row(path, prefix):
    found = [s for s in head(path).splitlines() if s.startswith(prefix)]
    assert len(found) == 1, (path, prefix)
    return found[0]


receipt = H / 'REVIEW_RECEIPT.json'
x = json.loads(receipt.read_text())
assert sha(R / x['candidate']) == x['candidate_sha256']
verified = {}
for section in ['files', 'current_helpers', 'preserved_failure_files', 'source_pins']:
    for path, digest in x[section].items():
        assert sha(R / path) == digest, path
    verified[section] = len(x[section])
O = (R / x['candidate']).parent
assert set(x['videos']) == {v + '/' + a for v in ['disease', 'melee']
                          for a in ['game', 'quarter', 'side']}
for video in x['videos'].values():
    assert sha(O / video['file']) == video['sha256']

quote = 'Good, next?'
next_action = ('One-handed axe/shield arrow death, adapting the approved sword arrow '
               'fall with an embedded arrow and independent axe release; ladder climb follows.')
approval = {
    'recorded_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'author_date': '2026-10-14 America/Chicago',
    'author_quote': quote,
    'state': '3D-APPROVED_DISPLAYED_AXE_SHIELD_DISEASE_AND_MELEE_DEATH_R1',
    'candidate': x['candidate'], 'candidate_sha256': x['candidate_sha256'],
    'prepared_receipt_sha256': sha(receipt), 'verified_unchanged': verified,
    'videos': x['videos'],
    'scope': [
        'Both displayed complete falls: disease without blood, melee with blood.',
        'Approved R5 weighted body/R10 connected cloak replay with current normal hands, fitted forearm band and independent axe drop.',
        'Displayed motion approval only; the fast landing board roll and declared artist fitting/physics limits remain documented.',
    ],
    'still_open': [
        'Arrow death and ladder climb; shared gait/shield fitting and other unit garment, boot/floor and transition fitting.',
        'Sprite export, installation, runtime and author in-game acceptance.',
    ],
    'next_action': next_action,
    'approved_displayed_axe_required_motions': 6,
}
ap = H / 'AUTHOR_APPROVAL_2026-10-14.json'
assert not ap.exists()
ap.write_text(json.dumps(approval, indent=2) + '\n')

cp = 'art/varangian/CHECKLIST_ONE_HAND_AXE.md'
replacements = []
for prefix in ['| 6 | Death A (disease) |', '| 7 | Death C (melee) |']:
    old = row(cp, prefix)
    cells = old.split('|')
    assert len(cells) == 9
    cells[5] = (' Displayed complete motion 3D-APPROVED2026-10-14: ' + quote
                + '; fast landing board roll and artist fitting/physics limits remain documented ')
    cells[6] = ' Freeze approved R1; arrow death next. Physical fitting/export/install/game acceptance remain open '
    replacements.append([old, '|'.join(cells)])
old = row(cp, 'approvals: 4 of 9 ')
new = ('approvals: 6 of 9 displayed required motions (combat idle R1 A, overhead R2, horizontal R1, celebration R1, disease R1 and melee death R1; historical rest/inspection approvals retained). '
       '[Latest exact verdict](review_tools/axe_weighted_death_r1/AUTHOR_APPROVAL_2026-10-14.json). '
       'Shared walk/shield fitting, arrow death, ladder climb, export/install and in-game acceptance remain open.')
replacements.append([old, new])
for prefix in ['| 2 | Idle |', '| 3 | Melee 1, overhead chop |', '| 4 | Melee 2 |', '| 5 | Celebrate |']:
    old = row(cp, prefix)
    new = old.replace('weighted death next, disease without blood and melee with blood', 'disease/melee falls also approved; arrow death next').replace('weighted death next', 'disease/melee falls approved; arrow death next')
    assert old != new
    replacements.append([old, new])

approvals = 'art/varangian/APPROVALS.md'
olda = row(approvals, '| 2026-10-14 | Sol, weighted axe/shield disease and melee R1 |')
newa = olda.replace('PROPOSED; author pending', 'Displayed complete motions 3D-APPROVED: ' + quote)
newa = newa.replace('Fast landing shield roll and artist physics/cloth limits explicit; prior approvals retained; no export/install/game acceptance',
                    '[Exact author verdict](review_tools/axe_weighted_death_r1/AUTHOR_APPROVAL_2026-10-14.json). Fast landing shield roll and artist physics/cloth limits remain documented; prior approvals retained; no export/install/game acceptance')
assert olda != newa

board = 'PROJECT_WORK_ITEMS.json'
lines = head(board).splitlines()
i = next(i for i, s in enumerate(lines) if '"id": "U-VAR-02"' in s)
j = next(j for j in range(i + 1, len(lines)) if lines[j].strip().startswith('"evidence":'))
a = lines[j]
value = json.loads('{' + a.strip().rstrip(',') + '}')['evidence']
value += (' October14 author verdict: "' + quote + '" approves both displayed complete weighted axe/shield disease and melee death R1, candidate '
          + x['candidate_sha256'] + '. All' + str(verified['files'])
          + ' prepared files, frozen helper/source pins, preserved failures and six displayed clip hashes verified unchanged. Exact scope art/varangian/review_tools/axe_weighted_death_r1/AUTHOR_APPROVAL_2026-10-14.json. '
          'Freeze scene/media. Axe6/9 displayed required motions approved; sword9/9 and prior approvals retained. '
          'Shared gait/shield and remaining physical fitting, export/install/runtime/game acceptance stay open. Next: ' + next_action)
b = a[:len(a) - len(a.lstrip())] + '"evidence": ' + json.dumps(value, ensure_ascii=False) + ','

readme = H / 'README.md'
text = readme.read_text()
old_intro = ('PROPOSED complete preview; author review pending. Author request: "Do it" after\n'
             'selecting the weighted sword fall for axe/shield, disease without blood and melee\n'
             'with blood. The six clips preserve all163 native frames at30fps (5.433s), including\n'
             'the final corpse hold. No new author verdict or approval is recorded.')
new_intro = ('3D-APPROVED displayed complete disease and melee falls, 2026-10-14: "Good, next?"\n'
             'Exact scope: AUTHOR_APPROVAL_2026-10-14.json. The six clips preserve all163\n'
             'native frames at30fps (5.433s), including the final corpse hold. Physical\n'
             'fitting and full-unit export/install/game acceptance remain open.')
assert old_intro in text
text = text.replace(old_intro, new_intro).replace('Existing sword9/9\nand axe4/9 motion approvals remain frozen',
                                                 'Existing sword9/9\nand axe6/9 displayed motion approvals remain frozen')
readme.write_text(text)

claim = row('WORK_LOG.md', '2026-10-14 Sol CLAIM record weighted axe death R1 author approval:')
release = ('2026-10-14 Sol COMPLETE/RELEASE weighted axe death R1 approval: "' + quote
           + '" approves both displayed complete disease without blood and melee with blood, candidate '
           + x['candidate_sha256'] + '; all' + str(verified['files'])
           + ' prepared files, frozen helpers/source pins/preserved failure evidence and six displayed clips unchanged. '
           'Axe6/9 displayed motions approved; sword9/9 and prior approvals retained. '
           'Physical fitting/export/install/game acceptance remain open. ' + next_action)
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
commit(R, spec, 'record(varangian): approve axe disease and melee falls\n\nAuthor: Good, next? Both displayed complete R1 falls approved; preserve prepared assets and motion-only scope.\n\nAgent: Sol (ChatGPT Codex)\n')

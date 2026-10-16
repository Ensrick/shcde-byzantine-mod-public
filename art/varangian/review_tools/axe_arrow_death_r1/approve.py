"""Record the displayed arrow fall verdict after verifying frozen review inputs."""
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
assert set(x['videos']) == {'game', 'quarter', 'side'}
for video in x['videos'].values():
    assert sha(O / video['file']) == video['sha256']
print('FROZEN_REVIEW_VERIFIED', verified, flush=True)

quote = "Good, what's next?"
next_action = ('One-handed axe/shield ladder climb: approximately30-degree lean, '
               'visible ascent, centered on the ladder, no ground shadow. '
               'Resolve this loadout\'s weapon carry during implementation.')
approval = {
    'recorded_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'author_date': '2026-10-15 America/Chicago',
    'author_quote': quote,
    'state': '3D-APPROVED_DISPLAYED_COMPLETE_AXE_SHIELD_ARROW_DEATH_R1',
    'candidate': x['candidate'], 'candidate_sha256': x['candidate_sha256'],
    'prepared_receipt_sha256': sha(receipt), 'verified_unchanged': verified,
    'videos': x['videos'],
    'scope': [
        'Displayed complete arrow fall, including settling and final corpse hold; no melee blood.',
        'Approved weighted body fall, normal hands, fitted forearm band, independent axe drop and R10 connected native cloak retained.',
        'Original approved sword R5 arrow geometry/UV retained with declared2-degree arrow-local Y fit about the unchanged chest entry.',
        'Displayed motion approval only; source physics/garment/floor/transition and fast shield-roll limits remain documented.',
    ],
    'still_open': [
        'Ladder climb; shared gait/shield fitting and other unit garment, boot/floor and transition fitting.',
        'Static fingers and approximate straps/artist clearances are inherited limitations, not a physics certificate.',
        'Sprite export, installation, runtime and author in-game acceptance.',
    ],
    'next_action': next_action,
    'approved_displayed_axe_required_motions': 7,
}
ap = H / 'AUTHOR_APPROVAL_2026-10-15.json'
assert not ap.exists()
ap.write_text(json.dumps(approval, indent=2) + '\n')

cp = 'art/varangian/CHECKLIST_ONE_HAND_AXE.md'
old = row(cp, '| 8 | Death B (arrow) |')
cells = old.split('|')
assert len(cells) == 9
cells[5] = (' Displayed complete motion 3D-APPROVED2026-10-15: ' + quote
            + ';325 protected/321 actual arrow surface samples and489 native frames previously self-inspected. Source physics/fitting and fast shield-roll limits retained ')
cells[6] = ' Freeze approved R1; ladder climb next. Physical fitting/export/install/game acceptance remain open '
replacements = [[old, '|'.join(cells)]]
old = row(cp, 'approvals: 6 of 9 ')
new = ('approvals: 7 of 9 displayed required motions (combat idle R1 A, overhead R2, horizontal R1, celebration R1, disease R1, melee death R1 and arrow death R1; historical rest/inspection approvals retained). '
       '[Latest exact verdict](review_tools/axe_arrow_death_r1/AUTHOR_APPROVAL_2026-10-15.json). '
       'Shared walk/shield fitting, ladder climb, export/install and in-game acceptance remain open.')
replacements.append([old, new])
for prefix in ['| 2 | Idle |', '| 3 | Melee 1, overhead chop |', '| 4 | Melee 2 |',
               '| 5 | Celebrate |', '| 6 | Death A (disease) |', '| 7 | Death C (melee) |']:
    old = row(cp, prefix)
    cells = old.split('|')
    cells[6] = cells[6].replace('arrow death next', 'arrow death also approved; ladder climb next')
    new = '|'.join(cells)
    assert old != new
    replacements.append([old, new])

approvals = 'art/varangian/APPROVALS.md'
olda = row(approvals, '| 2026-10-14 | Sol, axe/shield arrow death R1 |')
newa = olda.replace('PROPOSED; author pending', 'Displayed complete motion 3D-APPROVED2026-10-15: ' + quote)
newa = newa.replace('Source physics/garment/floor/fast shield-roll limits retained;',
                    '[Exact author verdict](review_tools/axe_arrow_death_r1/AUTHOR_APPROVAL_2026-10-15.json). Source physics/garment/floor/fast shield-roll limits retained;')
assert olda != newa

board = 'PROJECT_WORK_ITEMS.json'
lines = head(board).splitlines()
i = next(i for i, s in enumerate(lines) if '"id": "U-VAR-02"' in s)
j = next(j for j in range(i + 1, len(lines)) if lines[j].strip().startswith('"evidence":'))
a = lines[j]
value = json.loads('{' + a.strip().rstrip(',') + '}')['evidence']
value += (' October15 author verdict: "' + quote + '" approves the displayed complete axe/shield arrow death R1, candidate '
          + x['candidate_sha256'] + '. All' + str(verified['files'])
          + ' prepared files, frozen helper/source pins, preserved failures and three displayed clip hashes verified unchanged. '
          'Exact scope art/varangian/review_tools/axe_arrow_death_r1/AUTHOR_APPROVAL_2026-10-15.json. '
          'Freeze scene/media. Axe7/9 displayed required motions approved; sword9/9 and prior approvals retained. '
          'Shared gait/shield and remaining physical fitting, export/install/runtime/game acceptance stay open. Next: ' + next_action)
b = a[:len(a) - len(a.lstrip())] + '"evidence": ' + json.dumps(value, ensure_ascii=False) + ','

readme = H / 'README.md'
text = readme.read_text()
old_intro = ('PROPOSED complete preview; author review pending. Author request: "Ok, do it"\n'
             'after selecting the approved sword arrow fall for the one-handed axe and shield.')
new_intro = ('3D-APPROVED displayed complete arrow fall,2026-10-15: "Good, what\'s next?"\n'
             'Exact scope: [author verdict](AUTHOR_APPROVAL_2026-10-15.json). Original\n'
             'request: "Ok, do it" after selecting the approved sword arrow fall for axe/shield.\n'
             'Physical fitting and full-unit export/install/game acceptance remain open.')
assert old_intro in text
text = text.replace(old_intro, new_intro)
text = text.replace('axe6/9 displayed motion approvals remain protected; arrow death awaits a verdict.',
                    'axe7/9 displayed motion approvals remain protected; arrow death is motion-approved.')
readme.write_text(text)

claim = row('WORK_LOG.md', '2026-10-15 Sol CLAIM record axe arrow death R1 author approval:')
release = ('2026-10-15 Sol COMPLETE/RELEASE axe arrow death R1 approval: "' + quote
           + '" approves the displayed complete arrow fall, candidate ' + x['candidate_sha256']
           + '; all' + str(verified['files']) + ' prepared files, frozen helpers/source pins/preserved failure evidence and three displayed clips unchanged. '
           'Axe7/9 displayed motions approved; sword9/9 and prior approvals retained. '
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
commit(R, spec, 'record(varangian): approve axe arrow death R1\n\nAuthor: Good, what\'s next? Displayed complete fall approved; frozen package verified.\n\nAgent: Sol (ChatGPT Codex)\n')

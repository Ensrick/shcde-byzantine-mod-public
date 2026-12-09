"""Record the proposed climb in its owned rows and pin the saved scene and media."""
from datetime import datetime, timezone
import importlib.util
import json
import subprocess
import sys

from common import *

sys.path.insert(0, str(TOOLS.parent / 'axe_overhead_r1'))
from safe_rows import commit


def head(path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', 'HEAD:' + path]).decode('utf-8')


def row(content, prefix):
    matches = [line for line in content.splitlines() if line.startswith(prefix)]
    assert len(matches) == 1, prefix
    return matches[0]


def edit(path, old, new):
    return {'path':path, 'text':'', 'replace':[[old,new]]}


def read(name):
    return json.loads((WORK / name).read_text(encoding='utf-8'))


manifest = read('manifest.json')
checks = read('checks.json')
delivery = read('delivery.json')
visual = read('visual.json')
digest = manifest['candidate_sha256']
assert sha(CANDIDATE) == digest == checks['candidate_sha256'] == delivery['candidate_sha256'] == visual['candidate_sha256']
assert not checks['failures'] and visual['visually_inspected_frames'] == 290
for artifact in [*delivery['videos'].values(), delivery['side_strip']]:
    assert sha(artifact['path']) == artifact['sha256']
assert sha(SOURCE) == SOURCE_HASH and sha(STANCE) == STANCE_HASH
tool_files = [path for path in TOOLS.iterdir() if path.is_file()]
receipt_file = TOOLS / 'REVIEW_RECEIPT.json'
with receipt_file.open('x', encoding='utf-8') as file:
    json.dump(dict(state='PROPOSED_AUTHOR_REVIEW_PENDING', recorded_utc=datetime.now(timezone.utc).isoformat(),
                   manifest=manifest, delivery=delivery, visual=visual,
                   checks_sha256=sha(WORK/'checks.json'),
                   fit_trials_sha256=sha(WORK/'fit_trials.json'),
                   failure_evidence={str(path.relative_to(ROOT)):sha(path) for folder in WORK.glob('failed_*')
                                     for path in folder.iterdir() if path.is_file()},
                   helpers={str(path.relative_to(ROOT)):sha(path) for path in tool_files}), file, indent=2)
    file.write('\n')
tool_files.append(receipt_file)

checklist = 'art/varangian/CHECKLIST_DANISH_AXE.md'
old_climb = row(head(checklist), '| 9 | Ladder climb |')
assert 'axe held too far out' in old_climb
new_climb = ('| 9 | Ladder climb | none | [Full R3 climb with tucked axe](review_tools/danish_held_climb_r3/README.md). '
             'Right hand grips just below the head, 14 cm closer to the body than the prior wide trial. '
             'Left hand and both feet climb the two rungs. | PROPOSED 2026-12-08, author review pending. '
             '289 sampled axe surface checks clear. The retained cloth and arm armor have some overlap. '
             '| Review the full ascent and carry. Final fitting and runtime ladder routing remain open. | [ ] |')
items = 'PROJECT_WORK_ITEMS.json'
original_json = head(items)
lines = original_json.splitlines()
start = next(i for i, line in enumerate(lines) if '"id": "U-VAR-03"' in line)
old_evidence = next(line for line in lines[start:] if line.lstrip().startswith('"evidence":'))
data = json.loads(original_json)
item = next(child for parent in data['deliverables'] for child in parent['items'] if child['id'] == 'U-VAR-03')
item['evidence'] += (' December 8 proposed complete Danish climb R3, candidate '+digest+'. Right hand holds the original near-head '
                     'grip with the palm about 14 cm inward of the wide carry. The 4.8-second two-rung ascent has full game '
                     'and side clips. 577 pose samples preserve the source climb outside the right arm. 289 weapon '
                     'surface samples clear, with arm armor and retained cloak contact accounted for separately. '
                     'Author review pending. See art/varangian/review_tools/danish_held_climb_r3/README.md.')
new_evidence = old_evidence[:len(old_evidence)-len(old_evidence.lstrip())] + '"evidence": ' + json.dumps(item['evidence'], ensure_ascii=False) + ','
spec = importlib.util.spec_from_file_location('project_work_items', ROOT/'tools/project_work_items.py')
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)
issues = 'ISSUES.md'
old_issue = row(head(issues), '| U-VAR-03 -')
new_issue = row(board.render(data).decode('utf-8'), '| U-VAR-03 -')
log = 'WORK_LOG.md'
claim = row(head(log), '2026-12-08 Sol CLAIM Danish greataxe climb R3:')
approval = ('| 2026-12-08 | Sol, Danish greataxe climb R3 | PROPOSED, author review pending '
            '| Full 4.8-second ascent with greataxe held close below the head in the right hand '
            '| [Review](review_tools/danish_held_climb_r3/README.md), [receipt](review_tools/danish_held_climb_r3/REVIEW_RECEIPT.json) '
            '| Preserved two-rung climb. Arm armor and cloak overlap recorded. Final fitting and game verification open |')
rows = [edit(checklist, old_climb,new_climb), edit(items,old_evidence,new_evidence), edit(issues,old_issue,new_issue),
        edit(log,claim,claim.replace(' CLAIM ',' RELEASED CLAIM ',1)),
        {'path':'art/varangian/APPROVALS.md','after':None,'text':approval}]
commit(ROOT, {'whole':[path.relative_to(ROOT).as_posix() for path in tool_files], 'rows':rows},
       'art(varangian): tuck the greataxe during the full ladder climb\n\nAuthor review pending.\n\nAgent: Sol (ChatGPT Codex)\n')
assert row(board.render(board.load_and_check()).decode('utf-8'), '| U-VAR-03 -') == row((ROOT/issues).read_text(encoding='utf-8'), '| U-VAR-03 -')

"""Append only owned Mameluke evidence; preserve every shared board status."""
from pathlib import Path
import copy, hashlib, json, subprocess, sys

H = Path(__file__).resolve().parent
R = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
commit = sys.argv[1]
S = json.loads((H/'scene_receipt.json').read_text())
C = json.loads((H/'case.json').read_text())
A = json.loads((H/'archive_receipt.json').read_text())
assert C['candidate_sha256'] == A['native_scene_sha256'] == S['sha256']
assert hashlib.sha256(Path(S['scene']).read_bytes()).hexdigest() == S['sha256']
assert not C['installed'] and not C['author_native_approval']
append = (
    f' Author2026-10-09 approves shown R72 ordinary lance death: Excellent! What\'s next? '
    'Exact source scene/GIF approval in owning design_r72/AUTHOR_APPROVAL_2026-10-09.json. '
    f'R73 lance-equipped arrow death READY FOR AUTHOR NATIVE REVIEW at private commit {commit}: '
    'only approved R71 original-sized horse-front-flank arrow appended to unchanged approved R72 '
    'equipped fall. No new simulation or body/horse/kit/material/timing edits. '
    'Exact raw original assets/materials/rest/action keys and465 actual equipped source/candidate '
    'half-phase poses; exact approved arrow geometry/materials/keys and929 world quarter poses; '
    '929 attachment/contact/floor/hold phases,929 independent whole-arrow floor phases and465 '
    'actual licensed render-only bow phases all pass. Full97 native fall frames per3 views plus '
    'one-second corpse hold,351 native PNG edge checks and actual phase-sheet self-review. '
    'Verified Downloads Mameluke_R73_Lance_Arrow_Death_Review.zip; evidence and sampled-check '
    'limits in owning design_r73/case.json. Author native verdict pending. Remaining idles/movement/'
    'cheer, other variants, sprites/runtime/install/game acceptance stay separate and open. '
    'No game, Steam or desktop control.'
)

def row(x):
    if isinstance(x, dict):
        if x.get('id') == 'X-MAMELUKE-01':
            return x
        for v in x.values():
            found = row(v)
            if found is not None:
                return found
    if isinstance(x, list):
        for v in x:
            found = row(v)
            if found is not None:
                return found
    return None

p = R/'PROJECT_WORK_ITEMS.json'
raw = p.read_text(encoding='utf-8')
before = json.loads(raw)
owned = row(before)
assert owned is not None and append not in owned['evidence']
start = raw.index('"id": "X-MAMELUKE-01"')
field = raw.index('"evidence": ', start) + len('"evidence": ')
old, length = json.JSONDecoder().raw_decode(raw[field:])
assert old == owned['evidence']
new = raw[:field] + json.dumps(old + append, ensure_ascii=False) + raw[field + length:]
expected = copy.deepcopy(before)
row(expected)['evidence'] += append
assert json.loads(new) == expected
assert p.read_text(encoding='utf-8') == raw, 'Concurrent board change; refuse overwrite'
p.write_text(new, encoding='utf-8')
with (R/'WORK_LOG.md').open('a', encoding='utf-8') as f:
    f.write('\n2026-10-09 Sol Mameluke R73 RESULT: ' + append.strip() + '\n')
subprocess.run([sys.executable, str(R/'tools/project_work_items.py'), '--render'], cwd=R, check=True)
subprocess.run([sys.executable, str(R/'tools/project_work_items.py')], cwd=R, check=True)
print('Owned Mameluke evidence appended; all shared statuses retained')

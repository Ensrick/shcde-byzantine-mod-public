"""Record test authorization without inventing source or live acceptance."""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path('D:/CodexArtWork/team-heraldry-game-r4')
board = json.loads((ROOT / 'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
spec = importlib.util.spec_from_file_location('owned_items_render', ROOT / 'tools/project_work_items.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)
evidence = ('2026-10-11 author explicitly requests test installation before approval: '
            '"Get those in-game before I approve, and we will use this from now on if it looks good in-game". '
            'art/team_heraldry/game_r4/AUTHOR_TEST_AUTHORIZATION.json overrides the normal source-verdict '
            'gate for this test export. R3 look/shared color standard remain provisional; existing '
            'motion approvals preserved. Current751 asset files/143 track manifests and six provider '
            'files frozen read-only, including private Icon Bearer attacks and victory. Fresh official '
            'SE2.14.1 currency PASS. First Hoplite production rest batch256 frames/8 facings has shield '
            'neutral median134, matching R3. Full paired export, production integration, test installation '
            'and author live verdict remain pending; no R4 game write.')
rows = []
ids = ('U-HOP-12', 'U-SEN-11', 'U-VAN-15', 'U-ICO-12')
for item_id in ids:
    item = next(i for p in board['deliverables'] for i in p['items'] if i['id'] == item_id)
    assert item['status'] == 'open'
    previous = dict(item)
    item['evidence'] += ' ' + evidence
    indent = '        '
    serialize = lambda obj: indent + json.dumps(obj, ensure_ascii=False, indent=2).replace('\n', '\n' + indent)
    rows.append({'path': 'PROJECT_WORK_ITEMS.json', 'text': '', 'replace': [[serialize(previous), serialize(item)]]})
    old_line = next(line for line in (ROOT / 'ISSUES.md').read_text(encoding='utf-8').splitlines() if line.startswith('| ' + item_id + ' -'))
    new_line = next(line for line in renderer.render(board).decode().splitlines() if line.startswith('| ' + item_id + ' -'))
    rows.append({'path': 'ISSUES.md', 'text': '', 'replace': [[old_line, new_line]]})
claim = ('2026-10-11 Sol claims art/team_heraldry/game_r4 and runtime/team-heraldry export/integration: '
         'author explicitly requests in-game color test before approval. R3 look/standard remain '
         'provisional. Freeze actual installed Hoplite/Sentinel/Vanguard/Icon Bearer action/appearance '
         'banks, apply R3 semantic source materials and yellow artwork, preserve gameplay/audio/other '
         'owners, complete paired bank export and guarded committed test install. No game launch/input.')
rows += [{'path': 'WORK_LOG.md', 'after': None, 'text': claim},
         {'path': 'WORK_LOG.md', 'after': None, 'text': '2026-10-11 Sol R4 TEST EXPORT preparation: '
          'author explicitly authorizes game review before approval. Actual751 assets/143 track manifests '
          'and six provider files pinned on D:/CodexArtWork/team-heraldry-game-r4, original R50 motion '
          'hashes verified, current SE2.14.1 currency PASS. Hoplite production rest256-frame batch succeeds '
          'with shield median134, matching R3. Private Icon Bearer bank resolver corrected after a '
          'read-only wrong-folder assertion; no game writes. Full export/integration/install pending; '
          'four owned work items remain open, standard provisional.'},
         {'path': 'DESIGN.md', 'after': None, 'text': '2026-10-11 color standard clarification (author): '
          '"Get those in-game before I approve, and we will use this from now on if it looks good in-game". '
          'This authorizes test export/installation before the usual source-verdict gate. Prior praise '
          'does not approve the standard or appearance for final adoption. R3 calibration and white '
          'artwork on displayed yellow remain provisional until the installed-version verdict.'}]
whole = [p.relative_to(ROOT).as_posix() for p in HERE.iterdir() if p.is_file() and p.suffix != '.pyc']
whole += ['art/UNIT_COLOR_STANDARD.md', 'runtime/team-heraldry/README.md']
(OUT / 'record_spec.json').write_text(json.dumps({'whole': whole, 'rows': rows}, indent=2) + '\n')
(OUT / 'record_message.txt').write_text('art(heraldry): freeze provisional in-game color test export\n\n'
                                     'Agent: Sol (ChatGPT Codex)\n')
subprocess.run([sys.executable, str(ROOT / 'tools/git/rowcommit.py'), str(ROOT),
                str(OUT / 'record_spec.json'), str(OUT / 'record_message.txt')], check=True)
path = ROOT / 'ISSUES.md'
original = path.read_bytes()
fixed = original
for item_id in ids:
    fixed, count = re.subn(rb'(?m)^(\| ' + item_id.encode() + rb' -[^\r\n]*)\r\n',
                           lambda m: m[1] + b'\n', fixed)
    assert count <= 1
if fixed != original:
    assert path.read_bytes() == original, 'Concurrent ledger edit'
    path.write_bytes(fixed)
for switches in ([], ['--render'], []):
    subprocess.run([sys.executable, str(ROOT / 'tools/project_work_items.py'), *switches], check=True)
plan_path = OUT / 'plan.json'
plan = json.loads(plan_path.read_bytes())
plan['export_source_commit'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
plan_path.write_text(json.dumps(plan, indent=2) + '\n')

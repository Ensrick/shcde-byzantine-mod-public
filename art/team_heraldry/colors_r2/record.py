"""Record only our review files and four owned heraldry ledger rows."""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path('C:/CodexArtReviews/team_heraldry_colors_r2')
board = json.loads((ROOT / 'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
spec = importlib.util.spec_from_file_location('owned_items_render', ROOT / 'tools/project_work_items.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)
rows = []
evidence = ('2026-10-11 author requests all eight displayed team colors after noting Sentinel shield/outfit '
            'and Vanguard shape brightness differences; this is not source approval. '
            'art/team_heraldry/colors_r2/README.md and receipt.json show all four units and both Vanguard '
            'shield shapes with current source brightness unchanged. Five sheets, ten matched beauty/mask '
            'pairs, eighty views retain exact normal mattes and unmasked artwork. Source verdict, full '
            'paired export, production draw integration, installation and live QA remain pending; no game write.')
for item_id in ('U-HOP-12', 'U-SEN-11', 'U-VAN-15', 'U-ICO-12'):
    item = next(i for p in board['deliverables'] for i in p['items'] if i['id'] == item_id)
    assert item['status'] == 'open', (item_id, 'unexpected approval/status change')
    previous = dict(item)
    item['evidence'] = previous['evidence'] + ' ' + evidence
    old = json.dumps(previous, ensure_ascii=False, indent=2)
    new = json.dumps(item, ensure_ascii=False, indent=2)
    indent = '        '
    rows.append({'path': 'PROJECT_WORK_ITEMS.json', 'text': '',
                 'replace': [[indent + old.replace('\n', '\n' + indent), indent + new.replace('\n', '\n' + indent)]]})
    issue_path = ROOT / 'ISSUES.md'
    old_line = next(line for line in issue_path.read_text(encoding='utf-8').splitlines() if line.startswith('| ' + item_id + ' -'))
    new_line = next(line for line in renderer.render(board).decode().splitlines() if line.startswith('| ' + item_id + ' -'))
    rows.append({'path': 'ISSUES.md', 'text': '', 'replace': [[old_line, new_line]]})

claim = ('2026-10-11 Sol claims art/team_heraldry/colors_r2: author requests all eight native displayed '
         'team colors on Sentinel and both Vanguard shield shapes after noting shield/outfit and shape '
         'brightness differences. Include Hoplite and Icon Bearer for complete shared-rule review. '
         'Reuse frozen yellow_r1 neutral beauty/masks; do not change source materials or adopt other owners '
         'proposed Vanguard R140/R141. Source review only; approval/full bake remain pending; no game write.')
rows.extend([
    {'path': 'WORK_LOG.md', 'after': None, 'text': claim},
    {'path': 'WORK_LOG.md', 'after': None, 'text': '2026-10-11 Sol all-color heraldry source review complete: '
     'five sheets covering eight displayed team colors on Sentinel, Vanguard kite/triangular, Hoplite and '
     'Icon Bearer. Existing source brightness retained. Ten matched pairs/eighty views preserve normal '
     'alpha and fixed unmasked artwork; input PNGs unchanged. art/team_heraldry/colors_r2/README.md and '
     'receipt.json. Author further review pending, no full export/game write; other unit owners preserved.'},
    {'path': 'DESIGN.md', 'after': None, 'text': '2026-10-11 heraldry color review (author): Sentinel shield '
     'team field appears dark against its outfit; Vanguard kite and triangular shield brightness varies. '
     'Requested all displayed team colors on each before approval. art/team_heraldry/colors_r2 shows '
     'the unchanged source materials across all eight colors, with yellow artwork white and other '
     'artwork gold. This request does not approve full export or select a new brightness recipe.'}
])
commit_spec = {'whole': [p.relative_to(ROOT).as_posix() for p in HERE.iterdir() if p.is_file()], 'rows': rows}
(OUT / 'record_spec.json').write_text(json.dumps(commit_spec, indent=2) + '\n', encoding='utf-8')
(OUT / 'record_message.txt').write_text('art: show all native team colors for heraldry brightness review\n\nAgent: Sol (ChatGPT Codex)\n', encoding='utf-8')
subprocess.run([sys.executable, str(ROOT / 'tools/git/rowcommit.py'), str(ROOT),
                str(OUT / 'record_spec.json'), str(OUT / 'record_message.txt')], check=True)

# This shared file has historical CRLF outside its LF generated delivery section.
# Repair only our four row endings rather than normalize other owners' text.
path = ROOT / 'ISSUES.md'
original = path.read_bytes()
fixed = original
for item_id in ('U-HOP-12', 'U-SEN-11', 'U-VAN-15', 'U-ICO-12'):
    fixed, count = re.subn(rb'(?m)^(\| ' + item_id.encode() + rb' -[^\r\n]*)\r\n',
                           lambda m: m[1] + b'\n', fixed)
    assert count <= 1
if fixed != original:
    assert path.read_bytes() == original, 'Concurrent ledger edit; retry owned newline repair'
    path.write_bytes(fixed)
# Ensure all other rows already match before the mandated renderer can write.
subprocess.run([sys.executable, str(ROOT / 'tools/project_work_items.py')], check=True)
subprocess.run([sys.executable, str(ROOT / 'tools/project_work_items.py'), '--render'], check=True)
subprocess.run([sys.executable, str(ROOT / 'tools/project_work_items.py')], check=True)

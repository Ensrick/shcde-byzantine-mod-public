"""Commit the standard, source review and only four owned heraldry ledger rows."""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path('C:/CodexArtReviews/team_color_standard_r3')
board = json.loads((ROOT / 'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
spec = importlib.util.spec_from_file_location('owned_items_render', ROOT / 'tools/project_work_items.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)
rows = []
evidence = ('2026-10-11 author rejects R2 brightness and requests native Archer/Spearman color standard. '
            'art/UNIT_COLOR_STANDARD.md and art/team_heraldry/color_standard_r3/README.md document '
            'native palette/math, region-specific calibration and white shield/standard artwork on '
            'resolved yellow only; gold other teams and equipment metal preserved. Corrected source '
            'materials: Hoplite shield lower, Sentinel shield higher/bounded angular shading, Icon '
            'cloth/banner higher, Vanguard shield shapes calibrated under matched sprite lights. '
            'Current16 native pairs extracted read-only, six regions/all8 facings pass screening, '
            '40 protected gold/white mattes and 80 all-color views pass; auxiliary region raw Red '
            'differences retained and diagnostic labels bound to authoritative native Red/alpha. '
            'Self-reviewed images, source verdict pending. Full paired bake, runtime integration, '
            'installation and live acceptance remain pending; no game write, motion/geometry approvals preserved.')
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
    old_line = next(line for line in (ROOT / 'ISSUES.md').read_text(encoding='utf-8').splitlines() if line.startswith('| ' + item_id + ' -'))
    new_line = next(line for line in renderer.render(board).decode().splitlines() if line.startswith('| ' + item_id + ' -'))
    rows.append({'path': 'ISSUES.md', 'text': '', 'replace': [[old_line, new_line]]})

claim = ('2026-10-11 Sol claims art/team_heraldry/color_standard_r3 and docs/unit_color_standard: '
         'author rejects colors_r2 brightness (Icon Bearer dark, Hoplite shield bright, Sentinel '
         'shield dark, kite previews dark). Compare actual stock Archer/Spearman team pixels under '
         'native encoded-RGB shader, correct semantic source materials only, inspect controlled '
         'light/face normals for kite; establish reusable calibration and gold-artwork-white on '
         'displayed yellow standard. Preserve source approvals/motion and other owners files. '
         'Source candidate review, no game write.')
rows.extend([
    {'path': 'WORK_LOG.md', 'after': None, 'text': claim},
    {'path': 'WORK_LOG.md', 'after': None, 'text': '2026-10-11 Sol R3 native color standard and source '
     'calibration prepared: art/UNIT_COLOR_STANDARD.md plus art/team_heraldry/color_standard_r3. '
     'Fresh16 stock pairs pixel-exact prior extraction; unchanged current asset hash. Six separate '
     'regions pass native brightness guide and author change directions across8 facings; '
     '40 protected white/gold mattes and80 all-color views pass. Raw diagnostic Red discrepancy '
     'recorded, labels bound to actual mask Red/alpha, production mask unchanged. Five color sheets, '
     'stock comparison, before/after and80 red/yellow facing views self-inspected. Source verdict '
     'pending; no full atlas/runtime/game write. Four owned items remain open; other owners preserved.'},
    {'path': 'DESIGN.md', 'after': None, 'text': '2026-10-11 shared unit color standard (author): '
     'use native Archer/Spearman team parts to correct brightness and document repeatable color '
     'behavior. Gold shield and standard artwork becomes white on displayed yellow, gold on '
     'other colors; prior clarification excludes equipment metal/armor/fittings. '
     'art/UNIT_COLOR_STANDARD.md defines native palette/math and review workflow. R3 numeric '
     'brightness tolerances are screening guidance and corrected materials await visual verdict.'},
    {'path': 'art/ART_PROCESS.md', 'after': None, 'text': '\n## Shared team-color standard (2026-10-11)\n\n'
     'Use [UNIT_COLOR_STANDARD.md](UNIT_COLOR_STANDARD.md) for source materials, native RGB tint, '
     'mask contracts and stock Archer/Spearman calibration. Gold shield/standard artwork is '
     'white on resolved displayed yellow; equipment metal/armor/fittings retain gold. Review '
     'shield, cloth and banner separately across all eight team colors and native facings. '
     'Keep auxiliary region labels separate from production cutaway masks. Numeric screening '
     'and source images do not replace the author verdict before the full paired sprite bake '
     'or the later installed-version in-game verdict.'}
])
whole = [p.relative_to(ROOT).as_posix() for p in HERE.iterdir() if p.is_file() and p.suffix != '.pyc']
whole.append('art/UNIT_COLOR_STANDARD.md')
commit_spec = {'whole': whole, 'rows': rows}
(OUT / 'record_spec.json').write_text(json.dumps(commit_spec, indent=2) + '\n', encoding='utf-8')
(OUT / 'record_message.txt').write_text('art: standardize native team color and calibrate heraldry sources\n\nAgent: Sol (ChatGPT Codex)\n', encoding='utf-8')
subprocess.run([sys.executable, str(ROOT / 'tools/git/rowcommit.py'), str(ROOT),
                str(OUT / 'record_spec.json'), str(OUT / 'record_message.txt')], check=True)

# Preserve shared historical line endings; normalize our four generated rows only.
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
subprocess.run([sys.executable, str(ROOT / 'tools/project_work_items.py')], check=True)
subprocess.run([sys.executable, str(ROOT / 'tools/project_work_items.py'), '--render'], check=True)
subprocess.run([sys.executable, str(ROOT / 'tools/project_work_items.py')], check=True)

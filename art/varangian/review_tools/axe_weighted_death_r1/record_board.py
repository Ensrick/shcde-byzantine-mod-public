"""Render the board, committing only this task's derived Varangian row."""
import subprocess, sys
from pathlib import Path

R = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(R / 'art/varangian/review_tools/axe_overhead_r1'))
from safe_rows import commit

def owned_row(text):
    rows = [s for s in text.splitlines() if s.startswith('| U-VAR-02 -')]
    assert len(rows) == 1
    return rows[0]

old = owned_row(subprocess.check_output(
    ['git', '-C', str(R), 'show', 'HEAD:ISSUES.md'],
    text=True, encoding='utf-8'))
for args in [['--render'], []]:
    subprocess.run([sys.executable, str(R / 'tools/project_work_items.py'), *args], check=True)
path = R / 'ISSUES.md'
data = path.read_bytes()
new = owned_row(data.decode('utf-8'))
if old != new:
    assert data.count(new.encode()) == 1
    path.write_bytes(data.replace(new.encode(), old.encode(), 1))
    commit(R, {'rows': [{'path': 'ISSUES.md', 'text': '', 'replace': [[old, new]]}]},
           'record: track weighted Varangian axe death previews\n\nAgent: Sol (ChatGPT Codex)\n')
else:
    print('OWN_BOARD_ROW_ALREADY_CURRENT')

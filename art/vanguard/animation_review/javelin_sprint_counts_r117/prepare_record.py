"""Adapt complete-review bookkeeping, keeping earlier action approvals explicit."""
from pathlib import Path
HERE = Path(__file__).resolve().parent
s = (HERE.parent / 'javelin_walk_counts_r116/record.py').read_text(encoding='utf-8')
s = s.replace('R116', 'R117').replace('r116', 'r117').replace('walk', 'sprint')
s = s.replace('for i in (1, 2)', 'for i in (1,)')
s = s.replace('40-phase', '20-phase').replace('1330ms', '670ms').replace('all80 paired phases', 'all40 paired phases').replace('160 unit poses', '80 unit poses').replace('641 exact poses', '321 exact poses')
s = s.replace('R115 exact approval preserved', 'R116 exact approval preserved')
s = s.replace('Sprint, native export and game QA open.', 'Death count coverage, native export and game QA open.')
old = next(r for r in s.splitlines() if "('| Walk/run with javelin |'" in r)
new = "    ('| Walk/run with javelin |', '| Walk/run with javelin | 0–127 / 256–383 plus x alternates | R106 full-count gait and R116 reduced-count walk 3D-approved; R117 reduced-count sprint proposed after complete saved/material review | Native migration/export and game review remain |'),"
s = s.replace(old, new, 1)
old = next(r for r in s.splitlines() if r.startswith("item['evidence'] ="))
new = "item['evidence'] = 'R105/R114 relaxed and R108/R115 attentive full/reduced-count idles, corrected-grip R106 walk/sprint, R116 reduced-count walk and R111/R112/R113 full/reduced-count throws 3D-approved. R107 ranged-combat only; rejected R109/R110 preserved. R117 reduced-count sprint proposed after complete saved/material checks. Remaining reduced-count deaths, native export and game acceptance open.'"
s = s.replace(old, new, 1)
p = HERE / 'record.py'
assert not p.exists()
p.write_text(s, encoding='utf-8')
print('R117 scoped inspection recorder prepared.')

from pathlib import Path
import json
H=Path(__file__).resolve().parent
q=json.loads((H/'clearance_probe.json').read_text());values=sorted({r['offset_m'] for r in q['rows']});good=[v for v in values if all(not r['hard_contacts'] for r in q['rows'] if r['offset_m']==v)];assert good
offset=min(good);assert offset==.16
t=(H/'fit_b.py').read_text();assert t.count('board_offset_m=.10')==1;t=t.replace('board_offset_m=.10',f'board_offset_m={offset!r}').replace('R105B','R105C').replace('fit_b_receipt','fit_c_receipt');p=H/'fit_c.py';assert not p.exists();p.write_text(t)
for src,dst in [('render_fit_b.py','render_fit_c.py'),('check_fit.py','check_fit_c.py'),('render_action.py','render_action_c.py')]:
 t=(H/src).read_text().replace('fit_b','fit_c').replace('action_b','action_c').replace('R105B','R105C');p=H/dst;assert not p.exists();p.write_text(t)

"""Owned checkpoint replacement after complete collar-polygon diagnostics."""
from pathlib import Path
import ast
parent=Path(__file__).with_name('prepare_resumed_tracking_v3.py');code=parent.read_text();tree=ast.parse(code)
assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='note' for t in n.targets))
old=ast.get_source_segment(code,assignment)
note=(' Oct9 latest death-cloak checkpoint: collision_quality_v1 REJECTED140 with82 actual helmet intersections despite clearing130. '
 'Rigid120 collar input infeasible:39 fully fixed original polygons cross helmet at49 poses. '
 'Fresh feasible_shoulders_v1 releases77 neck supports and fixes43 original shoulder/back/clasp supports; '
 'all original120 target keys, initial V5 rest, refined geometry, body/action/gear and contact settings unchanged in reopened audits. '
 'This differs from the older rejected43-probe by its safe V5 rest, sole outer envelope and refined physical input. '
 'Native trial active, no complete review candidate. Evidence art/lord/varangian_base/death_cloak_r14/RESUMED_REPAIR.md and REJECTED_CONTACT_QUALITY_V1.json. '
 'Approved sources preserved; no sprites/export/install; U-LORD-02/03 remain open.')
code=code.replace('prepare_resumed_tracking_v2.py','prepare_resumed_tracking_v4.py');assert code.count(old)==1
code=code.replace(old,'note='+repr(note)).replace('resumed_tracking_rows_v3.json','resumed_tracking_rows_v5.json').replace('resumed_tracking_message_v3.txt','resumed_tracking_message_v5.txt')
a=code.index("rows.append(dict(path='WORK_LOG.md'");b=code.index('\n(out/',a)
code=code[:a]+"rows.append(dict(path='WORK_LOG.md',after=None,text='| 2026-10-09 | Sol Lord death cloak | Quality48 trial REJECTED140. Fully fixed120 polygon input infeasible at49 poses. New43 fixed shoulder/back/clasp trial active;77 neck bindings released. Saved settings/targets/design exact except selected weights; body/source approvals unchanged; no complete death candidate or game/desktop/export/install; U-LORD-02/03 open. |'))"+code[b:]
code=code.replace('docs(lord): replace owned checkpoint with controlled spring test status','docs(lord): record failed quality test and feasible attachment trial')
exec(compile(code,str(parent),'exec'),globals())

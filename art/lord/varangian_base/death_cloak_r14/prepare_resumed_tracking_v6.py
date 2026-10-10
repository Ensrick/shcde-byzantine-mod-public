"""Replace only owned latest Lord checkpoint; leave other chats' rows intact."""
from pathlib import Path
import ast
parent=Path(__file__).with_name('prepare_resumed_tracking_v3.py');code=parent.read_text();tree=ast.parse(code)
assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='note' for t in n.targets))
old=ast.get_source_segment(code,assignment)
note=(' Oct9 latest death-cloak checkpoint: feasible_shoulders_v1 REJECTED130 with12 helmet contacts. '
 'Current feasible_contact48_v1 combines43 rigid supports and48 contact iterations; actual saved setting-only/targets/selection audits pass. '
 'Warmup10/20/30/40 contacts0/59/804/65; native incomplete, no complete review candidate. '
 'New read-only initial self-contact check reproduces9 nonadjacent cloth crossings missed by body-only start checks. '
 'Separate bounded10mm initial-free-mantle fit under investigation;43 rigid attachments/lower cape/body/action/assets preserved. '
 'Evidence art/lord/varangian_base/death_cloak_r14/RESUMED_REPAIR.md and REJECTED_FEASIBLE_SHOULDERS_V1.json. '
 'No sprites/export/install or author-approval change; U-LORD-02/03 open.')
code=code.replace('prepare_resumed_tracking_v2.py','prepare_resumed_tracking_v5.py');assert code.count(old)==1
code=code.replace(old,'note='+repr(note)).replace('resumed_tracking_rows_v3.json','resumed_tracking_rows_v6.json').replace('resumed_tracking_message_v3.txt','resumed_tracking_message_v6.txt')
a=code.index("rows.append(dict(path='WORK_LOG.md'");b=code.index('\n(out/',a)
code=code[:a]+"rows.append(dict(path='WORK_LOG.md',after=None,text='| 2026-10-09 | Sol Lord death cloak | Shoulder43-only REJECTED130. Combined contact48 trial active; setup/targets audited, action incomplete. Starting cloth has9 nonadjacent self-crossings; bounded initial free-fabric fit active. Protected sources and prior approvals intact; no desktop/game/export/install; U-LORD-02/03 open. |'))"+code[b:]
code=code.replace('docs(lord): replace owned checkpoint with controlled spring test status','docs(lord): preserve failed support test and investigate initial cloth crossings')
exec(compile(code,str(parent),'exec'),globals())

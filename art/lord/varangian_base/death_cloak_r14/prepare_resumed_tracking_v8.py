"""Owned Lord checkpoint replacement: actual new topology/controller proof."""
from pathlib import Path
import ast
parent=Path(__file__).with_name('prepare_resumed_tracking_v3.py');code=parent.read_text();tree=ast.parse(code)
assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='note' for t in n.targets));old=ast.get_source_segment(code,assignment)
note=(' Oct9 latest death-cloak checkpoint: self_clear_rest_v2 REJECTED140 with4 raw helmet contacts after clearing130. '
 'Actual same raw positions clear initial triangles but deformed quad splits add366 triangles and create all4 contacts. Explicit fixed triangle surface clears raw/full2mm shell on old failing140 without moving points. '
 'Mesh rebuild V1 fails weights; V2 restores groups but loses active action slot (actual768 target audit fails1.864m); V3 restores exact slot. '
 'Current full native explicit_triangles_v3 active. Actual saved topology/keys/all groups/controller/UV/material mapping and evaluated43 targets768 times pass (maximum0.146micrometres); protected source hashes intact. '
 'Evidence art/lord/varangian_base/death_cloak_r14/EXPLICIT_TRIANGLE_INPUT_CHECKPOINT_V1.json and RESUMED_REPAIR.md. '
 'New interior edges change spring topology; full native/saved/visual review pending, no complete new death yet. No sprites/export/install; U-LORD-02/03 open.')
code=code.replace('prepare_resumed_tracking_v2.py','prepare_resumed_tracking_v7.py');assert code.count(old)==1
code=code.replace(old,'note='+repr(note)).replace('resumed_tracking_rows_v3.json','resumed_tracking_rows_v8.json').replace('resumed_tracking_message_v3.txt','resumed_tracking_message_v8.txt')
a=code.index("rows.append(dict(path='WORK_LOG.md'");b=code.index('\n(out/',a)
code=code[:a]+"rows.append(dict(path='WORK_LOG.md',after=None,text='| 2026-10-09 | Sol Lord death cloak | Self-clear cloth fails140: deformed quad diagonals create4 helmet contacts absent under initial triangles. Explicit surface same-frame regression passes. Preserved all groups/keys and repaired lost action slot; actual native topology/UV/controller plus768 evaluated43 targets verified. Full explicit_triangles_v3 solve active; no completed/action-approved death, game/desktop/export/install; U-LORD-02/03 open. |'))"+code[b:]
code=code.replace('docs(lord): replace owned checkpoint with controlled spring test status','docs(lord): record actual cloth surface and controller regressions')
exec(compile(code,str(parent),'exec'),globals())

"""Update only owned checkpoint note, preserving concurrent rows and history."""
from pathlib import Path
import ast
parent=Path(__file__).with_name('prepare_resumed_tracking_v3.py')
code=parent.read_text();tree=ast.parse(code)
assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='note' for t in n.targets))
old=ast.get_source_segment(code,assignment)
note=(' Oct9 latest death-cloak checkpoint: refined_spring_v1 REJECTED130 with22 actual visible helmet intersections; '
 'no complete death/replay or author-review proposal. Source body/action/gear and approved clips preserved. '
 'Helmet-only convex core rejected921 unsafe target samples; all six proposed rear collar bindings unsafe on both neck/chest trajectories, no physics launched for either. '
 'Current collision_quality_v1 tests only collision-solving iterations12 to48 on the safe refined spring input; no rejected core/bindings, no output edits. '
 'Sources in art/lord/varangian_base/death_cloak_r14/RESUMED_REPAIR.md and REJECTED_REFINED_SPRING_V1.json. '
 'No sprites/export/install; U-LORD-02/03 remain open, native/complete visual review pending.')
code=code.replace("prepare_resumed_tracking_v2.py","prepare_resumed_tracking_v3.py")
assert code.count(old)==1;code=code.replace(old,'note='+repr(note))
code=code.replace('resumed_tracking_rows_v3.json','resumed_tracking_rows_v4.json').replace('resumed_tracking_message_v3.txt','resumed_tracking_message_v4.txt')
start=code.index("rows.append(dict(path='WORK_LOG.md'")
end=code.index("\n(out/",start)
code=code[:start]+"rows.append(dict(path='WORK_LOG.md',after=None,text='| 2026-10-09 | Sol Lord death cloak | Spring test REJECTED130; filled helmet and extra collar-bind inputs unsafe and not simulated. New bounded collision-quality-only test12->48 active. Preserved approved sources; no complete death candidate yet; U-LORD-02/03 open; no game/desktop/export/install. |'))"+code[end:]
code=code.replace('docs(lord): replace owned checkpoint with controlled spring test status','docs(lord): record rejected cloak studies and collision-quality trial')
exec(compile(code,str(parent),'exec'),globals())

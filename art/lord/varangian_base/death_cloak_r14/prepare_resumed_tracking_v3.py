"""Replace only this chat's latest checkpoint note; preserve all other evidence."""
from pathlib import Path
import ast,json
here=Path(__file__).parent;repo=here.parents[3];out=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
tree=ast.parse((here/'prepare_resumed_tracking_v2.py').read_text())
old_note=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='note' for t in n.targets))
note=(' Oct9 latest death-cloak checkpoint: sole double-surface proxy REJECTED250; exact outer envelope REJECTED180. '
 'Local174-vertex collar refinement REJECTED140. Lower-mass-only retry STOPPED_INCOMPLETE during unstable warmup90; '
 'no complete death/replay saved. Fresh refined_spring_v1 retains .05 mass and changes only goalspring1 to50; '
 'official pin_stiffness/goal_spring aliases verified in reopened actual RNA, all other settings/targets/rest rig equal. '
 'Actual evaluated120 targets match768 poses; warmup clasp drift about2-3mm instead of prior17-109mm. '
 'Native complete fall active, not review-ready or approved. Sourcesa0e1f016 and '
 'art/lord/varangian_base/death_cloak_r14/RESUMED_REPAIR.md. Original approved scenes preserved; no sprites/export/install; U-LORD-02/03 open.')
rows=[]
issues=(repo/'ISSUES.md').read_text(encoding='utf-8')
for identity in ['U-LORD-02','U-LORD-03']:
 matches=[l for l in issues.splitlines() if l.startswith('| '+identity+' -')];assert len(matches)==1
 old=matches[0];assert old.count(old_note)==1 and old.split('|')[2].strip()=='open'
 rows.append(dict(path='ISSUES.md',after=None,text='',replace=[[old,old.replace(old_note,note)]]))
raw=(repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8');data=json.loads(raw)
def walk(value):
 if isinstance(value,dict):
  yield value
  for child in value.values():yield from walk(child)
 elif isinstance(value,list):
  for child in value:yield from walk(child)
for identity in ['U-LORD-02','U-LORD-03']:
 matches=[v for v in walk(data) if v.get('id')==identity];assert len(matches)==1
 old=matches[0]['evidence'];assert old.count(old_note)==1
 old_json=json.dumps(old,ensure_ascii=False);assert raw.count(old_json)==1
 rows.append(dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[old_json,json.dumps(old.replace(old_note,note),ensure_ascii=False)]]))
rows.append(dict(path='WORK_LOG.md',after=None,text='| 2026-10-09 | Sol Lord death cloak | CHECKPOINT: local refinement rejected140; lighter mass stopped unstable warmup90. New controlled goalspring1->50 test on stable mass active, setup/ownership/768 evaluated targets verified. Sourcesa0e1f016; no complete death yet; U-LORD-02/03 open; no game/desktop/export/install. |'))
(out/'resumed_tracking_rows_v3.json').write_text(json.dumps(dict(whole=[],rows=rows),ensure_ascii=False,indent=2))
(out/'resumed_tracking_message_v3.txt').write_text('docs(lord): replace owned checkpoint with controlled spring test status\n\nAgent: Sol (ChatGPT Codex)\n')
print('Prepared owned checkpoint replacement only.')

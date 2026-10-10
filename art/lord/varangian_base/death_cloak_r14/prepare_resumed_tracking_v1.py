"""Prepare row-owned tracking replacements; rowcommit applies to HEAD/index/work."""
from pathlib import Path
import json
here=Path(__file__).parent;repo=here.parents[3]
out=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
note=(' Resumed Oct9 death-cloak repair: original approved death/R13 idle/diagonal source hashes unchanged. '
 'Whole initial 2mm shell torso/clasp intersections reproduced; free-mantle-only 3D rest fit clears initial shell, '
 '120 anchors/lower cape exact, max24.104mm rest displacement. Fitted native still REJECTED140 with102 helmet pairs. '
 'Elastic .999 supports reduce140 to8 helmet pairs but fail; clasp drift24.014mm. Deformed-quad diagnostic corrected '
 'and reproduces8 pairs; rest-pose tessellation had incorrectly found0. Quality-only48-step elastic trial running, '
 'not a completed candidate. Frozen sources/failures and scope in art/lord/varangian_base/death_cloak_r14/RESUMED_REPAIR.md '
 '(source59d025f3). U-LORD-02/03 remain open; no review-ready death movie/sprites/export/install.')
rows=[]
issues=(repo/'ISSUES.md').read_text(encoding='utf-8')
for identity in ['U-LORD-02','U-LORD-03']:
 lines=[l for l in issues.splitlines() if l.startswith('| '+identity+' -')]
 assert len(lines)==1
 old=lines[0];parts=old.split('|');assert len(parts)==6 and parts[2].strip()=='open'
 parts[3]=parts[3].rstrip()+note+' '
 rows.append(dict(path='ISSUES.md',after=None,text='',replace=[[old,'|'.join(parts)]]))
path=repo/'PROJECT_WORK_ITEMS.json';raw=path.read_text(encoding='utf-8');data=json.loads(raw)
def walk(value):
 if isinstance(value,dict):
  yield value
  for child in value.values():yield from walk(child)
 elif isinstance(value,list):
  for child in value:yield from walk(child)
for identity in ['U-LORD-02','U-LORD-03']:
 matches=[v for v in walk(data) if v.get('id')==identity];assert len(matches)==1
 old=matches[0]['evidence'];new=old+note
 old_json=json.dumps(old,ensure_ascii=False);new_json=json.dumps(new,ensure_ascii=False)
 assert raw.count(old_json)==1
 rows.append(dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[old_json,new_json]]))
rows.append(dict(path='WORK_LOG.md',after=None,text='| 2026-10-09 | Sol Lord death cloak | CHECKPOINT: initial shell fit verified, complete native still fails helmet contacts; elastic trial reduces contacts but is rejected. Quality-only48-step retry active. Source59d025f3; approved scenes hash-preserved. No game/desktop/export/install; U-LORD-02/03 open. |'))
(out/'resumed_tracking_rows_v1.json').write_text(json.dumps(dict(whole=[],rows=rows),ensure_ascii=False,indent=2))
(out/'resumed_tracking_message_v1.txt').write_text('docs(lord): record scoped resumed death-cloak failures and active trial\n\nAgent: Sol (ChatGPT Codex)\n')
print('Prepared owned Lord rows only; no shared file rewritten.')

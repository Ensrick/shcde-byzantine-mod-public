"""Row-owned checkpoint of the rejected double-surface proxy and current test."""
from pathlib import Path
import json
here=Path(__file__).parent;repo=here.parents[3]
out=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
note=(' Oct9 later checkpoint:48-step elastic and3mm head-margin attempts rejected by actual2mm rendered-shell helmet contacts. '
 'Sole thicker-proxy/V5-rest trial also REJECTED250 with252 helmet pairs. Private proxy has two nested positive closed surfaces; '
 'one redundant inner surface removed in fresh outer_guard_v1. Exact retained outer envelope covers2606 source samples; '
 '120 nominal attachments remain outside with5.881mm minimum clearance at649 times. Saved ownership/444-goal equivalence pass. '
 'Native full fall still active, not a completed or review-ready candidate. Sources/failures8c66040; '
 'art/lord/varangian_base/death_cloak_r14/RESUMED_REPAIR.md. No sprites/export/install; U-LORD-02/03 remain open.')
rows=[]
issues=(repo/'ISSUES.md').read_text(encoding='utf-8')
for identity in ['U-LORD-02','U-LORD-03']:
 matches=[l for l in issues.splitlines() if l.startswith('| '+identity+' -')];assert len(matches)==1
 old=matches[0];parts=old.split('|');assert len(parts)==6 and parts[2].strip()=='open'
 parts[3]=parts[3].rstrip()+note+' '
 rows.append(dict(path='ISSUES.md',after=None,text='',replace=[[old,'|'.join(parts)]]))
raw=(repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8');data=json.loads(raw)
def walk(value):
 if isinstance(value,dict):
  yield value
  for child in value.values():yield from walk(child)
 elif isinstance(value,list):
  for child in value:yield from walk(child)
for identity in ['U-LORD-02','U-LORD-03']:
 matches=[v for v in walk(data) if v.get('id')==identity];assert len(matches)==1
 old=matches[0]['evidence'];old_json=json.dumps(old,ensure_ascii=False);assert raw.count(old_json)==1
 rows.append(dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[old_json,json.dumps(old+note,ensure_ascii=False)]]))
rows.append(dict(path='WORK_LOG.md',after=None,text='| 2026-10-09 | Sol Lord death cloak | CHECKPOINT: double-surface sole helmet proxy rejected250; exact outer-envelope-only native test active. Saved setup/goal/ownership gates pass; no complete action yet. Sources8c66040; U-LORD-02/03 open; no game/desktop/export/install. |'))
(out/'resumed_tracking_rows_v2.json').write_text(json.dumps(dict(whole=[],rows=rows),ensure_ascii=False,indent=2))
(out/'resumed_tracking_message_v2.txt').write_text('docs(lord): checkpoint nested collider diagnosis and scoped native trial\n\nAgent: Sol (ChatGPT Codex)\n')
print('Prepared fresh owned rows only.')

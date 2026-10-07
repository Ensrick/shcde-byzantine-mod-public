"""Keep the author's accepted combat-stance role separate from idle approval."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent
m=json.loads((HERE/'manifest.json').read_text());assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
verdict={'date':'2026-10-07','author_quote':"He doesn't need to have his javelin raised that much, but that's a good combat stance for ranged attacks. The alert stance is idle, but paying attention",'scene':m['scene'],'sha256':m['sha256'],'review_commit':'af5f1b28','state':'RETAINED_RANGED_COMBAT_STANCE','scope':'Author accepts raised pose as a ranged-combat stance reference, not alert idle. Full native ranged action/transitions and installation remain unapproved. Preserve scene; prepare lowered attentive R108 separately.'}
(HERE/'role_verdict.json').write_text(json.dumps(verdict,indent=2)+'\n');m.update(status='RETAINED as author-selected ranged combat stance reference; rejected for alert-idle role, lowered R108 replaces idle candidate; no export/install.',role_verdict='role_verdict.json');(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
p=HERE/'media_review.json';media=json.loads(p.read_text());media.update(state=verdict['state'],author_review=verdict);p.write_text(json.dumps(media,indent=2)+'\n')
p=AR/'CURRENT_REVIEW.json';current=json.loads(p.read_text());current['javelin_alert_idle_r107'].update(status=m['status'],author_review='accepted_pose_for_ranged_combat_not_alert_idle',role_verdict='javelin_alert_r107/role_verdict.json');current['javelin_ranged_combat_stance_r107']={**current['javelin_alert_idle_r107'],'role':'Ranged combat stance reference only; no full-action or native-routing approval'};p.write_text(json.dumps(current,indent=2)+'\n')
print('R107 role verdict recorded without claiming alert-idle approval.')

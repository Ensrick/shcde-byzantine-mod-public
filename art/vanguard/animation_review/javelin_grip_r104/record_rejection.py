"""Record the author rejection without changing its saved scene or review media."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent
quote="That's not what I recall the javelin grip looking like. Something got messed up with the shield arm"
verdict={'status':'REJECTED','author_quote':quote,'scene_sha256':'0a1ee9c78dca40b1f5be08bf005f308d8ee3e3721da67ae057e3e7b846175860','review_commit':'1da142c6','reason':'Shield arm and spare-javelin grip differ from the approved assembly. Previous sampled clearance and channel-preservation checks did not establish the correct grip.'}
(AR/'javelin_idle_r103/rejection.json').write_text(json.dumps(verdict,indent=2)+'\n')
for name in ('manifest.json','manifest_javelin3.json'):
    path=AR/'javelin_idle_r103'/name;m=json.loads(path.read_text());m.update(status='REJECTED by author: shield arm and javelin grip differ from approved assembly. Saved candidate and media preserved; correction R104 in progress.',author_review='rejected_shield_arm_javelin_grip',rejection='rejection.json');path.write_text(json.dumps(m,indent=2)+'\n')
for count in (1,2):
    path=AR/'javelin_idle_r103'/f'manifest_javelin{count}.json';m=json.loads(path.read_text());m.update(status='Prepared copy inheriting the REJECTED R103 fit; no approval/export/install.',rejection='rejection.json');path.write_text(json.dumps(m,indent=2)+'\n')
path=AR/'javelin_idle_r103/media_review.json';media=json.loads(path.read_text());media.update(state='REJECTED',author_review='rejected_shield_arm_javelin_grip',rejection='rejection.json',historical_agent_review_notice='Original phase inspection text is retained as diagnostic history; author subsequently rejected the shield-arm/grip assembly.');path.write_text(json.dumps(media,indent=2)+'\n')
path=AR/'CURRENT_REVIEW.json';c=json.loads(path.read_text());c['javelin_relaxed_idle_r103'].update(status=verdict['reason']+' REJECTED; preserved as diagnostic history. R104 correction in progress.',author_review='rejected_shield_arm_javelin_grip',author_quote=quote,rejection='javelin_idle_r103/rejection.json');path.write_text(json.dumps(c,indent=2)+'\n')

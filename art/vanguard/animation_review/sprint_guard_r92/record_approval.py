"""Record the author's explicit approval without changing the frozen scene."""
import json,hashlib
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
m=read(HERE/'manifest.json');assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
e=dict(status='accepted_complete_sprint',author_quote="That's good. Next animation",scene_sha256=m['sha256'],review_commit='88e75a6a',recorded_utc=datetime.now(timezone.utc).isoformat(),scope='Displayed complete R92 sprint motion/carry only; no native migration, export or in-game acceptance inferred.')
write(HERE/'approval.json',e)
m.update(author_review=e['status'],author_review_evidence=e['author_quote'],status='Author-approved complete R92 sprint preview; native migration/export and in-game review remain pending.');write(HERE/'manifest.json',m)
p=HERE.parent/'CURRENT_REVIEW.json';d=read(p);d['sword_sprint_review_r92'].update(author_review=e['status'],author_review_evidence=e['author_quote'],status=m['status'])
d['running_animation_direction']['status']='Complete R92 sprint preview approved; source and R90 walk protected. Ladder climb is the next review.'
d['sword_walk_review_r90']['status']='Author-approved complete R90 walking preview; native migration/export and in-game review remain pending.'
write(p,d)
p=REPO/'art/reference_workflow/cases/vanguard-sprint-guard-r92/case.json';d=read(p);d['author_review']=e;write(p,d)
(HERE/'DESIGN.md').write_text('# R92 sprint approval\n\nAuthor: "That\'s good. Next animation". The complete four-angle R92 sprint is approved at scene SHA256 '+m['sha256']+'. Preserve its reduced torso lean, steadier guarded shield, sword-arm swing and stride. Next action: current-model ladder climb with shield on back and sword sheathed. Native integration and in-game acceptance remain separate.\n')
(REPO/'art/reference_workflow/cases/vanguard-sprint-guard-r92/NEXT.md').write_text('# R92 approved\n\nComplete sprint preview approved; preserve the scene and action. Next: Vanguard ladder climb. No native migration, sprite export or installation performed.\n')
print('R92 full sprint approval recorded against exact scene hash.')

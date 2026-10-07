"""Record the author's rejection of R104 without editing saved art."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent;OLD=AR/'javelin_grip_r104'
quote="Still seems like the point at which he holds the javelns has changed, one isn't even in his hand. Was it always messed up?"
m=json.loads((OLD/'manifest.json').read_text())
rejection={'state':'REJECTED','date':'2026-10-07','author_quote':quote,'sha256':m['sha256'],'review_commit':'22270387','reason':'Original source assembly also misplaces actual shaft geometry. Object-origin preservation did not establish grasp. R105 measures actual wood axes and corrects rigid mounts only.'}
(OLD/'rejection.json').write_text(json.dumps(rejection,indent=2)+'\n')
m['status']='REJECTED by author; one spare outside grip. See rejection.json and ../javelin_palm_r105/.'
(OLD/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
media=json.loads((OLD/'media_review.json').read_text());media.update(state='REJECTED',author_review=rejection)
(OLD/'media_review.json').write_text(json.dumps(media,indent=2)+'\n')
p=AR/'CURRENT_REVIEW.json';current=json.loads(p.read_text());current['javelin_relaxed_idle_r104'].update(status='REJECTED',author_quote=quote,rejection='javelin_grip_r104/rejection.json');p.write_text(json.dumps(current,indent=2)+'\n')

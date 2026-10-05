"""Record accepted walk and prepare inspectable source sequences."""
import json
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
p=HERE.parent/'walk_r90/manifest.json';m=read(p)
m['author_review']='accepted_complete_walk';m['author_review_evidence']='Good! Next! (author response to four-angle R90 complete walk preview)';write(p,m)
p=HERE.parent/'CURRENT_REVIEW.json';d=read(p);d['sword_walk_review_r90'].update(author_review=m['author_review'],author_review_evidence=m['author_review_evidence']);write(p,d)
p=REPO/'art/reference_workflow/cases/vanguard-walk-r90/case.json';d=read(p);d['author_review'].update(status=m['author_review'],evidence=m['author_review_evidence']);write(p,d)
(p.parent/'NEXT.md').write_text('# Accepted Vanguard R90 walk\n\nAuthor accepted the full loop: "Good! Next!" Sprint is the next review; no native migration or installation performed.\n')
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-sprint-r91');out.mkdir(parents=True,exist_ok=True)
donor=REPO/'art/reference_workflow/cases/vanguard-sprint-r91/donor/frames/Sprint_Loop'
for view in ('front','right','rear','left','quarter'):
 sheet=Image.new('RGB',(320*7,350*3),(40,40,40))
 for i in range(21):
  im=Image.open(donor/f'{view}_{i:04d}.png').convert('RGB');sheet.paste(im,(i%7*320,i//7*350));ImageDraw.Draw(sheet).text((i%7*320+8,i//7*350+325),f'{view}: {i}/20',fill='white')
 sheet.save(out/f'donor_{view}_complete.jpg',quality=93)
print('Recorded full-walk approval; 105 source-view frames available for review.')

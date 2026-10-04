import sys,json,hashlib
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/shoot_forearm_r79'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
proof=json.loads((OUT/'proof_receipt.json').read_text());assert len(proof['images'])==48
for row in proof['images']:
 p=OUT/row['path'];assert sha(p)==row['sha256'];assert Image.open(p).size==(512,512)
for p,h in proof['source_hashes'].items():assert sha(Path(p))==h
sheet=Image.new('RGB',(1024,548),media.BG)
for i,label in enumerate(('before','after')):sheet.paste(media.panel(OUT/'_frames/proof'/f'{label}_45_uncovered_quarter.png',label.capitalize()+' / arm uncovered / 1.47s'),(i*512,0))
sheet.save(OUT/'arm_before_after.jpg',quality=96)
sheet=Image.new('RGB',(1536,4*548),media.BG)
for row,phase in enumerate((33,45,57,85)):
 for mode,vertical in [('uncovered',0),('equipped',274)]:
  for col,view in enumerate(('front','left_side','quarter')):
   for j,label in enumerate(('before','after')):sheet.paste(media.panel(OUT/'_frames/proof'/f'{label}_{phase}_{mode}_{view}.png',f'{label} {view} {(phase-1)/30:.2f}s',256),(col*512+j*256,row*548+vertical))
sheet.save(OUT/'all_anatomical_views.jpg',quality=94)
(OUT/'proof_verification.json').write_text(json.dumps(dict(images_verified=48,source_hashes_verified=True,composer_sha256=sha(Path(__file__)),matched_phases=[33,45,57,85],views=['front','left_side','quarter'],shield_hidden_render_only=True,composite_hashes={p:sha(OUT/p) for p in ['arm_before_after.jpg','all_anatomical_views.jpg']},author_review='pending'),indent=2))

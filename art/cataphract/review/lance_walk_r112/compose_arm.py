"""Layout original complete arm-chain proofs; do not repaint the native images."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=json.loads((H/'arm_proof_receipt_A.json').read_text())
for row in rec['native_frames']:assert sha(R/row['path'])==row['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18);rows=[]
for phase in rec['native_phases']:
 sheet=Image.new('RGB',(1840,600),(44,46,50));draw=ImageDraw.Draw(sheet)
 for i,view in enumerate(['arm_front','arm_side','arm_quarter','arm_unobstructed']):
  raw=Image.open(W/'arm_proof_A'/view/f'p{phase:03d}.png').convert('RGBA');image=Image.new('RGBA',raw.size,(44,46,50,255));image.alpha_composite(raw)
  sheet.paste(image.convert('RGB').resize((460,564),Image.Resampling.LANCZOS),(i*460,30));draw.text((i*460+6,6),f'{view.replace("arm_","")} / {phase/40:.2f}s',font=font,fill='white')
 dest=H/f'lance_arm_phase_{phase:03d}.jpg';assert not dest.exists();sheet.save(dest,quality=95);rows.append({'path':dest.relative_to(R).as_posix(),'sha256':sha(dest),'native_phase':phase})
(H/'arm_proof_media_receipt.json').write_text(json.dumps({'candidate_sha256':rec['candidate_sha256'],'images':rows,'method':'Actual native Cycles arm proofs; layout/downsampling/captions only.'},indent=2)+'\n',encoding='utf8')
print('R112 complete arm-chain proof layouts prepared.')

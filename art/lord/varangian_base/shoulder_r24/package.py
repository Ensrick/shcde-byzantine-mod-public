"""Package actual R24 pixels; do not manufacture author approval."""
import json,hashlib,shutil
from pathlib import Path
from PIL import Image,ImageDraw
own=Path(__file__).resolve().parent;root=Path('C:/CodexArtBackups/lord-varangian/shoulder_r24');dest=Path('C:/Users/danjo/Downloads/Lord_Left_Shoulder_R24');dest.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();audit=json.loads((root/'audit_v1/audit.json').read_text());media={}
for view,folder in [('left_quarter','loop_quarter_v1'),('left_side','loop_side_v1')]:
 paths=sorted((root/folder).glob('frame_*.png'));assert len(paths)==60
 receipt=json.loads((root/folder/'receipt.json').read_text());assert receipt['candidate_sha256']==audit['candidate_sha256']
 images=[Image.open(p).convert('RGB') for p in paths];pal=[im.quantize(colors=256) for im in images];duration=[round((i+1)*1000/30/10)*10-round(i*1000/30/10)*10 for i in range(60)];gif=dest/(view+'.gif');pal[0].save(gif,save_all=True,append_images=pal[1:],duration=duration,loop=0,disposal=2,optimize=False);assert Image.open(gif).n_frames==60
 sheet=Image.new('RGB',(1680,2080),(35,35,35));draw=ImageDraw.Draw(sheet)
 for i,im in enumerate(images):
  x=i%8*210;y=i//8*260;small=im.resize((200,229));sheet.paste(small,(x+5,y+25));draw.text((x+5,y+5),str(240+i*2),fill='white')
 sp=dest/(view+'_all_frames.png');sheet.save(sp);media[view]=dict(gif=str(gif),gif_sha256=sha(gif),sheet=str(sp),sheet_sha256=sha(sp),frames=60,fps=30,render_hashes={p.name:sha(p) for p in paths})
for p in (root/'stills_v1').glob('*.png'):shutil.copy2(p,dest/p.name)
shutil.copy2(root/'diagnosis_v1/normal.png',dest/'before_left_shoulder.png')
for p in own.glob('*.py'):p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
failed=dict(author_report="There's some strange clipping on the left shoulder",source=audit['source'],source_sha256=audit['source_sha256'],failure='Original jacket, duplicate red donor upper sleeve and chest armor visibly interpenetrate at the actual left shoulder.',diagnosis=str(root/'diagnosis_v1'),failed_trial=str(root/'layers_v1/A_remove_jacket_sleeves.blend'),scope='3D review only; no new game installation or launch.')
(own/'REJECTED_R23_SHOULDER.json').write_text(json.dumps(failed,indent=2)+'\n')
review=dict(status='PROPOSED shoulder correction; author review pending',audit=audit,layer_regression=json.loads((root/'layer_regression_v1/regression.json').read_text()),media=media,stills={p.name:sha(p) for p in dest.glob('*.png') if 'all_frames' not in p.name},recipes={p.name:sha(p) for p in own.glob('*.py')},remaining='Original cape replay retained. Actual original jacket/cape611 and bracer/cape97 maximum triangle contacts remain; duplicate donor upper-sleeve/cape contacts are now0. This correction does not certify complete cloth or any other Lord action.',installation='No sprite export, installation, game launch or desktop control.')
(own/'PROPOSED_REVIEW.json').write_text(json.dumps(review,indent=2)+'\n');shutil.copy2(own/'PROPOSED_REVIEW.json',dest/'Review.json');print(dest)

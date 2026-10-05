"""Arrange actual Cycles frames; do not repaint or modify the model pixels."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image,ImageDraw,ImageFont,ImageChops
ROOT=Path(__file__).resolve().parent;HERE=ROOT/sys.argv[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
meta=json.loads((HERE/'manifest.json').read_text());checks=json.loads((HERE/'verification.json').read_text())
assert sha(HERE/'Lord_R12_Articulated_Skirt.blend')==checks['candidate_sha256']==meta['candidate_sha256']
assert sha(ROOT/'verify.py')==checks['script_sha256']
receipts=[]
for folder in [ROOT/'before',HERE]:
 receipt=json.loads((folder/'render.json').read_text());assert receipt['script_sha256']==sha(ROOT/'render.py')
 assert receipt['scene_sha256']==(meta['source_sha256'] if folder.name=='before' else meta['candidate_sha256'])
 for name,h in receipt['images'].items():assert sha(folder/'frames'/(name+'.png'))==h
 receipts.append(receipt)
demo=json.loads((HERE/'demo_render.json').read_text());assert demo['candidate_sha256']==meta['candidate_sha256']
assert demo['script_sha256']==sha(ROOT/'render_demo.py') and demo['motion_helper_sha256']==sha(ROOT/'motion_checks.py')
for frame in demo['frames']:assert sha(HERE/'demo'/frame['file'])==frame['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22);background=(39,42,43);ink=(237,232,220)
def paste(canvas,path,position):
 image=Image.open(path).convert('RGBA');canvas.paste(image,position,image)
comparison=Image.new('RGB',(1320,596),background);draw=ImageDraw.Draw(comparison)
for i,(folder,label) in enumerate([(ROOT/'before','Before — frozen skirt'),(HERE,'After — follows hips and thighs')]):
 draw.text((i*660+16,12),label,font=font,fill=ink);paste(comparison,folder/'frames/skirt_front.png',(i*660,46))
comparison.save(HERE/'skirt_comparison.png')
angles=Image.new('RGB',(2160,723),background);draw=ImageDraw.Draw(angles)
for i,(name,label) in enumerate([('front','Front'),('quarter','Three-quarter'),('side','Side'),('back','Back')]):
 draw.text((i*540+16,12),label,font=font,fill=ink);paste(angles,HERE/'frames'/(name+'.png'),(i*540,48))
angles.save(HERE/'skirt_angles.png')
frames=[];sheet=Image.new('RGB',(1920,1212),background);sheet_draw=ImageDraw.Draw(sheet)
for i,item in enumerate(demo['frames']):
 frame=Image.new('RGB',(480,606),background);draw=ImageDraw.Draw(frame)
 draw.text((12,12),'Skirt attachment test',font=font,fill=ink);paste(frame,HERE/'demo'/item['file'],(0,46));frames.append(frame)
 sheet.paste(frame,((i%4)*480,(i//4)*606))
frames[0].save(HERE/'skirt_follow.gif',save_all=True,append_images=frames[1:],duration=170,loop=0,disposal=2)
assert sum(ImageChops.difference(frames[0],frame).getbbox() is not None for frame in frames[1:])>=4,'demo pixels did not move'
encoded=Image.open(HERE/'skirt_follow.gif');assert encoded.n_frames>=5,'GIF collapsed to a static image'
sheet.save(HERE/'demo_contact_sheet.png')
names=['skirt_comparison.png','skirt_angles.png','skirt_follow.gif','demo_contact_sheet.png']
(HERE/'review.json').write_text(json.dumps({'candidate_sha256':meta['candidate_sha256'],'source_sha256':meta['source_sha256'],'script_sha256':sha(Path(__file__)),
 'verification_sha256':sha(HERE/'verification.json'),'render_receipts':receipts,'demo_receipt':demo,'outputs':{n:sha(HERE/n) for n in names},
 'encoded_gif_frames':encoded.n_frames,'method':'labels/layout and GIF encoding only; actual saved-scene Cycles pixels'},indent=2))
print('## Skirt review ready',str(HERE/'skirt_comparison.png'),str(HERE/'skirt_follow.gif'))

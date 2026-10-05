"""Assemble untouched Blender views with labels; no paint or AI alteration."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
try:font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',21)
except OSError:font=ImageFont.load_default()
def sheet(names,labels,target):
 images=[Image.open(HERE/'frames'/n).convert('RGB') for n in names]
 w=max(im.width for im in images);h=max(im.height for im in images)
 canvas=Image.new('RGB',(w*len(images),h+48),(32,34,35));draw=ImageDraw.Draw(canvas)
 for i,(im,label) in enumerate(zip(images,labels)):
  canvas.paste(im,(w*i+(w-im.width)//2,48));draw.text((w*i+16,11),label,font=font,fill=(235,235,230))
 canvas.save(HERE/target)
 return {'output':target,'sha256':sha(HERE/target),'inputs':{n:sha(HERE/'frames'/n) for n in names},'pixel_edits':'none; labeled composition only'}
records=[sheet(['front.png','quarter.png','left.png'],['Front — R7 candidate','Three-quarter','Left side'],'left_arm_review.png'),
 sheet(['arm_front.png','arm_left.png'],['Arm diagnostic — cloak/yoke hidden','Left side — cloak/yoke hidden'],'arm_diagnostic.png')]
meta=json.loads((HERE/'manifest.json').read_text())
(HERE/'composition.json').write_text(json.dumps({'candidate_sha256':meta['candidate_sha256'],'script_sha256':sha(__file__),'composites':records},indent=2))
print('## R7 compositions ready')

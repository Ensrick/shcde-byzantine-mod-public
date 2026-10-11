"""Compare actual source shield renders with their rendered 3D team masks."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

H=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--renders',type=Path,required=True)
a=ap.parse_args();out=a.renders
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((out/'receipt.json').read_text())
assert receipt['bodyGeometryRigSourcePreserved']
for row in receipt['images']:
 assert sha(out/row['name'])==row['sha256']
sheet=Image.new('RGB',(1440,1700),(47,46,42));draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',26)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
draw.text((20,12),'Vanguard shield source comparison / red player',font=font,fill='white')
draw.text((20,50),'Same light, original mount and team gain. Proposed correction; not installed.',font=small,fill='white')
labels=[('original_kite','Original teardrop kite'),('installed_triangle','Installed triangle'),('corrected_triangle','Corrected triangle')]
images=[]
for col,(name,label) in enumerate(labels):
 draw.text((col*480+25,86),label,font=font,fill='white')
 for row,side in enumerate(('front','rear')):
  base=np.asarray(Image.open(out/(name+'_'+side+'_neutral.png')).convert('RGBA'),dtype=float)
  mask=np.asarray(Image.open(out/(name+'_'+side+'_mask.png')).convert('RGBA'),dtype=float)[:,:,0:1]/255
  result=base.copy();result[:,:,:3]=np.rint(base[:,:,:3]*((1-mask)+mask*np.array((.800,.109,.219))))
  im=Image.fromarray(result.astype('uint8'),'RGBA');box=im.getchannel('A').getbbox()
  assert box and np.count_nonzero(base[:,:,3]>128)>1000,('Empty visible shield',name,side)
  file=out/(name+'_'+side+'_red.png');im.save(file);images.append({'path':str(file),'sha256':sha(file)})
  crop=im.crop(box);crop.thumbnail((450,700))
  top=130+row*785
  draw.text((col*480+25,top),side.title(),font=small,fill='white')
  sheet.paste(crop,(col*480+(480-crop.width)//2,top+35),crop)
file=out/'shield_comparison.png';sheet.save(file)
record={'state':'PROPOSED; author source review pending; no sprite export/install',
 'source3DReceipt':receipt,'formula':'mainRGB*((1-maskR)+maskR*paletteRGB)',
 'images':images,'sheet':str(file),'sheetSHA256':sha(file),
 'selfReview':'Pending inspection of final sheet. Numerical/source checks do not approve appearance.',
 'rejectedProbes':['R1 triangle hidden by inherited visibility; no usable preview.',
                   'R2 triangle front kite UV projection introduced wear seams; replaced with retained donor front wear UV.',
                   'R3 copied source silhouette clipped stripe ends near triangle top; replaced with measured continuous 3D interior stripe field.'],
 'limits':'White stripes and rear only. Gold-stripe/all-paint/action/facing banks remain pending. Existing actor, rig, pose and rigid shield fit preserved.'}
(H/'review_receipt.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
print(file)

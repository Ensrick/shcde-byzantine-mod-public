"""Compare two actual 3D material renders through the unchanged game shader.

No manual mask creation, sprite recoloring or in-game art replacement. The
mask is the source model's rendered mask. This is an author-review artifact.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap=argparse.ArgumentParser()
ap.add_argument('--baseline',type=Path,required=True)
ap.add_argument('--candidate',type=Path,required=True)
a=ap.parse_args()
palette={'Red':(.800,.109,.219),'Blue':(.058,.572,.831)}
sheet=Image.new('RGB',(1440,1100),(48,47,42))
draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
draw.text((20,12),'Vanguard: installed material / darker 3D material candidate',font=font,fill='white')
draw.text((20,48),'Identical model, pose, light, camera, textures and 3D team masks. No sprite export or installation.',font=small,fill='white')
metrics=[];images=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for index,(team,rgb) in enumerate(palette.items()):
 for col,(label,folder) in enumerate([('Installed R134 (.80)',a.baseline),('Candidate R140 (.55)',a.candidate)]):
  x=index*720+col*360
  draw.text((x+15,86),team+' / '+label,font=small,fill='white')
  for kind in ('close','native'):
   neutral=np.array(Image.open(folder/(kind+'_neutral.png')).convert('RGBA'),dtype=float)
   mask=np.array(Image.open(folder/(kind+'_mask.png')).convert('RGBA'),dtype=float)[:,:,0:1]/255
   result=neutral.copy();result[:,:,:3]=np.rint(neutral[:,:,:3]*((1-mask)+mask*np.array(rgb)))
   image=Image.fromarray(result.astype('uint8'),'RGBA')
   output=a.candidate/(team.lower()+'_'+str(col)+'_'+kind+'.png');image.save(output);images.append({'path':str(output),'sha256':sha(output)})
   crop=image.crop(image.getchannel('A').getbbox())
   if kind=='close':
    crop.thumbnail((340,730));sheet.paste(crop,(x+(360-crop.width)//2,125),crop)
   else:
    draw.text((x+15,865),'Actual sprite pixels: 1x / 2x',font=small,fill='white')
    sheet.paste(crop,(x+20,915),crop)
    doubled=crop.resize((crop.width*2,crop.height*2),Image.Resampling.NEAREST)
    sheet.paste(doubled,(x+145,890),doubled)
    chosen=(mask[:,:,0]>=.5)&(neutral[:,:,3]>=220)
    luma=result[:,:,:3]@np.array([.2126,.7152,.0722])
    metrics.append({'team':team,'material':label,'teamPixels':int(chosen.sum()),'medianLuma':float(np.median(luma[chosen]))})
sheet.save(a.candidate/'team_comparison.png')
before=json.loads((a.baseline/'receipt.json').read_text());after=json.loads((a.candidate/'receipt.json').read_text())
assert before['source']==after['source'] and before['native_camera']==after['native_camera'] and before['lighting']==after['lighting']
assert after['body_meshes_rigs_source_bytes_preserved'] and after['original_materials_preserved']
record={'state':'PROPOSED; author review pending; not exported or installed','source':after['source'],
 'baselineGain':.8,'candidateGain':.55,'formula':'mainRGB*((1-maskR)+maskR*paletteRGB)',
 'palette':palette,'metrics':metrics,'images':images,'sheet':str(a.candidate/'team_comparison.png'),
 'sheetSHA256':sha(a.candidate/'team_comparison.png'),'source3DRenderReceipt':after,
 'limits':'Source material preview of one equipped idle; not a complete action/facing atlas or live game acceptance.'}
(Path(__file__).resolve().parent/'review_receipt.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
print(json.dumps({'sheet':record['sheet'],'metrics':metrics},indent=2))

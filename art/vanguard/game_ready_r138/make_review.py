"""Review-only sheets from actual finished beauty/model mask pairs, no asset edits."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);a=ap.parse_args()
p=json.loads(a.plan.read_text());O=Path(p['output']);out=O/'review';out.mkdir(exist_ok=False)
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest();rows=[]
def image(folder,f):
 color=Image.open(folder/f['image']).convert('RGBA');mask=Image.open(folder/f['mask']).convert('RGBA')
 assert color.size==mask.size and color.getchannel('A').tobytes()==mask.getchannel('A').tobytes()
 c=np.asarray(color).astype(float);m=np.asarray(mask)[:,:,0:1]/255.
 c[:,:,:3]*=1-m+m*np.asarray([.8,.109,.219])[None,None,:]
 result=Image.fromarray(np.clip(np.rint(c),0,255).astype(np.uint8));box=result.getchannel('A').getbbox();assert box
 rows.append({'imageSHA256':sha(folder/f['image']),'maskSHA256':sha(folder/f['mask']),'phase':f['phase'],'facing':f['facing'],'groundDiskIncluded':False})
 return result.crop(box)
for group in p['groups']:
 sheet=Image.new('RGB',(8*140,6*180),(38,40,45));draw=ImageDraw.Draw(sheet)
 phases=[0,len(group['samples'])//2,len(group['samples'])-1]
 for shape in range(2):
  root=Path(p['triangle_output'] if shape else p['dig_output'] if group['name']=='dig' else p['retained_r135_output'])
  folder=root/'frames/chevrons_white'/group['name'];record=json.loads((folder/'frames.json').read_text())
  for n,phase in enumerate(phases):
   for facing in range(8):
    f=next(x for x in record['frames'] if x['phase']==phase and x['facing']==facing);im=image(folder,f)
    im.thumbnail((136,150),Image.Resampling.NEAREST);x=facing*140;y=(shape*3+n)*180
    sheet.paste(im,(x+(140-im.width)//2,y+25),im);draw.text((x+3,y+5),f"{'triangle' if shape else 'kite'} p{phase} d{facing}",fill='white')
 sheet.save(out/(group['name']+'_8facings.png'))
sheet=Image.new('RGB',(9*160,2*190),(38,40,45));draw=ImageDraw.Draw(sheet)
for shape in range(2):
 for n,pattern in enumerate(p['patterns']):
  root=Path(p['triangle_output'] if shape else p['retained_r135_output']);folder=root/'frames'/pattern['key']/'alert_javelin';record=json.loads((folder/'frames.json').read_text())
  f=next(x for x in record['frames'] if x['phase']==0 and x['facing']==3);im=image(folder,f);im.thumbnail((156,155),Image.Resampling.NEAREST)
  x=n*160;y=shape*190;sheet.paste(im,(x+(160-im.width)//2,y+28),im);draw.text((x+2,y+5),pattern['key'],fill='white')
sheet.save(out/'all18_paints_red.png')
(out/'render_review.json').write_text(json.dumps({'sourcePlanSHA256':sha(a.plan),'actualPairs':rows,'scope':'Actual final sprite sheets for human visual review. Not author acceptance.'},indent=2)+'\n')
print('Prepared13 complete-direction action sheets and18 paint samples for visual inspection; not approved automatically.')

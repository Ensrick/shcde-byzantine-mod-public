"""Label native 3D frames; common scales, no painting or recolouring."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent
M=json.loads((O/'manifest.json').read_text(encoding='utf-8'))
patterns=[r['pattern'] for r in M['patterns']]
labels={'chi_rho':'Chi-Rho','flower_border':'Flower border','crescent_star':'Crescent and star',
 'tetragrammatic_cross':'Tetragrammatic cross','four_discs_cross':'Cross with four discs',
 'scalloped_star':'Eight-point star','diamond_ring':'Diamond ring'}
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23)
title=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',31)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def frame(key,view):
 row=next(r for r in M['frames'] if r['pattern']==key and r['view']==view)
 path=O/row['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
 return Image.open(path).convert('RGBA')
riders=[frame(k,'rider_red') for k in patterns]
details={t:[frame(k,'shield_'+t) for k in patterns] for t in ('red','blue')}
def shared_crop(images,padding,margin):
 bounds=[x.getchannel('A').getbbox() for x in images];assert all(bounds)
 assert all(b[0]>margin and b[1]>margin and b[2]<im.width-margin and b[3]<im.height-margin for im,b in zip(images,bounds)),'Native render clipping'
 return (min(b[0] for b in bounds)-padding,min(b[1] for b in bounds)-padding,max(b[2] for b in bounds)+padding,max(b[3] for b in bounds)+padding)
crop=shared_crop(riders,12,8);detail_crop=shared_crop(details['red']+details['blue'],8,5)
def fit(crop,area):
 scale=min(area[0]/(crop[2]-crop[0]),area[1]/(crop[3]-crop[1]));return (round((crop[2]-crop[0])*scale),round((crop[3]-crop[1])*scale)),scale
size,scale=fit(crop,(302,560));detail_size,detail_scale=fit(detail_crop,(180,180))
cell=(512,632);header=104
sheet=Image.new('RGB',(cell[0]*4,cell[1]*2+header),(224,222,215));d=ImageDraw.Draw(sheet)
d.text((25,12),'Border Rider — all seven Sentinel shield patterns',font=title,fill=(30,33,37))
d.text((26,58),'Current equipped model · native 3D textures · same shield mounting, pose and lighting',font=small,fill=(75,77,79))
for i,key in enumerate(patterns):
 panel=Image.new('RGBA',cell,(237,235,228,255));pd=ImageDraw.Draw(panel)
 part=riders[i].crop(crop).resize(size,Image.Resampling.LANCZOS)
 panel.alpha_composite(part,((306-size[0])//2,14))
 for j,tint in enumerate(('red','blue')):
  detail=details[tint][i].crop(detail_crop).resize(detail_size,Image.Resampling.LANCZOS)
  panel.alpha_composite(detail,(315+(180-detail_size[0])//2,155+j*204))
  pd.text((315,132+j*204),tint.capitalize()+' team',font=small,fill=(75,77,79))
 label=str(i+1)+'. '+labels[key];box=pd.textbbox((0,0),label,font=font)
 pd.text(((cell[0]-(box[2]-box[0]))//2,cell[1]-46),label,font=font,fill=(30,33,37))
 sheet.paste(panel.convert('RGB'),((i%4)*cell[0],header+(i//4)*cell[1]))
x,y=3*cell[0],header+cell[1]
d.text((x+25,y+245),'Seven approved Sentinel designs',font=font,fill=(30,33,37))
d.text((x+25,y+290),'Round shield only',font=small,fill=(75,77,79))
d.text((x+25,y+330),'Preview only — not installed',font=small,fill=(75,77,79))
dest=O/'all_seven_current_rider.jpg';sheet.save(dest,quality=95,subsampling=0)
receipt={'file':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'size':list(sheet.size),
 'shared_rider_crop':crop,'shared_rider_scale':scale,'shared_detail_crop':detail_crop,'shared_detail_scale':detail_scale,
 'source_manifest_sha256':hashlib.sha256((O/'manifest.json').read_bytes()).hexdigest(),
 'composition_only':True,'source_pixels_recoloured':False,'native_rider_frames':7,'native_shield_frames':14}
(O/'comparison_manifest.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print('Seven-pattern native comparison with red/blue shield details created.')

"""Read native conditional shader passes; reuse unchanged other seven-team art."""
from pathlib import Path
import json,hashlib,numpy as np
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';old=H.parent/'variant_palette_r113'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
palette=read(old/'palette_checks.json')['palette'];receipt={'rows':[x for x in read(H/'shield_exception_receipt.json')['rows'] if x['color']=='Black']+read(H/'shield_exception_receipt_C.json')['rows']};font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
result={};checks=[];outputs=[]
for row in receipt['rows']:
 pair={v['kind']:R/v['path']for v in row['views']}
 for v in row['views']:assert sha(R/v['path'])==v['sha256']
 a=np.array(Image.open(pair['beauty']).convert('RGBA'));m=np.array(Image.open(pair['mask']).convert('RGBA'));assert np.array_equal(a[:,:,3],m[:,:,3]);mask=m[:,:,:1].astype(float)/255
 pixels=a.copy();pixels[:,:,:3]=np.rint(a[:,:,:3]*((1-mask)+mask*np.array(palette[row['color']]))).clip(0,255).astype(np.uint8);im=Image.fromarray(pixels);dest=W/'corrected_shields_C'/row['key']/(row['color'].replace(' ','_')+'.png');dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();im.save(dest);result[row['key'],row['color']]=im
 checks.append({'key':row['key'],'color':row['color'],'alpha_error':0,'3D_art_edits':row['3D_fixed_art_edits'],'composed':dest.relative_to(R).as_posix(),'sha256':sha(dest)})
def back(im):
 out=Image.new('RGBA',im.size,(44,46,50,255));out.alpha_composite(im);return out.convert('RGB')
def save(sheet,name):
 p=H/name;assert not p.exists();sheet.save(p,quality=95);outputs.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p)})
gold=[row['key']for row in receipt['rows']if row['color']=='Yellow']
sheet=Image.new('RGB',(1960,650),(44,46,50));d=ImageDraw.Draw(sheet);d.text((10,8),'Yellow team: previous gold (left) / native white exception (right), each pair',font=font,fill='white')
for i,key in enumerate(gold):
 col=i%7;group=i//7
 # One paired comparison per design; two groups of seven.
 x=col*280;y=40+group*300;family,style=key.split('/');label={'almond_kite':'Teardrop','sentinel_round':'Round','long_kite':'Triangle'}[family]+' / '+style;d.text((x+4,y),label,font=small,fill='white')
 for stage,im in enumerate([Image.open(old/'_work/colors/shields'/key/'Yellow.png').convert('RGBA'),result[key,'Yellow']]):sheet.paste(back(im).resize((120,150),Image.Resampling.LANCZOS),(x+10+stage*125,y+30))
save(sheet,'yellow_white_exception_C.jpg')
for family,title in [('almond_kite','Teardrop'),('sentinel_round','Small round'),('long_kite','Triangular kite')]:
 keys=[x['key']for x in read(old/'shield_render_receipt.json')['rows']if x['key'].startswith(family+'/')]
 for start in range(0,len(keys),5):
  chosen=keys[start:start+5];sheet=Image.new('RGB',(1660,80+240*len(chosen)),(44,46,50));d=ImageDraw.Draw(sheet);d.text((10,8),title+' / corrected Black and Yellow exception',font=font,fill='white')
  for c,color in enumerate(palette):d.text((220+c*180,50),color,font=small,fill='white')
  for r,key in enumerate(chosen):
   d.text((10,90+r*240),key.split('/')[-1],font=small,fill='white')
   for c,color in enumerate(palette):
    im=result.get((key,color))
    if im is None:im=Image.open(old/'_work/colors/shields'/key/(color.replace(' ','_')+'.png')).convert('RGBA')
    sheet.paste(back(im).resize((176,220),Image.Resampling.LANCZOS),(210+c*180,80+r*240))
  save(sheet,f'{family}_corrected_C_{start//5+1}.jpg')
(H/'shield_media_C.json').write_text(json.dumps({'checks':checks,'outputs':outputs,'other_seven_team_inputs':'Exact retained R113 PNGs; Yellow replaced only on14 explicit gold-art designs; Black23 native copies. No underlying bitmap masks or texture files altered.'},indent=2)+'\n');print('R114 all23 corrected shield palette sheets and14 Yellow white exceptions composed.')

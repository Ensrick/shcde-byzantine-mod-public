"""Read back actual native PNGs, build complete-loop review media."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
rec=read(H/'render_receipt.json');files=rec['files'];assert len(files)==197
for x in files:
 p=R/x['path'];assert sha(p)==x['sha256'];im=Image.open(p).convert('RGBA');assert im.getchannel('A').getbbox();assert not (im.getchannel('A').getbbox()[0]==0 and x['kind'] not in ['close','contact']),'left clipping'
def tile(row,size=(480,480)):
 im=Image.open(R/row['path']).convert('RGBA');back=Image.new('RGB',im.size,(53,54,58));back.paste(im,mask=im.getchannel('A'));return back.resize(size,Image.Resampling.LANCZOS)
sheets=[];media=[]
keys=['almond_kite/chevrons_white','sentinel_round/flower_border'];views=['quarter','side','rear']
for key in keys:
 motions=[x for x in files if x['kind']=='motion' and x['key']==key];assert len(motions)==75
 for view in views:
  rows=sorted([x for x in motions if x['view']==view],key=lambda x:x['frame']);assert [x['frame'] for x in rows]==list(range(0,100,4))
  sheet=Image.new('RGB',(240*8,264*4),(53,54,58));d=ImageDraw.Draw(sheet)
  for i,row in enumerate(rows):
   x=(i%8)*240;y=(i//8)*264;sheet.paste(tile(row,(240,240)),(x,y+24));d.text((x+4,y+4),f'{key} {view} native{row["frame"]}',fill='white')
  p=H/f'{key.split("/")[0]}_{view}_phases.png';sheet.save(p);sheets.append({'path':p.name,'sha256':sha(p),'native_views':25})
 frames=[]
 for f in range(0,100,4):
  im=Image.new('RGB',(480*3,504),(53,54,58));d=ImageDraw.Draw(im)
  for i,view in enumerate(views):
   row=next(x for x in motions if x['view']==view and x['frame']==f);im.paste(tile(row),(i*480,24));d.text((i*480+5,5),f'{key} {view} source frame{f}',fill='white')
  frames.append(im)
 p=H/f'{key.split("/")[0]}_lance.gif';frames[0].save(p,save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False)
 with Image.open(p) as gif:
  assert gif.n_frames==25;duration=0
  for i in range(gif.n_frames):gif.seek(i);duration+=gif.info['duration']
  assert duration==2500
 media.append({'path':p.name,'sha256':sha(p),'decoded_frames':25,'decoded_duration_ms':duration})
gallery=[x for x in files if x['kind']=='gallery'];gkeys=list(dict.fromkeys(x['key'] for x in gallery));assert len(gkeys)==16
for first in range(0,16,4):
 sheet=Image.new('RGB',(1280,664*4),(53,54,58));d=ImageDraw.Draw(sheet)
 for row,key in enumerate(gkeys[first:first+4]):
  for col,view in enumerate(['quarter','rear']):
   x=col*640;y=row*664;r=next(x for x in gallery if x['key']==key and x['view']==view);sheet.paste(tile(r,(640,640)),(x,y+24));d.text((x+4,y+4),key+' '+view,fill='white')
 p=H/f'current_actor_shields_{first//4+1}.png';sheet.save(p);sheets.append({'path':p.name,'sha256':sha(p),'native_views':8})
for key in keys:
 sheet=Image.new('RGB',(2160,744*2),(53,54,58));d=ImageDraw.Draw(sheet)
 for row,f in enumerate([0,16]):
  for col,view in enumerate(['front','left','rear']):
   x=col*720;y=row*744;r=next(x for x in files if x['kind']=='close' and x['key']==key and x['frame']==f and x['view']==view);sheet.paste(tile(r,(720,720)),(x,y+24));d.text((x+4,y+4),key+' '+view+f' frame{f}',fill='white')
 p=H/f'{key.split("/")[0]}_arm_details.png';sheet.save(p);sheets.append({'path':p.name,'sha256':sha(p),'native_views':6})
rows=[x for x in files if x['kind']=='contact'];assert len(rows)==3
sheet=Image.new('RGB',(2700,924),(53,54,58));d=ImageDraw.Draw(sheet)
for i,row in enumerate(rows):sheet.paste(tile(row,(900,900)),(i*900,24));d.text((i*900+4,4),f'DIAGNOSTIC shield region {row["view"]} frame{row["frame"]}',fill='white')
p=H/'shield_horse_region.png';sheet.save(p);sheets.append({'path':p.name,'sha256':sha(p),'native_views':3})
assert sum(x['native_views'] for x in sheets)==197
(H/'finish_receipt.json').write_text(json.dumps({'candidate_sha256':rec['candidate_sha256'],'all197_native_image_hashes_read_back':True,'sheets':sheets,'media':media,'scope':'All six complete native downward-lance views sampled10fps, sixteen actor styles quarter/rear, twelve close arm views and three shield/horse contact closeups. Fullsource action2.5sec kept; diagnostic compatibility evidence, no pose/material edit, promotion or author/game verdict.'},indent=2)+'\n',encoding='utf8')
print('R104 all197 native images read back;13 sheets and two complete2.5sec GIFs prepared')

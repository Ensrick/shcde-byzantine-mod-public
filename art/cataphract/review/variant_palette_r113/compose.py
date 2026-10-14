"""Native encoded-RGB remap using rendered 3D masks; caption/layout only otherwise."""
from pathlib import Path
import json,hashlib,numpy as np,sys
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
case=read(H/'case.json');labels=['Red','Blue','Orange','Yellow','Purple','Black','Light blue','Green']
palette={name:case['palette']['colours'][i+1]['rgb'] for i,name in enumerate(labels)}
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
checks=[];outputs=[]
def tint(beauty,mask,folder,key):
 a=np.array(Image.open(beauty).convert('RGBA'));m=np.array(Image.open(mask).convert('RGBA'));assert a.shape==m.shape
 alpha_error=int(np.abs(a[:,:,3].astype(int)-m[:,:,3].astype(int)).max())
 assert alpha_error<=2,('Native beauty/mask alpha mismatch',key,alpha_error)
 eligible=m[:,:,0].astype(np.float64)/255.;fixed=(a[:,:,3]>250)&(m[:,:,0]==0);team=(a[:,:,3]>250)&(m[:,:,0]==255)
 assert fixed.sum()>100 and team.sum()>100,(key,'Empty fixed/team eligibility',fixed.sum(),team.sum())
 images={};folder.mkdir(parents=True,exist_ok=True)
 for name,rgb in palette.items():
  out=a.copy();factor=(1-eligible[:,:,None])+eligible[:,:,None]*np.array(rgb)
  out[:,:,:3]=np.rint(a[:,:,:3].astype(float)*factor).clip(0,255).astype(np.uint8)
  assert np.array_equal(out[:,:,3],a[:,:,3]) and np.array_equal(out[fixed],a[fixed])
  p=folder/(name.replace(' ','_')+'.png');im=Image.fromarray(out)
  if p.exists():assert np.array_equal(np.array(Image.open(p).convert('RGBA')),out),'Existing tint pixels changed; preserve them'
  else:im.save(p)
  images[name]=im
 checks.append({'key':key,'raw_alpha_maximum_error':alpha_error,'opaque_fixed_pixels':int(fixed.sum()),'opaque_team_pixels':int(team.sum()),'all_eight_alpha_and_unmasked_pixels_exact':True,
  'beauty_sha256':sha(beauty),'mask_sha256':sha(mask)})
 return images
def backed(im):
 out=Image.new('RGBA',im.size,(44,46,50,255));out.alpha_composite(im);return out.convert('RGB')
def label(key):
 names={'chevrons_white':'Chevrons / white','chevrons_gold':'Chevrons / gold','diagonal_white':'Diagonal / white','diagonal_gold':'Diagonal / gold','chi_rho_gold':'Chi Rho / gold','cross_bs_gold':'B cross / gold','four_discs_gold':'Disc cross / gold',
 'chi_rho':'Chi Rho','flower_border':'Flower / white','crescent_star':'Moon and star','tetragrammatic_cross':'B cross','four_discs_cross':'Disc cross','scalloped_star':'Scalloped star','diamond_ring':'Diamond / white'}
 return names[key.split('/')[-1]]
shield=read(H/'shield_render_receipt.json');images={}
for row in shield['rows']:
 pair={r['kind']:R/r['path'] for r in row['views']}
 for r in row['views']:assert sha(R/r['path'])==r['sha256']
 images[row['key']]=tint(pair['beauty'],pair['mask'],W/'colors/shields'/row['key'],'shield:'+row['key'])
for family,title in [('almond_kite','Teardrop'),('sentinel_round','Small round'),('long_kite','Triangular kite')]:
 keys=[v['key'] for v in shield['rows'] if v['key'].startswith(family+'/')]
 for start in range(0,len(keys),5):
  selected=keys[start:start+5];sheet=Image.new('RGB',(1660,80+240*len(selected)),(44,46,50));d=ImageDraw.Draw(sheet)
  d.text((10,8),title+' / all native team colors',font=font,fill='white')
  for col,name in enumerate(labels):d.text((220+col*180,50),name,font=small,fill='white')
  for row,key in enumerate(selected):
   d.text((10,90+row*240),label(key),font=small,fill='white')
   for col,name in enumerate(labels):sheet.paste(backed(images[key][name]).resize((176,220),Image.Resampling.LANCZOS),(210+col*180,80+row*240))
  dest=H/f'{family}_colors_{start//5+1}.jpg'
  if dest.exists():assert sha(dest)==next(x['sha256'] for x in read(H/'shield_palette_checks.json')['outputs'] if x['path']==dest.relative_to(R).as_posix())
  else:sheet.save(dest,quality=95)
  outputs.append({'path':dest.relative_to(R).as_posix(),'sha256':sha(dest),'kind':'shield_grid','shield_keys':selected,'colors':labels})
if len(sys.argv)>1 and sys.argv[-1]=='shields':
 (H/'shield_palette_checks.json').write_text(json.dumps({'palette':palette,'checks':checks,'outputs':outputs,'method':'Native encoded-RGB multiply from exact game palette and rendered 3D authored eligibility; no painted/threshold-derived masks, unchanged raw alpha and fixed artwork.'},indent=2)+'\n',encoding='utf8');print('R113 23 shields x8 colors composed; masks/alpha/fixed artwork verified.');raise SystemExit
armor=read(H/'armor_render_receipt.json');variants=[(k,f) for k in ['lamellar','scale'] for f in ['steel','gilded']];armor_images={}
for kind,finish in variants:
 for view in ['unit','detail','opposite']:
  rows=[x for x in armor['rows'] if x['armor']==kind and x['finish']==finish and x['view']==view];pair={r['pass']:R/r['path'] for r in rows}
  for row in rows:assert sha(R/row['path'])==row['sha256']
  armor_images[kind,finish,view]=tint(pair['beauty'],pair['mask'],W/'colors/armor'/kind/finish/view,f'armor:{kind}/{finish}/{view}')
sheet=Image.new('RGB',(2240,1370),(44,46,50));d=ImageDraw.Draw(sheet)
for col,(kind,finish) in enumerate(variants):
 title=kind.title()+' / '+('regular steel' if finish=='steel' else 'fire-gilded')
 d.text((col*560+10,8),title,font=font,fill='white')
 for row,view in enumerate(['unit','detail']):sheet.paste(backed(armor_images[kind,finish,view]['Red']),(col*560,40+row*665))
dest=H/'armor_four_variants.jpg';assert not dest.exists();sheet.save(dest,quality=95);outputs.append({'path':dest.relative_to(R).as_posix(),'sha256':sha(dest),'kind':'four_armor_finishes'})
for view in ['unit','detail']:
 sheet=Image.new('RGB',(1700,80+290*4),(44,46,50));d=ImageDraw.Draw(sheet)
 for col,name in enumerate(labels):d.text((220+col*180,32),name,font=small,fill='white')
 for row,(kind,finish) in enumerate(variants):
  d.text((10,100+row*290),kind.title()+' / '+finish,font=small,fill='white')
  for col,name in enumerate(labels):sheet.paste(backed(armor_images[kind,finish,view][name]).resize((176,201),Image.Resampling.LANCZOS),(210+col*180,80+row*290))
 dest=H/f'armor_all_colors_{view}.jpg';assert not dest.exists();sheet.save(dest,quality=95);outputs.append({'path':dest.relative_to(R).as_posix(),'sha256':sha(dest),'kind':'armor_palette','view':view})
(H/'palette_checks.json').write_text(json.dumps({'palette':palette,'checks':checks,'outputs':outputs,'colors_per_shield':8,'shields':23,'armor_styles_finishes':4,
 'method':'Native encoded-RGB multiply from 3D mask red; alpha/fixed art exact. Static normal PBR textures/wear and genuine gold metal-mask shader copies; no manual masks, source-pixel repair or outline changes. Not a live game screenshot or installed bank.'},indent=2)+'\n',encoding='utf8')
print('R113 complete shield/armor native palette review composed and checked.')

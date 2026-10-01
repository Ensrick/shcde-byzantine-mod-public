"""Matched actual Cycles material proofs and native eight-facing tint review."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parents[1];REPO=HOPLITE.parents[1]
sys.path.insert(0,str(HOPLITE/'review/tools'))
from atlas_gif import tinted,TEAMS,font
RAW=HOPLITE/'actions/_work/shield_icon_r2';OUT=HOPLITE/'review/shield_chi_rho_round2_2026-10-01';OUT.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'));audit=json.loads((HERE/'audit.json').read_text(encoding='utf-8'))
assert sha(m['candidate'])==m['candidate_sha256']==audit['candidate_sha256']
receipt={'source_sha256':m['source_sha256'],'candidate_sha256':m['candidate_sha256'],'status':'User-provided downloaded sign, uniformly scaled and painted gold over team field. Review pending; model/motions exact.','inputs':{},'outputs':{}}
for folder in ('before','detail','turn','native'):
 clip=json.loads((RAW/folder/'clip.json').read_text(encoding='utf-8'));assert clip['base_sha256'].lower()==(m['source_sha256'] if folder in ('selection','before') else m['candidate_sha256'])
 receipt['inputs'][folder]={'clip_sha256':sha(RAW/folder/'clip.json'),'source':clip['source'],'facings':clip['facings'],'frames':{}}
def frame(folder,f=3,team='red'):
 p=RAW/folder/f'p22_f{f}.png';mask=p.with_name(p.stem+'_raw_m.png')
 receipt['inputs'][folder]['frames'][p.name]=sha(p);receipt['inputs'][folder]['frames'][mask.name]=sha(mask)
 return tinted(Image.open(p),Image.open(mask),TEAMS[team])
def sheet(tiles,cols,title,name):
 w,h=tiles[0][1].size;im=Image.new('RGB',(cols*w,40+((len(tiles)+cols-1)//cols)*(h+28)),(58,60,63));d=ImageDraw.Draw(im);d.text((8,8),title,font=font(17),fill='white')
 for i,(label,pic) in enumerate(tiles):
  x=i%cols*w;y=40+i//cols*(h+28);d.text((x+7,y+5),label,font=font(13),fill=(245,213,150));im.paste(pic,(x,y+28))
 im.save(OUT/name)
small=lambda im:im.resize((320,400),Image.Resampling.LANCZOS)
sheet([('Plain shield',small(frame('before'))),('Chi-Rho / red',small(frame('detail'))),('Chi-Rho / blue',small(frame('detail',team='blue')))],3,'Same pose, camera and lighting | gold paint stays independent of player colour','shield_comparison.png')
sheet([(label,small(frame('turn',f))) for f,label in [(3,'Front'),(2,'Quarter'),(5,'Left side'),(7,'Back / original wood')]],4,'Current Hoplite | Chi-Rho shield variant | body and motion unchanged','turnaround.png')
sheet([(team+' / '+label,small(frame('turn',f,team))) for team in ('red','blue') for f,label in [(3,'Front'),(2,'Quarter')]],2,'Team tint check | gold emblem, coloured shield field','teams.png')
# Same immutable source selection proof reused, hash recorded.
import shutil
selection=HOPLITE/'review/shield_chi_rho_2026-10-01/selection_proof.png';shutil.copy2(selection,OUT/'selection_proof.png');receipt['selection_proof_source_sha256']=sha(selection)
# Native sprites are a one-pose readability probe, not a production atlas.
bboxes=[Image.open(RAW/'native'/f'p22_f{f}.png').getbbox() for f in range(8)]
box=(min(b[0] for b in bboxes)-4,min(b[1] for b in bboxes)-4,max(b[2] for b in bboxes)+4,max(b[3] for b in bboxes)+4)
sheet([(f'{team[0].upper()} / {f}',frame('native',f,team).crop(box)) for team in ('red','blue') for f in range(8)],8,'Native scale | 8 facings | approved rest pose','native_facings.png')
mask=np.asarray(Image.open(RAW/'native'/'p22_f3_raw_m.png').convert('RGB'));yy,xx=np.where(mask[:,:,1]>200);shield_box=(int(xx.min())-3,int(yy.min())-3,int(xx.max())+4,int(yy.max())+4)
tiles=[]
for team in ('red','blue'):
 crop=frame('native',3,team).crop(shield_box);tile=Image.new('RGB',(360,310),(99,94,83));tile.paste(crop,(14,125));big=crop.resize((crop.width*4,crop.height*4),Image.Resampling.NEAREST);tile.paste(big,(110,30));tiles.append((team+' | 1x and 4x',tile))
sheet(tiles,2,'Shield symbol readability | exact native pixels and nearest-neighbour enlargement','native_shield.png')
# Check inside the visible shield only; anti-aliased boundaries are omitted.
beauty=Image.open(RAW/'detail'/'p22_f3.png');mask=np.asarray(Image.open(RAW/'detail'/'p22_f3_raw_m.png').convert('RGB'));red=np.asarray(frame('detail'));blue=np.asarray(frame('detail',team='blue'))
emblem=(mask[:,:,1]>250)&(mask[:,:,0]<2);field=(mask[:,:,1]>250)&(mask[:,:,0]>250)
assert emblem.sum()>1000 and field.sum()>1000
delta=np.abs(red.astype(int)-blue.astype(int)).max(axis=2);assert delta[emblem].max()<=1
pixel={'visible_shield_nonteam_pixels':int(emblem.sum()),'visible_shield_team_pixels':int(field.sum()),'red_blue_nonteam_max_channel_delta':int(delta[emblem].max()),'field_mean_red_blue_delta':float(delta[field].mean()),'scope':'Nonteam shield includes gold paint, boss and rim; no exact emblem-only surface projection claimed. Interior team-excluded pixels retain colour. Actual glyph and its mask inspected visually.'}
(HERE/'pixel_check.json').write_bytes(json.dumps(pixel,indent=2).encode())
receipt['pixel_check']=pixel
recipes=[HERE/n for n in ('edit_contract.json','manifest.json','build.py','audit.py','render_clip.py','render.ps1','package.py','sprite_config.candidate.json','decal.py')]+[HOPLITE/p for p in ('review/tools/atlas_clip.py','review/tools/atlas_gif.py','sprites/render_sprites.py','gear/sleeve_colour.py','gear/helmet_metal.py','gear/beard_variant.py')]
receipt['recipes']={str(p.relative_to(REPO)):sha(p) for p in recipes}
for p in OUT.iterdir():
 if p.suffix=='.png':receipt['outputs'][p.name]={'sha256':sha(p),'bytes':p.stat().st_size}
(OUT/'receipt.json').write_bytes(json.dumps(receipt,indent=2).encode());print('## Shield package',pixel,flush=True)

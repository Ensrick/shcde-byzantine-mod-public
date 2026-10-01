"""Package actual rendered star-shield proofs and team-mask measurements."""
from pathlib import Path
import sys,json,hashlib,shutil
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parents[1];REPO=HOPLITE.parents[1]
sys.path.insert(0,str(HOPLITE/'review/tools'))
from atlas_gif import tinted,TEAMS,font
RAW=HOPLITE/'actions/_work/shield_star_r2/scalloped_star';OUT=HOPLITE/'review/shield_star_lighter_r2_2026-10-01';OUT.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_bytes((json.dumps(d,indent=2)+'\n').encode('utf-8'))
m=read(HERE/'manifest.json')['scalloped_star'];audit=read(HERE/'audit.json')['scalloped_star'];c=read(HERE/'edit_contract.json')
assert sha(m['candidate'])==m['candidate_sha256']==audit['candidate_sha256']
receipt={'status':'Lighter star tone pending review; frozen round-one pattern accepted subject to this correction. No motion/runtime/atlas/install changes.','source_sha256':m['source_sha256'],'candidate_sha256':m['candidate_sha256'],'reference':c['references']['scalloped_star'],'field_tone_sha256':m['field_tone_sha256'],'inputs':{},'outputs':{}}
for mode in ('detail','turn','native'):
    clip=read(RAW/mode/'clip.json');assert clip['base_sha256'].lower()==m['candidate_sha256'];assert clip['source']['sha256']==m['actions']['rest']['candidate_sha256']
    receipt['inputs'][mode]={'clip_sha256':sha(RAW/mode/'clip.json'),'source':clip['source'],'facings':clip['facings'],'frames':{}}
def frame(mode,f=3,team='red'):
    p=RAW/mode/f'p22_f{f}.png';mask=p.with_name(p.stem+'_raw_m.png')
    receipt['inputs'][mode]['frames'][p.name]=sha(p);receipt['inputs'][mode]['frames'][mask.name]=sha(mask)
    return tinted(Image.open(p),Image.open(mask),TEAMS[team])
def sheet(tiles,cols,title,name):
    w,h=tiles[0][1].size;im=Image.new('RGB',(cols*w,40+((len(tiles)+cols-1)//cols)*(h+28)),(58,60,63));d=ImageDraw.Draw(im);d.text((8,8),title,font=font(17),fill='white')
    for i,(label,pic) in enumerate(tiles):
        x=i%cols*w;y=40+i//cols*(h+28);d.text((x+7,y+5),label,font=font(13),fill=(245,213,150));im.paste(pic,(x,y+28))
    im.save(OUT/name)
small=lambda im:im.resize((320,400),Image.Resampling.LANCZOS)
for team in ('red','blue'):frame('detail',team=team).save(OUT/f'detail_{team}.png')
old=HOPLITE/'review/shield_star_team_2026-10-01';old_receipt=read(old/'receipt.json')
before_images={}
for team in ('red','blue'):
    p=old/f'detail_{team}.png';assert sha(p)==old_receipt['outputs'][p.name]['sha256'];before_images[team]=Image.open(p)
receipt['reused_before_proof']={'source_receipt_sha256':sha(old/'receipt.json'),'outputs':{f'detail_{team}.png':sha(old/f'detail_{team}.png') for team in ('red','blue')},'scope':'Frozen round-one star, identical rest phase22/camera/atlas lighting.'}
sheet([(team+' / before',small(before_images[team])) if phase=='before' else (team+' / lighter star',small(frame('detail',team=team))) for team in ('red','blue') for phase in ('before','after')],2,'Lighter blue-gray star | matched red and blue before / after','comparison.png')
sheet([(team+' / front',small(frame('turn',team=team))) for team in ('red','blue')],2,'Current Hoplite | new star shield in red and blue','teams.png')
sheet([(label,small(frame('turn',f))) for f,label in [(3,'Front'),(2,'Quarter'),(5,'Left side'),(7,'Back / unchanged wood')]],4,'Upright star shield | original geometry and pose retained','turnaround.png')
bboxes=[Image.open(RAW/'native'/f'p22_f{f}.png').getbbox() for f in range(8)]
box=(min(b[0] for b in bboxes)-4,min(b[1] for b in bboxes)-4,max(b[2] for b in bboxes)+4,max(b[3] for b in bboxes)+4)
sheet([(f'{team[0].upper()} / {f}',frame('native',f,team).crop(box)) for team in ('red','blue') for f in range(8)],8,'Native scale | upright star shield | 8 facings','native_facings.png')
mask=np.asarray(Image.open(RAW/'native'/'p22_f3_raw_m.png').convert('RGB'));yy,xx=np.where(mask[:,:,1]>200);sb=(int(xx.min())-3,int(yy.min())-3,int(xx.max())+4,int(yy.max())+4)
tiles=[]
for team in ('red','blue'):
    crop=frame('native',3,team).crop(sb);tile=Image.new('RGB',(360,310),(99,94,83));tile.paste(crop,(14,125));tile.paste(crop.resize((crop.width*4,crop.height*4),Image.Resampling.NEAREST),(110,30));tiles.append((team+' | 1x and 4x',tile))
sheet(tiles,2,'Exact native shield pixels | lighter star, gold scallops and team field','native_shield.png')
mask=np.asarray(Image.open(RAW/'detail'/'p22_f3_raw_m.png').convert('RGB'));red=np.asarray(frame('detail'));blue=np.asarray(frame('detail',team='blue'))
nonteam=(mask[:,:,1]>250)&(mask[:,:,0]<2);field=(mask[:,:,1]>250)&(mask[:,:,0]>250);delta=np.abs(red.astype(int)-blue.astype(int)).max(axis=2)
assert nonteam.sum()>1000 and field.sum()>1000 and delta[nonteam].max()<=1
pixel={'nonteam_shield_pixels':int(nonteam.sum()),'team_field_and_band_pixels':int(field.sum()),'red_blue_nonteam_max_channel_delta':int(delta[nonteam].max()),'field_and_band_mean_red_blue_delta':float(delta[field].mean()),'scope':'Nonteam includes lighter star/gold/boss/rim; interior-only color test. Field/band both mask R=team. Not an isolated motif statistic; actual pattern and tone separation visually inspected.'}
write(HERE/'pixel_check.json',pixel);receipt['pixel_check']=pixel
selection=old/'selection_proof.png';assert sha(selection)==old_receipt['outputs']['selection_proof.png']['sha256'];shutil.copy2(selection,OUT/selection.name);receipt['selection_proof_source_sha256']=sha(selection)
recipes=[HERE/n for n in ('prepare.py','build.py','audit.py','decal.py','edit_contract.json','manifest.json','render_clip.py','render.ps1','package.py','sprite_config.candidate.json','scalloped_star.svg','scalloped_star.png','field_tone.png','artwork_delta.json')]+[HERE/'scalloped_star/manifest.json']+[HOPLITE/p for p in ('review/tools/atlas_clip.py','review/tools/atlas_gif.py','sprites/render_sprites.py','gear/sleeve_colour.py','gear/helmet_metal.py','gear/beard_variant.py')]
receipt['artwork_delta']=read(HERE/'artwork_delta.json')
receipt['recipes']={str(p.relative_to(REPO)):sha(p) for p in recipes}
for p in OUT.glob('*.png'):receipt['outputs'][p.name]={'sha256':sha(p),'bytes':p.stat().st_size}
write(OUT/'receipt.json',receipt);print('Packaged upright team star:',pixel,flush=True)

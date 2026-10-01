"""Actual rendered pattern proofs; no edits to sprite pixels or source photos."""
from pathlib import Path
import sys,json,hashlib,shutil
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parents[1];REPO=HOPLITE.parents[1]
sys.path.insert(0,str(HOPLITE/'review/tools'))
from atlas_gif import tinted,TEAMS,font
RAW=HOPLITE/'actions/_work/shield_cross_r1'; OUT=HOPLITE/'review/shield_cross_patterns_2026-10-01';OUT.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_bytes((json.dumps(d,indent=2)+'\n').encode('utf-8'))
manifests=read(HERE/'manifest.json');audit=read(HERE/'audit.json');contract=read(HERE/'edit_contract.json')
receipt={'status':'Chi-Rho/flower/crescent approved; two cross appearances pending. Material-only, no motion changes or runtime/install.','reference_photos':contract['references'],'patterns':{},'inputs':{},'outputs':{},'reused_approved_media':{}}
for pattern,m in manifests.items():
    assert sha(m['candidate'])==m['candidate_sha256']==audit[pattern]['candidate_sha256']
    assert all(sha(v['candidate'])==v['candidate_sha256'] for v in m['actions'].values())
    receipt['patterns'][pattern]={'source_sha256':m['source_sha256'],'candidate_sha256':m['candidate_sha256'],'artwork_sha256':m['artwork_sha256'],'vector_sha256':m['vector_sha256']}
    receipt['inputs'][pattern]={}
    for mode in ('detail','turn','native'):
        clip=read(RAW/pattern/mode/'clip.json');assert clip['base_sha256'].lower()==m['candidate_sha256']; assert clip['source']['sha256']==m['actions']['rest']['candidate_sha256']
        receipt['inputs'][pattern][mode]={'clip_sha256':sha(RAW/pattern/mode/'clip.json'),'source':clip['source'],'facings':clip['facings'],'frames':{}}
def frame(pattern,mode,f=3,team='red'):
    p=RAW/pattern/mode/f'p22_f{f}.png'; mask=p.with_name(p.stem+'_raw_m.png')
    receipt['inputs'][pattern][mode]['frames'][p.name]=sha(p);receipt['inputs'][pattern][mode]['frames'][mask.name]=sha(mask)
    return tinted(Image.open(p),Image.open(mask),TEAMS[team])
def sheet(tiles,cols,title,name):
    w,h=tiles[0][1].size;im=Image.new('RGB',(cols*w,40+((len(tiles)+cols-1)//cols)*(h+28)),(58,60,63));d=ImageDraw.Draw(im);d.text((8,8),title,font=font(17),fill='white')
    for i,(label,pic) in enumerate(tiles):
        x=i%cols*w;y=40+i//cols*(h+28);d.text((x+7,y+5),label,font=font(13),fill=(245,213,150));im.paste(pic,(x,y+28))
    im.save(OUT/name)
small=lambda im:im.resize((320,400),Image.Resampling.LANCZOS)
tiles=[]
for pattern in manifests:
    for team in ('red','blue'):
        im=frame(pattern,'detail',team=team); im.save(OUT/f'{pattern}_{team}.png');tiles.append((pattern.replace('_',' ')+' / '+team,small(im)))
sheet(tiles,4,'Two new cross patterns | gold paint retained | team-colored field','patterns.png')

# Reuse the accepted same-source before/Chi-Rho proof, without mutating it.
old=HOPLITE/'review/shield_chi_rho_round2_2026-10-01'; old_receipt=read(old/'receipt.json')
chi=old/'detail_red.png';assert sha(chi)==old_receipt['outputs'][chi.name]['sha256']
raw_before=HOPLITE/'actions/_work/shield_icon_r2/before';p=raw_before/'p22_f3.png';mask=raw_before/'p22_f3_raw_m.png'
assert sha(p)==old_receipt['inputs']['before']['frames'][p.name] and sha(mask)==old_receipt['inputs']['before']['frames'][mask.name]
plain=tinted(Image.open(p),Image.open(mask),TEAMS['red'])
receipt['reused_approved_media']={'chi_rho_detail_sha256':sha(chi),'plain_before_sha256':sha(p),'plain_mask_sha256':sha(mask),'source_receipt_sha256':sha(old/'receipt.json'),'scope':'Same approved plain geometry/rest phase22/detail camera/lighting; prior immutable review frames reused.'}
sheet([('Plain',small(plain)),('Approved gold Chi-Rho',small(Image.open(chi))),('Tetragrammatic cross',small(frame('tetragrammatic_cross','detail'))),('Cross with four discs',small(frame('four_discs_cross','detail')))],4,'Shield variety | same pose and lighting | approved Chi-Rho retained','comparison.png')
sheet([(p.replace('_',' ')+' / '+team,small(frame(p,'turn',team=team))) for p in manifests for team in ('red','blue')],2,'Complete Hoplite | red/blue team-color check','teams.png')
pixel={};native_tiles=[]
for pattern in manifests:
    sheet([(label,small(frame(pattern,'turn',f))) for f,label in [(3,'Front'),(2,'Quarter'),(5,'Left side'),(7,'Back / unchanged wood')]],4,'Current Hoplite | '+pattern.replace('_',' '),'turnaround_'+pattern+'.png')
    bboxes=[Image.open(RAW/pattern/'native'/f'p22_f{f}.png').getbbox() for f in range(8)]
    box=(min(b[0] for b in bboxes)-4,min(b[1] for b in bboxes)-4,max(b[2] for b in bboxes)+4,max(b[3] for b in bboxes)+4)
    sheet([(f'{team[0].upper()} / {f}',frame(pattern,'native',f,team).crop(box)) for team in ('red','blue') for f in range(8)],8,'Native scale | '+pattern.replace('_',' ')+' | 8 facings','native_facings_'+pattern+'.png')
    mask=np.asarray(Image.open(RAW/pattern/'native'/'p22_f3_raw_m.png').convert('RGB'));yy,xx=np.where(mask[:,:,1]>200);sb=(int(xx.min())-3,int(yy.min())-3,int(xx.max())+4,int(yy.max())+4)
    for team in ('red','blue'):
        crop=frame(pattern,'native',3,team).crop(sb);tile=Image.new('RGB',(360,310),(99,94,83));tile.paste(crop,(14,125));tile.paste(crop.resize((crop.width*4,crop.height*4),Image.Resampling.NEAREST),(110,30));native_tiles.append((pattern.replace('_',' ')+' / '+team,tile))
    mask=np.asarray(Image.open(RAW/pattern/'detail'/'p22_f3_raw_m.png').convert('RGB'));red=np.asarray(frame(pattern,'detail'));blue=np.asarray(frame(pattern,'detail',team='blue'))
    nonteam=(mask[:,:,1]>250)&(mask[:,:,0]<2);field=(mask[:,:,1]>250)&(mask[:,:,0]>250)
    assert nonteam.sum()>1000 and field.sum()>1000
    delta=np.abs(red.astype(int)-blue.astype(int)).max(axis=2);assert delta[nonteam].max()<=1
    pixel[pattern]={'nonteam_shield_pixels':int(nonteam.sum()),'team_field_pixels':int(field.sum()),'red_blue_nonteam_max_channel_delta':int(delta[nonteam].max()),'field_mean_red_blue_delta':float(delta[field].mean()),'scope':'Nonteam shield includes painted motif plus boss/rim; interior-only numerical test, anti-aliased boundaries omitted. Pattern visually inspected separately.'}
sheet(native_tiles,4,'Exact native shield pixels | 1x and 4x nearest-neighbor enlargement','native_shields.png')
selection=old/'selection_proof.png';assert sha(selection)==old_receipt['outputs']['selection_proof.png']['sha256'];shutil.copy2(selection,OUT/selection.name);receipt['selection_proof_source_sha256']=sha(selection)
write(HERE/'pixel_check.json',pixel);receipt['pixel_checks']=pixel
recipes=[HERE/n for n in ('prepare.py','build.py','audit.py','decal.py','edit_contract.json','manifest.json','render_clip.py','render.ps1','package.py','sprite_config.candidate.json','tetragrammatic_cross.svg','tetragrammatic_cross.png','four_discs_cross.svg','four_discs_cross.png')]+[HERE/p/'manifest.json' for p in manifests]+[HOPLITE/p for p in ('review/tools/atlas_clip.py','review/tools/atlas_gif.py','sprites/render_sprites.py','gear/sleeve_colour.py','gear/helmet_metal.py','gear/beard_variant.py')]
receipt['recipes']={str(p.relative_to(REPO)):sha(p) for p in recipes}
for p in OUT.glob('*.png'):receipt['outputs'][p.name]={'sha256':sha(p),'bytes':p.stat().st_size}
write(OUT/'receipt.json',receipt);print('Packaged reference patterns:',pixel,flush=True)

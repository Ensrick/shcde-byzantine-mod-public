"""Package fresh renders and verify team tint excludes the gold paint."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1]
sys.path.insert(0,str(HOP/'review/tools'))
from atlas_gif import tinted,TEAMS,font
RAW=HOP/'actions/_work/shield_cross_r3';OUT=HOP/'review/shield_cross_round3_2026-10-01';OUT.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifests=read(HERE/'manifest.json');receipt={'status':'Requested cross revision; preview then game-ready export authorized. No motion changes.','patterns':{},'outputs':{}}
def frame(pattern,mode,team,f=3):
    path=RAW/pattern/mode;clip=read(path/'clip.json');m=manifests[pattern]
    assert clip['base_sha256'].lower()==m['candidate_sha256']
    assert clip['source']['sha256']==m['actions']['rest']['candidate_sha256']
    p=path/f'p22_f{f}.png';mask=p.with_name(p.stem+'_raw_m.png')
    return tinted(Image.open(p),Image.open(mask),TEAMS[team])
def sheet(tiles,cols,title,name):
    w,h=tiles[0][1].size;image=Image.new('RGB',(cols*w,40+((len(tiles)+cols-1)//cols)*(h+28)),(58,60,63));d=ImageDraw.Draw(image);d.text((8,8),title,font=font(17),fill='white')
    for i,(label,pic) in enumerate(tiles):
        x=i%cols*w;y=40+i//cols*(h+28);d.text((x+7,y+5),label,font=font(13),fill='#f5d596');image.paste(pic,(x,y+28))
    image.save(OUT/name)
tiles=[];body=[];native=[]
for pattern,m in manifests.items():
    assert sha(Path(m['candidate']))==m['candidate_sha256']==read(HERE/'audit.json')[pattern]['candidate_sha256']
    for team in ('red','blue'):
        pic=frame(pattern,'detail',team);pic.save(OUT/f'{pattern}_{team}.png');tiles.append((pattern.replace('_',' ')+' / '+team,pic.resize((320,400),Image.Resampling.LANCZOS)))
        body.append((pattern.replace('_',' ')+' / '+team,frame(pattern,'turn',team).resize((320,400),Image.Resampling.LANCZOS)))
    mask=np.array(Image.open(RAW/pattern/'detail/p22_f3_raw_m.png').convert('RGB'))
    red=np.array(frame(pattern,'detail','red'));blue=np.array(frame(pattern,'detail','blue'));fixed=(mask[:,:,1]>250)&(mask[:,:,0]<2);field=(mask[:,:,1]>250)&(mask[:,:,0]>250)
    delta=np.abs(red.astype(int)-blue.astype(int)).max(axis=2)
    assert fixed.sum()>1000 and field.sum()>1000 and delta[fixed].max()<=1 and delta[field].mean()>10
    receipt['patterns'][pattern]={'candidate_sha256':m['candidate_sha256'],'fixed_gold_pixels':int(fixed.sum()),'team_field_pixels':int(field.sum()),'fixed_max_team_delta':int(delta[fixed].max()),'field_mean_team_delta':float(delta[field].mean()),'layout':read(HERE/'layout_checks.json')[pattern]}
    boxes=[Image.open(RAW/pattern/'native'/f'p22_f{f}.png').getbbox() for f in range(8)]
    box=(min(b[0] for b in boxes)-4,min(b[1] for b in boxes)-4,max(b[2] for b in boxes)+4,max(b[3] for b in boxes)+4)
    sheet([(f'{team} / {f}',frame(pattern,'native',team,f).crop(box)) for team in ('red','blue') for f in range(8)],8,'Native pixels | '+pattern.replace('_',' '),'native_'+pattern+'.png')
sheet(tiles,4,'Shield-wide crosses | symbols centered in each quadrant','patterns.png')
sheet(body,4,'Hoplite | revised cross shields | red and blue teams','teams.png')
for p in OUT.glob('*.png'):receipt['outputs'][p.name]={'sha256':sha(p),'bytes':p.stat().st_size}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print('Fresh cross previews and fixed-gold/team-field checks passed.')

"""Native source projections at 1x/4x, using the genuine source team masks."""
import hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import compose as common
import importlib.util
sp=importlib.util.spec_from_file_location('paired_matte',common.ROOT/'runtime/team-heraldry/pair_white_atlas.py')
paired=importlib.util.module_from_spec(sp);sp.loader.exec_module(paired)

O=common.OUT;BG=common.BG
font=lambda n:ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',n)
cases=[]
for unit,pattern in [('Hoplite','chi_rho'),('Sentinel','chi_rho')]:
    for facing in ((3,5) if unit=='Hoplite' else (6,7)):
        if unit=='Hoplite':
            white=O/f'Hoplite/raw/{pattern}/native/p22_f{facing}.png'
            gold=common.P/f'raw/{pattern}/native/p22_f{facing}.png'
            wm=white.with_name(f'p22_f{facing}_raw_m.png');gm=gold.with_name(f'p22_f{facing}_raw_m.png')
        else:
            base=O/f'Sentinel/raw/{pattern}/native{facing}'
            gold=base/'gold.png';white=base/'white.png';gm=wm=base/'mask.png'
        cases.append((unit,facing,gold,white,gm,wm))
for shape in ('kite','triangular'):
    for facing in (3,5):
        base=O/f'Vanguard/native/{shape}/f{facing}'
        cases.append(('Vanguard '+shape,facing,base/'gold.png',base/'white.png',base/'mask.png',base/'mask.png'))
for facing in (3,5):
    base=O/f'IconBearer/raw/eagle/native{facing}'
    cases.append(('Icon Bearer',facing,base/'gold.png',base/'white.png',base/'mask.png',base/'mask.png'))

cropped=[];checks=[]
for unit,facing,gold,white,gm,wm in cases:
    a=np.array(Image.open(gold).convert('RGBA'));b=np.array(Image.open(white).convert('RGBA'))
    protected,matte_check=paired.freeze_matte(a,b)
    assert np.array_equal(np.array(Image.open(gm)),np.array(Image.open(wm))),(unit,facing,'mask')
    bounds=Image.open(gold).convert('RGBA').getbbox();assert bounds
    pics=[]
    for team in common.TEAMS:
        path,mask=(white,wm) if team=='yellow' else (gold,gm)
        pic=common.tinted(path,mask,team)
        if team=='yellow':pic.putalpha(Image.fromarray(protected[:,:,3]))
        pics.append(pic.crop(bounds))
    cropped.append((unit,facing,pics))
    checks.append({'unit':unit,'facing':facing,'mask_exact':True,**matte_check,
                   'native_crop_size':pics[0].size,'source_sha256':hashlib.sha256(gold.read_bytes()).hexdigest()})
w=max(max(p.width for p in pics)*4+35 for _,_,pics in cropped)
h=max(max(p.height for p in pics)*4+max(p.height for p in pics)+65 for _,_,pics in cropped)
sheet=Image.new('RGB',(w*len(cases),h*3+70),BG);d=ImageDraw.Draw(sheet)
d.text((12,8),'Native source projections 1x / 4x | yellow white artwork; red and blue retain gold',font=font(24),fill='white')
d.text((12,39),'White 3D render RGB, protected normal alpha. Before full atlas bake/install; preserve final masks, pivots and game scale.',font=font(18),fill='white')
for j,team in enumerate(common.TEAMS):
    for i,(unit,facing,pics) in enumerate(cropped):
        x=i*w;y=70+j*h;pic=pics[j]
        d.text((x+8,y+3),unit+f' f{facing} / '+team,font=font(16),fill='white')
        sheet.paste(pic,(x+10,y+30),pic)
        big=pic.resize((pic.width*4,pic.height*4),Image.Resampling.NEAREST)
        sheet.paste(big,(x+10,y+35+pic.height),big)
sheet.save(O/'native_projection_proof.png')
(O/'native_checks.json').write_text(json.dumps({'status':'source projection only; no atlas/install','checks':checks},indent=2)+'\n')
print('PASS',len(checks),'matched native projections: masks and protected mattes exact;',sum(not x['raw_alpha_exact'] for x in checks),'raw thin-edge alpha exceptions recorded')

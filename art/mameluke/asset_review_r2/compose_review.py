"""Arrange real headless Cycles renders into labeled comparison sheets."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import shutil
HERE=Path(__file__).resolve().parent;R1=HERE.parent/'asset_review_r1';FRAMES=HERE/'_work/renders'
BG=(44,47,52,255)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
SMALL=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)
def panel(key,title,subtitle='Source gear; display scales are independent',root=FRAMES):
    p=Image.new('RGBA',(560,332),BG)
    for n,view in enumerate(('A','B')):
        im=Image.open(root/f'{key}_{view}.png').convert('RGBA');assert im.getchannel('A').getbbox()
        p.alpha_composite(im.resize((280,280),Image.Resampling.LANCZOS),(280*n,0))
    d=ImageDraw.Draw(p);d.text((8,282),f'{key} — {title}',font=FONT,fill='white');d.text((8,307),subtitle,font=SMALL,fill=(186,190,195))
    return p.convert('RGB')
def sheet(items,name):
    s=Image.new('RGB',(1120,332*((len(items)+1)//2)),BG[:3])
    for i,args in enumerate(items):s.paste(panel(**args),((i%2)*560,(i//2)*332))
    s.save(HERE/name,quality=94)
sheet([{'key':'H4_before','title':'Original pointed helmet','subtitle':'Original face mask / matched cameras and scale'}, {'key':'H4_open','title':'Face mask removed','subtitle':'Crown, nasal fitting and mail retained'}],'pointed_helmet_mask_removed.jpg')
sheet([{'key':'H8','title':'Helmet from Medieval Guard'}, {'key':'H9','title':'Helmet from Fantasy Scaled Armor'}, {'key':'H10','title':'Helmet from Chinese armor pack'}, {'key':'H12','title':'Existing Varangian prepared helmet'}],'other_helmets.jpg')
sheet([{'key':'H13','title':'New Kulah Khud helmet / Akbar'}, {'key':'H4_open','title':'Pointed helmet with face mask removed'}],'helmet_candidates.jpg')
sheet([{'key':'S2','title':'The round shield you liked','root':R1/'_work/renders'}, {'key':'S1_2','title':'Reinforced round shield','root':R1/'_work/renders'}, {'key':'S3','title':'Another round shield / original raven paint'}],'round_shields.jpg')
for key in ('H4_open','H8','H9','H10','H12','H13','S3'):
    for view in ('A','B'):shutil.copy2(FRAMES/f'{key}_{view}.png',HERE/f'{key}_{view}.png')
for view in ('C','D'):shutil.copy2(FRAMES/f'H13_{view}.png',HERE/f'H13_{view}.png')
print('Four gear comparison sheets and full-resolution previews written.')

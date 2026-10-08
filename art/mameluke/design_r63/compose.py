"""Assemble untouched native renders into full-duration review GIFs/sheets."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import argparse,json,hashlib
H=Path(__file__).resolve().parent
O=Path('D:/CodexArt/shcde-mameluke-design/design_r63')
p=argparse.ArgumentParser();p.add_argument('--action',choices=('overhand','uppercut'),required=True);p.add_argument('--candidate',choices=('original','clearance'),default='original');a=p.parse_args()
if a.candidate=='clearance':O=O.parent/'design_r63b'
action=a.action
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
bg=(37,39,45)
def panel(path,size=640):
    im=Image.open(path).convert('RGBA')
    if size!=640:im=im.resize((size,size),Image.Resampling.LANCZOS)
    out=Image.new('RGB',im.size,bg);out.paste(im,mask=im.getchannel('A'));return out
title='Two downward blows' if action=='overhand' else 'Downward blow + uppercut'
frames=[]
for f in range(0,72,2):
    paths=[O/action/'review'/v/f'p{f:03d}.png' for v in ('right','front_right')]
    assert all(x.exists() for x in paths),paths
    out=Image.new('RGB',(1280,684),bg);d=ImageDraw.Draw(out)
    out.paste(panel(paths[0]),(0,44));out.paste(panel(paths[1]),(640,44))
    d.text((20,11),f'Mameluke — {title} — side',font=font,fill='white')
    d.text((660,11),'Front quarter — native 3D, original 1.8 s timing',font=small,fill='white')
    frames.append(out)
gif=O/f'sabre_{action}_views.gif'
frames[0].save(gif,save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=False,disposal=2)
sheet=Image.new('RGB',(1280,704),bg);d=ImageDraw.Draw(sheet)
selected=(10,28,46,64)
for row,v in enumerate(('right','front_right')):
    for col,f in enumerate(selected):
        x=col*320;y=row*352
        d.text((x+12,y+7),['Wind-up 1','Blow 1','Wind-up 2','Blow 2'][col],font=small,fill='white')
        sheet.paste(panel(O/action/'review'/v/f'p{f:03d}.png',320),(x,y+32))
jpg=O/f'sabre_{action}_keyposes.jpg';sheet.save(jpg,quality=94)
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
receipt=dict(action=action,gif=str(gif),gif_sha256=sha(gif),sheet=str(jpg),sheet_sha256=sha(jpg),
    frames=36,duration_ms=1800,source='Untouched Cycles PNGs; layout, alpha compositing and playback encoding only',
    native_art_edits=False,author_review='pending')
(H/f'{action}_media_receipt{"_b" if a.candidate=="clearance" else ""}.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps(receipt,indent=2))

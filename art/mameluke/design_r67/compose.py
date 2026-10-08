"""Review assembly only: no pixel edits to native character art."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import argparse,json,hashlib
p=argparse.ArgumentParser();p.add_argument('--stroke',choices=['medium','downward']);p.add_argument('--saber',action='store_true');a=p.parse_args()
ROOT=Path(__file__).resolve().parent
if a.saber:
    H=ROOT.parent/'design_r68';O=Path('D:/CodexArt/shcde-mameluke-design/design_r68');frames=list(range(0,52,2));views=['right','front_right'];title='Independent saber upswing';period=1300
else:
    H=ROOT/a.stroke;O=Path('D:/CodexArt/shcde-mameluke-design/design_r67')/a.stroke;frames=list(range(0,100,2));views=['right','front_right','arm'];title=a.stroke.capitalize()+' lance thrust';period=2500
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15);bg=(37,39,45)
sha=lambda p:__import__('hashlib').sha256(p.read_bytes()).hexdigest()
def panel(view,frame,size=540):
    im=Image.open(O/'review'/view/f'p{frame:03d}.png').convert('RGBA')
    if im.size!=(size,size):im=im.resize((size,size),Image.Resampling.LANCZOS)
    out=Image.new('RGB',im.size,bg);out.paste(im,mask=im.getchannel('A'));return out
media={};timelines={}
for view in views:
    ims=[]
    for f in frames:
        im=Image.new('RGB',(540,578),bg);d=ImageDraw.Draw(im);d.text((12,9),title+' / '+view,font=font,fill='white');im.paste(panel(view,f),(0,38));ims.append(im)
    path=O/f'{view}.gif';ims[0].save(path,save_all=True,append_images=ims[1:],duration=50,loop=0,optimize=False,disposal=2)
    with Image.open(path) as gif:
        durations=[]
        for n in range(gif.n_frames):gif.seek(n);durations.append(gif.info['duration'])
        assert gif.n_frames==len(frames) and sum(durations)==period
    media[view]=dict(path=str(path),sha256=sha(path),frames=len(frames),duration_ms=period)
    for page in range((len(frames)+24)//25):
        selected=frames[page*25:(page+1)*25];sheet=Image.new('RGB',(1250,5*280),bg);d=ImageDraw.Draw(sheet)
        for n,f in enumerate(selected):
            x=n%5*250;y=n//5*280;d.text((x+8,y+6),f'{view} {f/40:.2f}s',font=small,fill='white');sheet.paste(panel(view,f,250),(x,y+30))
        path=O/f'timeline_{view}_{page+1}.jpg';sheet.save(path,quality=94);timelines[str(path)]=sha(path)
ims=[]
for f in frames:
    im=Image.new('RGB',(1080,578),bg);ImageDraw.Draw(im).text((12,9),title+' — complete preparation, strike and recovery',font=font,fill='white');im.paste(panel('right',f),(0,38));im.paste(panel('front_right',f),(540,38));ims.append(im)
path=O/'two_angles.gif';ims[0].save(path,save_all=True,append_images=ims[1:],duration=50,loop=0,optimize=False,disposal=2)
result=dict(action=title,media=media,paired=str(path),paired_sha256=sha(path),timelines=timelines,native_art_edits=False,author_review='pending',installed=False)
(H/'media_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))

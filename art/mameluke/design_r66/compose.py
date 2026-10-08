"""Compose unchanged native renders into review media; no rendered-art edits."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,argparse
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r66')
a=argparse.ArgumentParser();a.add_argument('--mode',default='review');opt=a.parse_args()
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
bg=(37,39,45);views=('right','front_right','arm')
frames=list(range(0,100,2)) if opt.mode=='review' else [0,10,24,32,40,50,70,98]
def panel(v,f,size=540):
    im=Image.open(O/opt.mode/v/f'p{f:03d}.png').convert('RGBA')
    if size!=540:im=im.resize((size,size),Image.Resampling.LANCZOS)
    out=Image.new('RGB',im.size,bg);out.paste(im,mask=im.getchannel('A'));return out
sheet=Image.new('RGB',(len(frames if opt.mode=='probe' else [0,10,24,32,40,50,70,98])*270,3*300),bg)
draw=ImageDraw.Draw(sheet)
for r,v in enumerate(views):
    for col,f in enumerate([0,10,24,32,40,50,70,98]):
        x,y=col*270,r*300;draw.text((x+8,y+6),f'{v}   {f/40:.2f}s',font=small,fill='white')
        sheet.paste(panel(v,f,270),(x,y+30))
jpg=O/f'lance_{opt.mode}_timeline.jpg';sheet.save(jpg,quality=94)
if opt.mode=='probe':print(jpg);raise SystemExit(0)
gif_paths={}
for v in views:
    ims=[]
    for f in frames:
        out=Image.new('RGB',(540,578),bg);d=ImageDraw.Draw(out)
        d.text((12,9),f'Mameluke lance thrust — {v}',font=font,fill='white');out.paste(panel(v,f),(0,38));ims.append(out)
    path=O/f'lance_{v}_r66.gif';ims[0].save(path,save_all=True,append_images=ims[1:],duration=50,loop=0,optimize=False,disposal=2)
    gif_paths[v]=dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),frames=50,duration_ms=2500)
ims=[]
for f in frames:
    out=Image.new('RGB',(1080,578),bg);d=ImageDraw.Draw(out)
    d.text((12,9),'Mameluke — complete 2.5-second lance thrust',font=font,fill='white')
    out.paste(panel('right',f),(0,38));out.paste(panel('front_right',f),(540,38));ims.append(out)
pair=O/'lance_two_angles_r66.gif';ims[0].save(pair,save_all=True,append_images=ims[1:],duration=50,loop=0,optimize=False,disposal=2)
receipt=dict(media=gif_paths,paired=str(pair),paired_sha256=hashlib.sha256(pair.read_bytes()).hexdigest(),
    sheet=str(jpg),sheet_sha256=hashlib.sha256(jpg.read_bytes()).hexdigest(),native_art_edits=False,
    author_review='pending',installed=False)
(H/'media_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps(receipt,indent=2))

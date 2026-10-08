"""Layout native saved-scene frames only; no generated motion or raster edits."""
from pathlib import Path
import json,sys,hashlib
from PIL import Image,ImageDraw,ImageFont
from timing import TABLES
ROOT=Path(__file__).resolve().parent
stroke=sys.argv[1];t=TABLES[stroke];H=ROOT/stroke;O=Path('D:/CodexArt/shcde-mameluke-design/design_r69')/stroke
b=json.loads((H/'bake_receipt.json').read_text());assert b['save_reopen_verified']
r=json.loads((H/'render_receipt.json').read_text());assert r['frames_per_view']==t['frames']//2
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(b['scene'])==b['sha256']
frames=list(range(0,t['frames'],2));bg=(37,39,45)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14)
def panel(view,f,size):
    source=O/'review'/view/f'p{f:03d}.png'
    im=Image.open(source).convert('RGBA').resize((size,size),Image.Resampling.LANCZOS)
    p=Image.new('RGB',(size,size),bg);p.paste(im,mask=im.getchannel('A'));return p
out=[];timelines={};media={}
for view in ['right','front_right']:
    ims=[]
    for f in frames:
        im=Image.new('RGB',(540,575),bg);ImageDraw.Draw(im).text((10,8),stroke.capitalize()+' saber cut — shorter complete loop',font=font,fill='white');im.paste(panel(view,f,540),(0,35));ims.append(im)
    path=O/(view+'.gif');ims[0].save(path,save_all=True,append_images=ims[1:],duration=50,loop=0,optimize=False,disposal=2)
    media[view]=dict(path=str(path),sha256=sha(path))
    for page in range((len(frames)+24)//25):
        selected=frames[page*25:(page+1)*25];height=((len(selected)+4)//5)*270
        sheet=Image.new('RGB',(1250,height),bg)
        for n,f in enumerate(selected):
            xx=n%5*250;yy=n//5*270
            ImageDraw.Draw(sheet).text((xx+6,yy+3),('side' if view=='right' else 'quarter')+f' {f/40:.2f}s',font=small,fill='white');sheet.paste(panel(view,f,250),(xx,yy+20))
        path=O/f'timeline_{view}_{page+1}.jpg';sheet.save(path,quality=94);timelines[str(path)]=sha(path)
for f in frames:
    im=Image.new('RGB',(1080,575),bg);ImageDraw.Draw(im).text((10,8),stroke.capitalize()+f' saber cut / {t["frames"]/40:.2f}s / preparation, strike and recovery',font=font,fill='white')
    im.paste(panel('right',f,540),(0,35));im.paste(panel('front_right',f,540),(540,35));out.append(im)
path=O/'two_angles.gif';out[0].save(path,save_all=True,append_images=out[1:],duration=50,loop=0,optimize=False,disposal=2)
for p in [path]+[Path(v['path']) for v in media.values()]:
    with Image.open(p) as gif:
        duration=0
        for n in range(gif.n_frames):gif.seek(n);duration+=gif.info['duration']
        assert gif.n_frames==len(frames) and duration==t['frames']*25
report=dict(stroke=stroke,paired=str(path),paired_sha256=sha(path),media=media,timelines=timelines,frames=len(frames),duration_ms=t['frames']*25,native_saved_scene_sha256=b['sha256'],author_review='pending',installed=False,native_art_edits=False)
(H/'media_receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))

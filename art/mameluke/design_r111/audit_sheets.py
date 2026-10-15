"""Complete chronological inspection sheets from hashed native PNGs."""
from pathlib import Path
import sys,json,hashlib,math
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r111');OUT=O/'self_review';OUT.mkdir(exist_ok=True)
style=sys.argv[1];rows=json.loads((H/(style+'_render_receipt.json')).read_text())['images'];bank=json.loads((H/(style+'_scene_receipt.json')).read_text());BG=(35,38,44)
def picture(p):
    im=Image.open(p).convert('RGBA');b=Image.new('RGBA',im.size,BG+(255,));b.alpha_composite(im);return b.convert('RGB')
for ident,p in bank['presets'].items():
    pieces=[]
    for view in ['quarter','right']:
        frames=sorted([v for v in rows if v['id']==ident and v['stage']=='loop' and v['view']==view],key=lambda v:v['frame']);assert [v['frame'] for v in frames]==list(range(1,p['end'],2))
        sheet=Image.new('RGB',(8*192,math.ceil(len(frames)/8)*214+28),BG);draw=ImageDraw.Draw(sheet);draw.text((7,7),ident+' / '+view+' / complete original time',fill='white')
        for i,row in enumerate(frames):
            assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256'];im=picture(row['path']);im.thumbnail((192,192));x=i%8*192;y=i//8*214+28;sheet.paste(im,(x,y));draw.text((x+4,y+192),f"{(row['frame']-1)/40:.3f}s",fill='white')
        pieces.append(sheet)
    both=Image.new('RGB',(pieces[0].width,sum(im.height for im in pieces)),BG);both.paste(pieces[0],(0,0));both.paste(pieces[1],(0,pieces[0].height));both.save(OUT/(ident+'_timeline.jpg'),quality=96)
    proofs=[v for v in rows if v['id']==ident and v['stage']=='proof'];assert len(proofs)==9
    sheet=Image.new('RGB',(3*380,3*410),BG);draw=ImageDraw.Draw(sheet)
    for i,row in enumerate(proofs):
        im=picture(row['path']);im.thumbnail((380,380));x=i%3*380;y=i//3*410;sheet.paste(im,(x,y));draw.text((x+5,y+382),row['view']+f" / {(row['frame']-1)/40:.3f}s",fill='white')
    sheet.save(OUT/(ident+'_proofs.jpg'),quality=96)
print('Complete native review sheets:',style,OUT)

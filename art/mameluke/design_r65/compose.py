"""Unchanged native PNGs: full single-action loop and descending-only excerpt."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r65')
bg=(37,39,45);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)

def frame(f,title):
    out=Image.new('RGB',(1280,684),bg);d=ImageDraw.Draw(out)
    d.text((20,11),'Mameluke — '+title+' — side',font=font,fill='white')
    d.text((660,11),'Front quarter — native motion speed',font=font,fill='white')
    for i,v in enumerate(('right','front_right')):
        im=Image.open(O/'review'/v/f'p{f:03d}.png').convert('RGBA')
        out.paste(im,(i*640,44),im.getchannel('A'))
    return out

full=[frame(f,'one cut + recovery') for f in range(0,72,2)]
gif=O/'sabre_single_downward_cut_full.gif'
full[0].save(gif,save_all=True,append_images=full[1:],duration=50,loop=0,optimize=False,disposal=2)
cut=[frame(f,'descending cut only') for f in range(10,54,2)]
paused=cut[-1].copy();d=ImageDraw.Draw(paused);d.rectangle((640,0,1280,43),fill=bg)
d.text((660,11),'Low finish — end of excerpt paused',font=font,fill='white');cut.append(paused)
excerpt=O/'sabre_continuous_downward_cut_only.gif'
cut[0].save(excerpt,save_all=True,append_images=cut[1:],duration=[50]*22+[600],loop=0,optimize=False,disposal=2)
sheet=Image.new('RGB',(1280,1056),bg);d=ImageDraw.Draw(sheet)
fs=(24,28,32,36,44,52,60,68)
for i,f in enumerate(fs):
    x=(i%4)*320;y=(i//4)*352
    d.text((x+10,y+6),f'Frame {f}',fill='white',font=small)
    im=Image.open(O/'review/front_right'/f'p{f:03d}.png').convert('RGBA').resize((320,320),Image.Resampling.LANCZOS)
    sheet.paste(im,(x,y+30),im.getchannel('A'))
# Side view of the low draw-through / finish and return.
for i,f in enumerate((28,36,52,68)):
    x=i*320;y=704;d.text((x+10,y+6),f'Side frame {f}',fill='white',font=small)
    im=Image.open(O/'review/right'/f'p{f:03d}.png').convert('RGBA').resize((320,320),Image.Resampling.LANCZOS)
    sheet.paste(im,(x,y+30),im.getchannel('A'))
jpg=O/'sabre_single_cut_review.jpg';sheet.save(jpg,quality=94)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=dict(full_loop=str(gif),full_loop_sha256=sha(gif),full_duration_ms=1800,
    cut_excerpt=str(excerpt),cut_excerpt_sha256=sha(excerpt),cut_source_frames=list(range(10,54,2)),cut_motion_duration_ms=1100,presentation_pause_ms=600,
    sheet=str(jpg),sheet_sha256=sha(jpg),source='Untouched native PNGs; composition and GIF playback only.',
    author_review='pending',installed=False)
(H/'media_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps(receipt,indent=2))

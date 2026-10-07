"""Layout only: unpainted native Cycles renders for author review."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r56')
bg=(32,33,37);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
def tile(path):
    a=Image.open(path).convert('RGBA');im=Image.new('RGBA',a.size,(*bg,255));im.alpha_composite(a);return im.convert('RGB')
board=Image.new('RGB',(1280,690),bg);d=ImageDraw.Draw(board)
for j,label in enumerate(('before','after')):
    board.paste(tile(O/'stills'/f'{label}_top_p00.png'),(j*640,50))
    d.text((j*640+14,14),'Before: exposed gap' if j==0 else 'After: matching armor underlap',font=font,fill='white')
board.save(O/'saddle_gap_before_after.jpg',quality=96)
frames=[]
for ph in range(0,32,2):
    paths=[O/'frames'/v/f'{ph:02d}.png' for v in ('full','left')]
    if not all(p.exists() for p in paths):continue
    im=Image.new('RGB',(1024,554),bg);d=ImageDraw.Draw(im)
    for j,p in enumerate(paths):im.paste(tile(p),(j*512,42))
    d.text((10,9),f'R56 saddle coverage / original horse motion / phase {ph:02d}',font=font,fill='white');frames.append(im)
if len(frames)==16:
    frames[0].save(O/'saddle_coverage_gallop.gif',save_all=True,append_images=frames[1:],duration=50,loop=0)
    contact=Image.new('RGB',(1280,1360),bg);d=ImageDraw.Draw(contact)
    for i,ph in enumerate(range(0,32,2)):
        x,y=(i%4)*320,(i//4)*340
        contact.paste(tile(O/'frames'/'left'/f'{ph:02d}.png').resize((320,320),Image.Resampling.LANCZOS),(x,y+20));d.text((x+4,y),str(ph),font=font,fill='white')
    contact.save(O/'coverage_complete_stride.jpg',quality=95)
media=[p for p in (O/'saddle_gap_before_after.jpg',O/'saddle_coverage_gallop.gif',O/'coverage_complete_stride.jpg') if p.exists()]
(H/'media_receipt.json').write_text(json.dumps({'media':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in media],'native_Cycles_render':True,'compositing_only':True,'complete_cycle':len(frames)==16,'author_review':'pending'},indent=2),encoding='utf-8')
print('## R56 board ready; complete cycle:',len(frames)==16)

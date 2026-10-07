"""Native before/after still and full-stride review media."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;OUT=Path('D:/CodexArt/shcde-mameluke-design/design_r52')
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);bg=(32,33,37)
def tile(p):
    im=Image.open(p).convert('RGBA');back=Image.new('RGBA',im.size,(*bg,255));back.alpha_composite(im);return back.convert('RGB')
board=Image.new('RGB',(1280,690),bg);d=ImageDraw.Draw(board)
for j,name in enumerate(('before','after')):
    board.paste(tile(OUT/'stills'/f'{name}_rump_p25.png'),(j*640,50))
    d.text((j*640+12,12),'Before: R51j tail trim' if j==0 else 'After: trim follows the tail-opening edge',font=font,fill='white')
dest=OUT/'tail_trim_before_after_p25.jpg';board.save(dest,quality=96)
frames=[]
for ph in range(0,32,2):
    board=Image.new('RGB',(1024,556),bg);d=ImageDraw.Draw(board)
    for j,view in enumerate(('side','rump')):board.paste(tile(OUT/'frames'/view/f'{ph:02d}.png'),(j*512,44))
    d.text((10,10),f'R52 tail trim / unchanged gallop and barding / phase {ph:02d}',font=font,fill='white');frames.append(board)
gif=OUT/'tail_trim_gallop_review.gif';frames[0].save(gif,save_all=True,append_images=frames[1:],duration=50,loop=0)
sheet=Image.new('RGB',(1280,1360),bg);d=ImageDraw.Draw(sheet)
for i,ph in enumerate(range(0,32,2)):
    x,y=(i%4)*320,(i//4)*340;sheet.paste(tile(OUT/'frames'/'rump'/f'{ph:02d}.png').resize((320,320),Image.Resampling.LANCZOS),(x,y+20));d.text((x+4,y),f'phase {ph:02d}',font=font,fill='white')
contact=OUT/'rump_complete_stride.jpg';sheet.save(contact,quality=95)
side=Image.new('RGB',(1280,1360),bg);d=ImageDraw.Draw(side)
for i,ph in enumerate(range(0,32,2)):
    x,y=(i%4)*320,(i//4)*340;side.paste(tile(OUT/'frames'/'side'/f'{ph:02d}.png').resize((320,320),Image.Resampling.LANCZOS),(x,y+20));d.text((x+4,y),f'phase {ph:02d}',font=font,fill='white')
side_dest=OUT/'side_complete_stride.jpg';side.save(side_dest,quality=95)
(H/'board_receipt.json').write_text(json.dumps({'media':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in (dest,gif,contact,side_dest)],'gif_cycle_ms':800,'source':'Native 3D rendered frames; compositing/layout only, no image repaint'},indent=2)+'\n')
print(dest);print(gif)

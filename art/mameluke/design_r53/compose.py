"""Matched R52/R53 material renders at real gallop timing."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design/design_r53');bg=(32,33,37);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
def tile(path):
 im=Image.open(path).convert('RGBA');base=Image.new('RGBA',im.size,(*bg,255));base.alpha_composite(im);return base.convert('RGB')
media=[]
for ph in (8,25):
 board=Image.new('RGB',(1280,690),bg);draw=ImageDraw.Draw(board)
 for j,label in enumerate(('before','after')):
  board.paste(tile(D/'stills'/f'{label}_rump_p{ph:02d}.png'),(j*640,50));draw.text((j*640+12,12),'Before: top follows haunch deformation' if j==0 else 'After: crown holds its shape with the croup',font=font,fill='white')
 p=D/f'final_crown_before_after_p{ph:02d}.jpg';board.save(p,quality=96);media.append(p)
for view in ('rump','side','game'):
 frames=[]
 for ph in range(0,32,2):
  board=Image.new('RGB',(1024,556),bg);draw=ImageDraw.Draw(board)
  for j,label in enumerate(('before','after')):board.paste(tile(D/'frames'/f'{label}_{view}'/f'{ph:02d}.png'),(j*512,44))
  draw.text((12,10),f'Before R52                                   After R53 / phase {ph:02d}',font=font,fill='white');frames.append(board)
 p=D/f'final_crown_gallop_{view}_comparison.gif';frames[0].save(p,save_all=True,append_images=frames[1:],duration=50,loop=0);media.append(p)
 sheet=Image.new('RGB',(1280,1360),bg);draw=ImageDraw.Draw(sheet)
 for i,ph in enumerate(range(0,32,2)):
  x,y=(i%4)*320,(i//4)*340;sheet.paste(tile(D/'frames'/f'after_{view}'/f'{ph:02d}.png').resize((320,320),Image.Resampling.LANCZOS),(x,y+20));draw.text((x+4,y),f'phase {ph:02d}',font=font,fill='white')
 p=D/f'final_crown_complete_stride_{view}.jpg';sheet.save(p,quality=95);media.append(p)
(H/'board_receipt.json').write_text(json.dumps({'media':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in media],'gif_cycle_ms':800,'source':'Native 3D rendered frames, matched cameras; layout only'},indent=2)+'\n');print('\n'.join(str(p) for p in media))

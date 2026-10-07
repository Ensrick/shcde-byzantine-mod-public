"""Native before/after review; image layout only, no sprite or model edits."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design/design_r54');BEFORE=D.parent/'design_r53';bg=(32,33,37);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',21)
def tile(p):
 im=Image.open(p).convert('RGBA');base=Image.new('RGBA',im.size,(*bg,255));base.alpha_composite(im);return base.convert('RGB')
media=[]
for ph in (8,25):
 board=Image.new('RGB',(1280,690),bg);dr=ImageDraw.Draw(board)
 for j,label in enumerate(('before','after')):
  board.paste(tile(D/'stills'/f'{label}_rump_p{ph:02d}.png'),(j*640,50));dr.text((j*640+12,12),'Rejected R53: static inflated crown' if j==0 else 'R54: fitted to corrected upper rump',font=font,fill='white')
 p=D/f'close_fit_before_after_p{ph:02d}.jpg';board.save(p,quality=96);media.append(p)
for view in ('rump','side','game'):
 frames=[]
 for ph in range(0,32,2):
  board=Image.new('RGB',(1024,556),bg);dr=ImageDraw.Draw(board);board.paste(tile(BEFORE/'frames'/f'after_{view}'/f'{ph:02d}.png'),(0,44));board.paste(tile(D/'frames'/f'after_{view}'/f'{ph:02d}.png'),(512,44));dr.text((12,10),f'Rejected R53                                R54 close fit / phase {ph:02d}',font=font,fill='white');frames.append(board)
 p=D/f'close_fit_gallop_{view}_comparison.gif';frames[0].save(p,save_all=True,append_images=frames[1:],duration=50,loop=0);media.append(p)
 sheet=Image.new('RGB',(1280,1360),bg);dr=ImageDraw.Draw(sheet)
 for i,ph in enumerate(range(0,32,2)):
  x,y=(i%4)*320,(i//4)*340;sheet.paste(tile(D/'frames'/f'after_{view}'/f'{ph:02d}.png').resize((320,320),Image.Resampling.LANCZOS),(x,y+20));dr.text((x+4,y),f'phase {ph:02d}',font=font,fill='white')
 p=D/f'close_fit_complete_stride_{view}.jpg';sheet.save(p,quality=95);media.append(p)
(H/'board_receipt.json').write_text(json.dumps({'media':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in media],'cycle_ms':800,'source':'native 3D frames; R53 after-frames are the rejected before baseline'},indent=2)+'\n')
print('\n'.join(str(p) for p in media))

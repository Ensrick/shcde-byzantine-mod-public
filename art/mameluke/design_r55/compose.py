"""Label native Workbench geometry proofs (no image generation or art edits)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys
O=Path('D:/CodexArt/shcde-mameluke-design/design_r55')
SUPPORT='--support' in sys.argv
SUB='support_frames' if SUPPORT else 'frames';PREFIX='support_binding' if SUPPORT else 'no_physics'
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
for view in ('rump','side'):
 frames=[]
 for ph in range(0,32,2):
  canvas=Image.new('RGB',(1024,552),(35,35,35));draw=ImageDraw.Draw(canvas)
  labels=(('skin','Rigid armor / original horse skin'),('rigid','Rigid armor / upper haunch tied to Back')) if SUPPORT else (('skin','Original moving skin / fitting'),('rigid','Original standing shape / rigid attachment'))
  for col,(kind,label) in enumerate(labels):
   canvas.paste(Image.open(O/SUB/f'{kind}_{view}'/f'{ph:02d}.png').convert('RGB'),(512*col,40))
   draw.text((512*col+12,10),label,fill='white',font=font)
  draw.text((14,527),f'Phase {ph:02d}/32 | isolated diagnostic | gold = rear closure',fill='white',font=font)
  frames.append(canvas)
 frames[0].save(O/f'{PREFIX}_{view}.gif',save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=True)
 sheet=Image.new('RGB',(1024,552*4),(35,35,35))
 for row,i in enumerate((0,4,8,12)):sheet.paste(frames[i],(0,552*row))
 sheet.save(O/f'{PREFIX}_{view}_phases.jpg',quality=90)
 frames[4].save(O/f'{PREFIX}_{view}_p08.jpg',quality=92)
if SUPPORT:
 sheet=Image.new('RGB',(2048,1056),(35,35,35))
 for ph in range(0,32,2):
  col=ph//2%8;row=ph//16
  for v,offset in (('rump',0),('side',264)):
   shot=Image.open(O/SUB/f'rigid_{v}'/f'{ph:02d}.png').convert('RGB').resize((256,256))
   sheet.paste(shot,(col*256,row*528+offset))
 sheet.save(O/'support_binding_complete_stride.jpg',quality=92)
print('R55 labeled diagnostic GIFs and selected phases saved')

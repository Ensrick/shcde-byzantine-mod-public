"""Arrange real Blender frames only."""
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
for kind,fps,stride in [('rest_ready',40,3),('plume_probe',30,6)]:
 dirs=[HERE/'frames'/kind/view for view in ('three_quarter','side')]
 if not all(d.exists() for d in dirs):continue
 seq=[[p for p in sorted(d.glob('*.png'))] for d in dirs]
 assert [p.name for p in seq[0]]==[p.name for p in seq[1]]
 frames=[]
 for paths in zip(*seq):
  out=Image.new('RGB',(672,398),(58,62,65));draw=ImageDraw.Draw(out)
  for i,p in enumerate(paths):
   im=Image.open(p).convert('RGBA');out.paste(im,(336*i,30),im);draw.text((336*i+10,9),('Three-quarter','Side')[i],fill='white')
  frames.append(out)
 frames[0].save(HERE/f'{kind}.gif',save_all=True,append_images=frames[1:],duration=round(stride/fps*1000),loop=0,disposal=2)
 print(kind,len(frames))
for kind in ('rest_ready','plume_probe'):
 paths=list((HERE/'proof'/kind).glob('*/*.png'))
 if not paths:continue
 views=('front','side','back','three_quarter');rows=[]
 for view in views:
  row=[]
  for p in sorted((HERE/'proof'/kind/view).glob('*.png')):
   im=Image.open(p).convert('RGBA');tile=Image.new('RGB',(336,398),(58,62,65));tile.paste(im,(0,30),im);ImageDraw.Draw(tile).text((10,10),f'{view} / frame {p.stem}',fill='white');row.append(tile)
  rows.append(row)
 out=Image.new('RGB',(max(map(len,rows))*336,len(rows)*398),(58,62,65))
 for y,row in enumerate(rows):
  for x,im in enumerate(row):out.paste(im,(336*x,398*y))
 out.save(HERE/f'{kind}_angles.png')

"""Arrange actual renders, preserving the six-second inspection cadence."""
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
for kind in ('proof','frames'):
 folders=[HERE/(kind+'_head_locked_v2')/label for label in ('before','after')]
 seq=[sorted(folder.glob('*.png')) for folder in folders]
 if not seq[0] or [p.name for p in seq[0]]!=[p.name for p in seq[1]]:continue
 frames=[]
 for pair in zip(*seq):
  canvas=Image.new('RGB',(720,430),(58,62,65));draw=ImageDraw.Draw(canvas)
  for i,path in enumerate(pair):
   im=Image.open(path).convert('RGBA');canvas.paste(im,(360*i,30),im);draw.text((360*i+8,8),('Before','After')[i]+' / head stabilized / '+path.stem,fill='white')
  frames.append(canvas)
 if kind=='frames':
  assert len(frames)==61
  frames[0].save(HERE/'plume_before_after.gif',save_all=True,append_images=frames[1:-1],duration=100,loop=0,disposal=2)
 indices=list(range(len(frames))) if kind=='proof' else [round(i*(len(frames)-1)/5) for i in range(6)]
 sheet=Image.new('RGB',(720,430*len(indices)),(58,62,65))
 for y,index in enumerate(indices):sheet.paste(frames[index],(0,430*y))
 sheet.save(HERE/('plume_'+kind+'_sheet.png'))
print('Matched plume comparison assembled from real render frames.')

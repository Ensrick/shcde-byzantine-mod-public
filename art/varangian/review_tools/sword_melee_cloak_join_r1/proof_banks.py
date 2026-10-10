"""Nine diagnostic native phases per view, not complete-clip review."""
from PIL import Image,ImageDraw
from common import *
for view in ('game','quarter','side'):
 files=sorted((OUT/'proof'/view).glob('*.png'))
 assert [int(p.stem) for p in files]==[0,12,24,36,54,72,100,132,162]
 sheet=Image.new('RGB',(1200,1200),(42,45,48))
 for i,p in enumerate(files):
  im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(42,45,48,255));bg.alpha_composite(im)
  bg=bg.convert('RGB');ImageDraw.Draw(bg).text((8,8),f'{view} {p.stem}',fill='white')
  sheet.paste(bg,((i%3)*400,(i//3)*400))
 sheet.save(OUT/f'{view}_proof_bank.jpg',quality=94)

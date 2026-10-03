"""Present the original renders without editing their contents."""
from pathlib import Path
from PIL import Image, ImageDraw
out=Path(__file__).resolve().parent
canvas=Image.new('RGB',(1400,900),(35,35,38))
draw=ImageDraw.Draw(canvas)
for i,(name,label) in enumerate([('front_full','Original complete outfit'),('front_waist','Lamellar continues below the belt')]):
 im=Image.open(out/'frames'/f'{name}.png').convert('RGBA')
 bg=Image.new('RGBA',im.size,(35,35,38,255));bg.alpha_composite(im)
 canvas.paste(bg.convert('RGB'),(i*700,40))
 draw.text((i*700+15,12),label,fill=(240,240,240))
canvas.save(out/'original_nordwar_skirt.jpg',quality=91)
print(out/'original_nordwar_skirt.jpg')

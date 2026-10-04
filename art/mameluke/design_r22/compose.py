from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;out=H/'review';bg=(36,39,45)
def tile(path):
 im=Image.open(path).convert('RGBA');b=Image.new('RGBA',im.size,bg+(255,));b.alpha_composite(im);return b.convert('RGB')
canvas=Image.new('RGB',(1500,790),bg);d=ImageDraw.Draw(canvas)
for x,(name,label) in enumerate((('before_quarter','Before'),('after_quarter','After: pointed, upturned toe'))):
 canvas.paste(tile(out/f'{name}.png'),(750*x,40));d.text((750*x+20,15),label,fill='white')
canvas.save(out/'boot_comparison.jpg',quality=95)
canvas=Image.new('RGB',(2250,790),bg);d=ImageDraw.Draw(canvas)
for x,(name,label) in enumerate((('after_front','Front'),('after_side','Side'),('after_rear','Rear'))):
 canvas.paste(tile(out/f'{name}.png'),(750*x,40));d.text((750*x+20,15),label,fill='white')
canvas.save(out/'boot_angles.jpg',quality=95)
tile(out/'after_mounted.png').save(out/'mounted.jpg',quality=95)

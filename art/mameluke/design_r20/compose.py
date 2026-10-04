from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;out=H/'review';bg=(36,39,45)
def tile(path):
 im=Image.open(path).convert('RGBA');b=Image.new('RGBA',im.size,bg+(255,));b.alpha_composite(im);return b.convert('RGB')
canvas=Image.new('RGB',(1400,890),bg);d=ImageDraw.Draw(canvas)
for x,(name,label) in enumerate((('red_mounted','Red team'),('blue_mounted','Blue team'))):
 canvas.paste(tile(out/f'{name}.png'),(700*x,40));d.text((700*x+20,15),label,fill='white')
canvas.save(out/'trousers_team_colors.jpg',quality=95)
canvas=Image.new('RGB',(1400,890),bg);d=ImageDraw.Draw(canvas)
for x,(name,label) in enumerate((('red_front','Front'),('red_side','Side'))):
 canvas.paste(tile(out/f'{name}.png'),(700*x,40));d.text((700*x+20,15),label,fill='white')
canvas.save(out/'trousers_angles.jpg',quality=95)
tile(out/'red_detail.png').save(out/'trouser_detail.jpg',quality=95)

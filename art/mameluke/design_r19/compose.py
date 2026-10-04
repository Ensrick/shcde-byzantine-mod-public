from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;out=H/'review';bg=(36,39,45)
def tile(path):
 im=Image.open(path).convert('RGBA');b=Image.new('RGBA',im.size,bg+(255,));b.alpha_composite(im);return b.convert('RGB')
canvas=Image.new('RGB',(1950,800),bg);d=ImageDraw.Draw(canvas)
for x,name in enumerate(('front','side','rear')):
 canvas.paste(tile(out/f'{name}.png'),(650*x,40));d.text((650*x+20,15),name.title(),fill='white')
canvas.save(out/'arm_angles.jpg',quality=95)
canvas=Image.new('RGB',(1300,800),bg);d=ImageDraw.Draw(canvas)
for x,(path,label) in enumerate(((H.parent/'design_r18/review/after_front.png','R18 — previous elbow'),(out/'front.png','R19 — forward hinge bend'))):
 canvas.paste(tile(path),(650*x,40));d.text((650*x+20,15),label,fill='white')
canvas.save(out/'elbow_comparison.jpg',quality=95)
tile(out/'elbow_detail.png').save(out/'elbow_detail.jpg',quality=95)

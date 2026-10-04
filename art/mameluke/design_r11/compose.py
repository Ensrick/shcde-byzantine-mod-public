from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent/'review'
bg=(37,40,46)
def panel(names,out):
 imgs=[]
 for name in names:
  raw=Image.open(H/f'{name}.png').convert('RGBA');canvas=Image.new('RGB',raw.size,bg);canvas.paste(raw,mask=raw.getchannel('A'));imgs.append(canvas)
 result=Image.new('RGB',(sum(im.width for im in imgs),max(im.height for im in imgs)+45),bg);draw=ImageDraw.Draw(result);x=0
 for name,im in zip(names,imgs):
  result.paste(im,(x,45));draw.text((x+20,15),name.title(),fill='white');x+=im.width
 result.save(H/out,quality=96)
panel(['front','quarter','side'],'face_angles.jpg')
panel(['mounted'],'mounted.jpg')

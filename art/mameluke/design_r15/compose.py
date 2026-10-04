from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent/'review';bg=(37,40,46)
def load(name):
 raw=Image.open(H/f'{name}.png').convert('RGBA');im=Image.new('RGB',raw.size,bg);im.paste(raw,mask=raw.getchannel('A'));return im
for view in ('front','mounted'):
 ims=[load(state+'_'+view) for state in ('before','after')];sheet=Image.new('RGB',(sum(im.width for im in ims),max(im.height for im in ims)+45),bg);d=ImageDraw.Draw(sheet);x=0
 for state,im in zip(('Before','After'),ims):sheet.paste(im,(x,45));d.text((x+20,15),state,fill='white');x+=im.width
 sheet.save(H/(view+'_comparison.jpg'),quality=96)
sheet=Image.new('RGB',(2160,865),bg);d=ImageDraw.Draw(sheet)
for i,view in enumerate(('front','quarter','side')):sheet.paste(load('after_'+view),(i*720,45));d.text((i*720+20,15),view.title(),fill='white')
sheet.save(H/'gold_trim_angles.jpg',quality=96)
im=load('after_mounted');im.save(H/'gold_trim_mounted.jpg',quality=96)

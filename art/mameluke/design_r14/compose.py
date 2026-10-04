from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent/'review';bg=(37,40,46)
def load(name):
 raw=Image.open(H/f'{name}.png').convert('RGBA');im=Image.new('RGB',raw.size,bg);im.paste(raw,mask=raw.getchannel('A'));return im
for view in ('front','true_side'):
 sheet=Image.new('RGB',(1300,745),bg);d=ImageDraw.Draw(sheet)
 for i,state in enumerate(('before','after')):sheet.paste(load(f'{state}_{view}'),(i*650,45));d.text((i*650+20,15),state.title(),fill='white')
 sheet.save(H/f'{view}_comparison.jpg',quality=96)
sheet=Image.new('RGB',(1950,745),bg);d=ImageDraw.Draw(sheet)
for i,(view,label) in enumerate((('front','Front'),('true_side','True side'),('quarter','Quarter'))):sheet.paste(load('after_'+view),(i*650,45));d.text((i*650+20,15),label,fill='white')
sheet.save(H/'helmet_skin_angles.jpg',quality=96)

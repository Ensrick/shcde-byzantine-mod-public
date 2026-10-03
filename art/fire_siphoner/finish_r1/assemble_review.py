"""Compose only real rendered pixels; Pillow is used for layout and GIFs."""
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent/'review'
def tile(path,label):
 im=Image.open(path).convert('RGBA');out=Image.new('RGB',(im.width,im.height+25),(226,226,226));out.paste(im,(0,25),im.getchannel('A'));ImageDraw.Draw(out).text((8,7),label,fill=(20,20,20));return out
if (HERE/'aim/aim_high_side.png').exists():
 result=Image.new('RGB',(1200,1395),(226,226,226))
 for y,(name,label) in enumerate((('aim_low','Low: -6 degrees'),('aim','Approved middle'),('aim_high','High: +6 degrees'))):
  for x,angle in enumerate(('front','quarter','side')):result.paste(tile(HERE/'aim'/(name+'_'+angle+'.png'),label+' / '+angle),(400*x,465*y))
 result.save(HERE/'aim_comparison.png')
for output,prefix,labels in (('aim_cycles.gif','aim_loop_',('low','high')),('deaths.gif','death_',('arrow','forward'))):
 folders=[HERE/(prefix+label) for label in labels]
 if not all(len(list(folder.glob('*.png')))==31 for folder in folders):continue
 frames=[]
 for i in range(31):
  cells=[tile(folder/f'{i:03d}.png',label) for folder,label in zip(folders,labels)];out=Image.new('RGB',(sum(c.width for c in cells),cells[0].height));x=0
  for cell in cells:out.paste(cell,(x,0));x+=cell.width
  frames.append(out)
 frames[0].save(HERE/output,save_all=True,append_images=frames[1:],duration=[100]*30+[300],loop=0,disposal=2,optimize=False)
labels=('rest','ready','inspection','walk','run','vertical','diagonal','cheer')
if all((HERE/'cores'/label/'001.png').exists() for label in labels):
 out=Image.new('RGB',(1280,1620),(226,226,226))
 for i,label in enumerate(labels):
  for phase in range(2):out.paste(tile(HERE/'cores'/label/f'{phase:03d}.png',label+f' / sample {phase+1}'),((i%4)*320,(i//4*2+phase)*405))
 out.save(HERE/'all_core_actions.png')
print('Available review media:',[p.name for p in HERE.iterdir() if p.is_file()])

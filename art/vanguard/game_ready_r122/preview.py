"""Preview the exact finished sprite RGB/mask, using the game's team-tint equation."""
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
root=Path(json.loads((Path(__file__).parent/'plan.json').read_text())['output'])
colours={'Red':(230,45,35),'Blue':(45,85,220),'Green':(60,170,60),'Yellow':(235,200,40)}
def tint(d,f,colour):
    a=np.asarray(Image.open(d/f['image']).convert('RGBA')).copy()
    mask=np.asarray(Image.open(d/f['mask']).convert('RGBA'))
    r=mask[:,:,0:1].astype(float)/255
    a[:,:,:3]=np.rint(a[:,:,:3]*((1-r)+r*np.array(colour)/255)).astype(np.uint8)
    return Image.fromarray(a)
sheet=Image.new('RGB',(1080,612),(42,39,35));draw=ImageDraw.Draw(sheet)
draw.text((12,8),'Vanguard R122: model-derived masks, game tint formula (approximate palette), native size',fill='white')
d=root/'frames/thrust';m=json.loads((d/'frames.json').read_text())
for j,(label,colour) in enumerate(colours.items()):
    for facing in range(8):
        f=next(f for f in m['frames'] if f['phase']==0 and f['facing']==facing)
        im=tint(d,f,colour).crop((134,134,250,264));bg=Image.new('RGBA',im.size,(122,104,74,255));bg.alpha_composite(im)
        x=facing*135;y=32+j*145;draw.text((x+4,y),label+' / '+str(facing),fill='white');sheet.paste(bg.convert('RGB'),(x+8,y+16))
sheet.save(root/'team_colour_preview.png');sheet.resize((2160,1224),Image.Resampling.NEAREST).save(root/'team_colour_preview_2x.png')
for group in ['thrust','overhead','passing_cut','cheer']:
    d=root/'frames'/group
    if not (d/'frames.json').exists():continue
    m=json.loads((d/'frames.json').read_text());frames=[]
    bounds=[f['finished_bounds'] for f in m['frames']]
    box=(min(b[0] for b in bounds)-4,min(b[1] for b in bounds)-4,max(b[2] for b in bounds)+4,max(b[3] for b in bounds)+4)
    width=(box[2]-box[0])*2;height=(box[3]-box[1])*2
    for phase in sorted({f['phase'] for f in m['frames']}):
        sheet=Image.new('RGB',(width*3,height+16),(122,104,74));draw=ImageDraw.Draw(sheet)
        for i,facing in enumerate([2,3,5]):
            f=next(f for f in m['frames'] if f['phase']==phase and f['facing']==facing)
            im=tint(d,f,colours['Red']).crop(box)
            bg=Image.new('RGBA',im.size,(122,104,74,255));bg.alpha_composite(im)
            im=bg.convert('RGB').resize((width,height),Image.Resampling.NEAREST)
            # Side-by-side 2x panels cropped only from empty canvas.
            sheet.paste(im,(i*width,16));draw.text((i*width+4,2),group+' facing '+str(facing),fill='white')
        frames.append(sheet)
    frames[0].save(root/(group+'_game.gif'),save_all=True,append_images=frames[1:],duration=125 if group=='cheer' else 100,loop=0,disposal=2)
print('Preview ready',root/'team_colour_preview.png')

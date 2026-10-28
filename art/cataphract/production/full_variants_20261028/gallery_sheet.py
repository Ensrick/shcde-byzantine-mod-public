"""Layout actual C# diagnostic pixels; native encoded-RGB team remap only."""
from pathlib import Path
import argparse,json,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=H.parents[3]
p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--out',required=True);a=p.parse_args();D=Path(a.input);O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
palette={v['index']:np.array(v['rgb']) for v in json.loads((R/'art/sentinel/review/team_depth_r65/native_palette.json').read_text(encoding='utf8'))['colours']}
names=['Red','Blue','Orange','Yellow','Purple','Black','Light blue','Green'];font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14)
def picture(key,owner):
    raw=(D/(key+'.cfr')).read_bytes();magic,w,h,x,y=struct.unpack('<4s4i',raw[:20]);assert magic==b'CFR1' and len(raw)==20+w*h*8
    rgba=np.frombuffer(raw[20:20+w*h*4],np.uint8).reshape(h,w,4).copy();mask=np.frombuffer(raw[20+w*h*4:],np.uint8).reshape(h,w,4)
    eligibility=mask[:,:,0]/255.;rgba[:,:,:3]=np.rint(rgba[:,:,:3]*(1-eligibility[:,:,None]+eligibility[:,:,None]*palette[owner])).clip(0,255).astype(np.uint8)
    canvas=Image.new('RGBA',(384,384),(44,46,50,255));canvas.alpha_composite(Image.fromarray(rgba),(x,y))
    return canvas.crop((80,30,310,330)).convert('RGB')
def grid(title,rows,path):
    out=Image.new('RGB',(230*8,330*len(rows)+32),(44,46,50));draw=ImageDraw.Draw(out);draw.text((8,6),title+' | actual C# native-part pixels; one rest phase, shadow omitted',font=font,fill='white')
    for row,(label,keyfn) in enumerate(rows):
        for owner in range(1,9):
            x=(owner-1)*230;y=32+row*330;draw.text((x+5,y+5),label+' / '+names[owner-1],font=font,fill='white');out.paste(picture(keyfn(owner),owner),(x,y+28))
    out.save(O/path,quality=94)
inputs=json.loads((H/'inputs.json').read_text(encoding='utf8'))
for start in range(0,23,6):
    rows=[(v['key'],lambda owner,index=v['index']:f'shield_{index:02d}_owner{owner}') for v in inputs['shields'][start:start+6]]
    grid('Shield/team-color routing',rows,f'shields_{start//6}.jpg')
rows=[(style+' / '+finish,lambda owner,s=style,f=finish:s+'_'+f+'_owner'+str(owner)) for style in ['lamellar','scale'] for finish in ['steel','fire_gilded']]
grid('Matching rider/horse armor',rows,'armor.jpg')
coats=Image.new('RGB',(230*6,330),(44,46,50));draw=ImageDraw.Draw(coats)
for i,v in enumerate(inputs['coats']):draw.text((i*230+5,5),v['key'],font=font,fill='white');coats.paste(picture('coat_'+v['key'],1),(i*230,28))
coats.save(O/'coats.jpg',quality=94)
print('Created four shield/color sheets, armor sheet and six-coat sheet from222 actual C# compositions; native scale/relative sizes preserved.')

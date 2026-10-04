"""Draw side-view engineering proofs from actual compiled fixture results."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
d=json.loads((HERE/'world_checks.json').read_text(encoding='utf-8'))
out=HERE/'review';out.mkdir(exist_ok=True)
cw,ch=590,360;sheet=Image.new('RGB',(cw*3,ch*2+55),(35,39,42));draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)
draw.text((16,10),'Offline geometry fixtures: same clipped world path for presentation and hit requests. Not game footage.',font=font,fill='white')
def xy(x,z,col,row):return (col*cw+44+x*92,55+row*ch+300-z*53)
for i,s in enumerate(d['scenes']):
    col,row=i%3,i//3
    draw.text((col*cw+14,55+row*ch+10),s['name'],font=font,fill='white')
    draw.line((xy(0,0,col,row),xy(5.6,0,col,row)),fill=(110,130,85),width=3)
    for solid in s['solids']:
        p0=xy(solid['min'][0],solid['max'][2],col,row);p1=xy(solid['max'][0],solid['min'][2],col,row)
        draw.rectangle((*p0,*p1),fill=(100,88,70) if solid['CanIgnite'] else (84,94,104),outline=(155,160,165))
    if s['UnknownBlocked']:
        draw.rectangle((*xy(2,5,col,row),*xy(3,0,col,row)),fill=(73,53,85),outline=(130,100,160))
    o=s['origin'];a=s['direction'];clear=s['clear'];radius=s['radiusStart']+(s['radiusEnd']-s['radiusStart'])*clear/s['range']
    ex,ez=o[0]+a[0]*clear,o[2]+a[2]*clear
    draw.polygon([xy(o[0],o[2]-s['radiusStart'],col,row),xy(ex,ez-radius,col,row),xy(ex,ez+radius,col,row),xy(o[0],o[2]+s['radiusStart'],col,row)],fill=(175,90,25))
    draw.line((xy(o[0],o[2],col,row),xy(ex,ez,col,row)),fill=(255,205,62),width=3)
    for b in s['bodies']:
        x=b['bottom'][0];lo=b['bottom'][2];hi=b['top'][2];r=b['radius']
        colour=(95,205,120) if b['hit'] else (75,150,215)
        draw.rounded_rectangle((*xy(x-r,hi+r,col,row),*xy(x+r,lo-r,col,row)),radius=10,outline=colour,width=3)
        draw.text(xy(x-r,hi+r+.30,col,row),str(b['id']),font=font,fill=colour)
    pos=xy(ex,ez,col,row);draw.ellipse((pos[0]-5,pos[1]-5,pos[0]+5,pos[1]+5),fill=(255,222,125))
    contacts=', '.join(c['kind'] for c in s['contacts']) or 'none'
    draw.text((col*cw+16,55+row*ch+328),f"Contact: {contacts} | green = intersected; blue = protected/missed",font=font,fill=(215,220,215))
sheet.save(out/'world_trace_cases.png')
print(out/'world_trace_cases.png')

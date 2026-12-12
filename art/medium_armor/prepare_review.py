"""Prepare pivot-aligned extraction reviews. Never alters extracted PNGs."""
from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;NATIVE=HERE/'_native';REVIEW=HERE/'review'
manifest=json.loads((NATIVE/'manifest.json').read_text())
records={s['name']:s for s in manifest['sprites']}
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',12)
bg=(77,76,70,255)
extents=[]
for r in records.values():
    if r['family']!='body_armourer' or r['slot']>=384 or not r['alpha_bounds']:continue
    px=r['pivot']['x']*r['rect']['width'];py=(1-r['pivot']['y'])*r['rect']['height'];b=r['alpha_bounds']
    extents.append((b[0]-px,b[1]-py,b[2]-px,b[3]-py))
left=math.floor(min(b[0] for b in extents));top=math.floor(min(b[1] for b in extents))
right=math.ceil(max(b[2] for b in extents));bottom=math.ceil(max(b[3] for b in extents))
W,H=right-left+16,bottom-top+16;OX,OY=8-left,8-top;ROW=H+18
def body(slot,alt=False):
    rec=records[f'body_armourer-{slot}'+('x' if alt else '')]
    im=Image.open(HERE/rec['png']).convert('RGBA')
    out=Image.new('RGBA',(W,H),bg)
    px=rec['pivot']['x']*rec['rect']['width'];py=(1-rec['pivot']['y'])*rec['rect']['height']
    pos=(round(OX-px),round(OY-py))
    b=rec['alpha_bounds']
    assert pos[0]+b[0]>=0 and pos[1]+b[1]>=0 and pos[0]+b[2]<=W and pos[1]+b[3]<=H
    out.alpha_composite(im,pos)
    return out
for base,name in [(0,'empty_walk'),(128,'finished_armor_carry'),(256,'iron_carry')]:
    frames=[]
    for p in range(16):
        for alt in (False,True):
            sheet=Image.new('RGBA',(4*W,2*ROW),bg)
            for f in range(8):
                tile=body(base+p*8+f,alt);sheet.alpha_composite(tile,((f%4)*W,(f//4)*ROW+18))
                ImageDraw.Draw(sheet).text(((f%4)*W+3,(f//4)*ROW+2),f'f{f}: {base+p*8+f}'+('x' if alt else ''),font=font,fill='white')
            frames.append(sheet.convert('RGB').resize((8*W,4*ROW),Image.Resampling.NEAREST))
    # Verified Armorer speed=3: 4 updates/phase, no bonus, 40 updates/sec.
    # The managed renderer selects the x pose after half of each movement phase.
    frames[0].save(NATIVE/(name+'.gif'),save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=2)
    frames[0].save(NATIVE/(name+'_facings.png'))
sheet=Image.new('RGB',(8*W,4*ROW),bg[:3])
for p in range(16):
    for k,base in enumerate((0,128)):
        tile=body(base+p*8+3)
        x=(p%4)*2*W+k*W;y=(p//4)*ROW
        sheet.paste(tile.convert('RGB'),(x,y+16))
        ImageDraw.Draw(sheet).text((x+3,y),f'{base+p*8+3}',font=font,fill='white')
sheet.save(NATIVE/'empty_vs_finished_front.png')
# Workshop parts use a building-relative pivot, often outside the sprite rect.
# For viewing ONLY center each alpha bounding box. Keep exported pivots intact.
sheet=Image.new('RGBA',(800,400),bg)
for i in range(16):
    r=records[f'anim_armourer-{i}'];im=Image.open(HERE/r['png']).convert('RGBA')
    box=im.getbbox()
    if box:
        im=im.crop(box);im.thumbnail((90,170));sheet.alpha_composite(im,((i%8)*100+(100-im.width)//2,(i//8)*200+25))
    ImageDraw.Draw(sheet).text(((i%8)*100+2,(i//8)*200+3),f'forge {i}',font=font,fill='white')
sheet.convert('RGB').save(NATIVE/'workshop_survey.png')
# Render-derived icon proofs, no native pixels.
im=Image.open(REVIEW/'chest_three_quarter.png').convert('RGBA')
im.resize((100,100),Image.Resampling.LANCZOS).save(REVIEW/'normal.png')
im.resize((50,50),Image.Resampling.LANCZOS).save(REVIEW/'normal_50.png')
sheet=Image.new('RGB',(1024,520),(41,43,45))
for j,name in enumerate(('front','three_quarter','back')):
    im=Image.open(REVIEW/f'chest_{name}.png').convert('RGBA').resize((320,320),Image.Resampling.LANCZOS)
    sheet.paste(im,(16+j*336,40),im)
    ImageDraw.Draw(sheet).text((16+j*336,16),name.replace('_',' ').title(),font=font,fill='white')
for size,x in [(100,40),(50,200)]:
    im=Image.open(REVIEW/'normal.png').convert('RGBA').resize((size,size),Image.Resampling.LANCZOS)
    sheet.paste(im,(x,395),im);ImageDraw.Draw(sheet).text((x,375),f'{size}px',font=font,fill='white')
ImageDraw.Draw(sheet).text((290,410),'Nordwar / Viking lamellar armor - original steel chest\nChest-only candidate r1; not approved or installed',font=font,fill='white')
sheet.save(REVIEW/'chest_review.png')
required=[f'body_armourer-{128+8*p+f}'+('x' if a else '') for p in range(16) for f in range(8) for a in (False,True)]
assert all(n in records and (HERE/records[n]['png']).is_file() for n in required)
review_receipt={'carry_frames_verified':len(required),'preview_canvas':[W,H],'preview_origin':[OX,OY],
 'preview_frames_bounds_checked':768,'gif_cycle_ms':1600,'mask_frames':256,
 'status':'Extraction and offline previews only; carry composites not made'}
(HERE/'review_receipt.json').write_text(json.dumps(review_receipt,indent=2))
print(json.dumps(review_receipt))

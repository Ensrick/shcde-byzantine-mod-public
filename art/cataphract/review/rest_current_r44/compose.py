import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;FRAMES=HERE/'frames'
manifest=json.loads((HERE/'manifest.json').read_text());labels=manifest['labels']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',21)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
BG=(28,30,34)
def tile(path,size):
    p=Image.open(path).convert('RGBA');p.thumbnail(size,Image.Resampling.LANCZOS)
    result=Image.new('RGB',size,BG);result.paste(p,((size[0]-p.width)//2,(size[1]-p.height)//2),p)
    return result
def sheet(facings,phase,size=360):
    out=Image.new('RGB',(size*2,(size+30)*2),BG);d=ImageDraw.Draw(out)
    for i,f in enumerate(facings):
        x=i%2*size;y=i//2*(size+30)
        out.paste(tile(FRAMES/f'close_f{f}_p{phase:02d}.png',(size,size)),(x,y))
        d.text((x+9,y+size+2),labels[f],fill='white',font=font)
    return out
def gif(pictures,path,duration):
    # One palette for the whole loop avoids per-frame color flicker.
    palette=Image.new('RGB',(pictures[0].width,pictures[0].height*len(pictures)))
    for i,p in enumerate(pictures):palette.paste(p,(0,i*p.height))
    palette=palette.quantize(colors=256)
    frames=[p.quantize(palette=palette,dither=Image.Dither.NONE) for p in pictures]
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=duration,loop=0,disposal=2,optimize=True)
for name,facings in [('front',[0,1,2,7]),('rear',[4,5,6,3])]:
    pics=[sheet(facings,p) for p in range(12)]
    gif(pics,HERE/f'close_{name}.gif',150)
    pics[0].save(HERE/f'close_{name}.jpg',quality=95,subsampling=0)
    # Contact-sheet timeline makes motion inspectable without GIF playback.
    timeline=Image.new('RGB',(4*240,len(facings)*270),BG);d=ImageDraw.Draw(timeline)
    for row,f in enumerate(facings):
        for col,p in enumerate([0,3,6,9]):
            x=col*240;y=row*270
            timeline.paste(tile(FRAMES/f'close_f{f}_p{p:02d}.png',(240,240)),(x,y))
            d.text((x+5,y+244),f'{labels[f]} | phase {p+1}',font=small,fill='white')
    timeline.save(HERE/f'timeline_{name}.jpg',quality=94,subsampling=0)
for f in range(8):
    gif([tile(FRAMES/f'close_f{f}_p{p:02d}.png',(600,600)) for p in range(12)],HERE/f'close_f{f}.gif',150)
gif([tile(FRAMES/f'full_motion_p{p:02d}.png',(512,512)) for p in range(12)],HERE/'full_horse_idle.gif',150)
full=Image.new('RGB',(4*300,2*330),BG);d=ImageDraw.Draw(full)
for f in range(8):
    x=f%4*300;y=f//4*330
    full.paste(tile(FRAMES/f'full_f{f}.png',(300,300)),(x,y));d.text((x+8,y+301),labels[f],font=font,fill='white')
full.save(HERE/'full_horse_all_angles.jpg',quality=95,subsampling=0)
receipt={}
for p in list(FRAMES.glob('*.png'))+list(HERE.glob('*.gif'))+list(HERE.glob('*.jpg')):
    receipt[str(p.relative_to(HERE))]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
    if p.suffix=='.gif':
        with Image.open(p) as im:
            assert im.n_frames==12
            duration=0
            for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
            assert duration==1800
            receipt[str(p.relative_to(HERE))].update(frames=12,duration_ms=duration)
(HERE/'media_receipt.json').write_text(json.dumps(receipt,indent=2))
print('Current resting idle: eight close-angle loops, timelines and full-horse context')

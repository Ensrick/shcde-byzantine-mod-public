"""Before/after delivered climb pixels, with identical approved pivots and timing."""
from pathlib import Path
import csv,json,sys
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];HOP=HERE.parent
sys.path.insert(0,str(HOP/'review/tools'))
from atlas_gif import tinted,TEAMS,font,save_gif
out=HOP/'review/ladder_no_shadow_r5_2026-10-02';out.mkdir(exist_ok=True)
baseline=ROOT/'runtime/preview/out/units/Hoplite';candidate=HERE/'out/staged/units/Hoplite'
def frame(unit,facing,phase,title):
    track=unit/'body_pikeman_ladder';manifest=json.loads((track/'manifest.json').read_text())
    rows={int(r['slot']):r for r in csv.DictReader((track/'frames.tsv').open(),delimiter='\t')};r=rows[(phase-1)*8+facing]
    page=manifest['pages'][int(r['page'])];x,y,w,h=(int(r[k]) for k in ('x','y','w','h'))
    with Image.open(track/page['name']) as im,Image.open(track/page['mask']) as mask:
        box=(x,im.height-y-h,x+w,im.height-y);tile=tinted(im.crop(box),mask.crop(box),TEAMS['red']);tile.putalpha(im.crop(box).getchannel('A'))
    scale=64/float(r['ppu']);tile=tile.resize((round(w*scale),round(h*scale)),Image.Resampling.NEAREST)
    canvas=Image.new('RGBA',(190,215),(102,95,84,255));pivot=(95,190)
    canvas.alpha_composite(tile,(round(pivot[0]-float(r['pivot_x'])*tile.width),round(pivot[1]-(1-float(r['pivot_y']))*tile.height)))
    d=ImageDraw.Draw(canvas);d.text((4,3),f'{title} | facing {facing}',font=font(12),fill='white')
    return canvas.convert('RGB').resize((380,430),Image.Resampling.NEAREST)
sheet=Image.new('RGB',(380*4,430*2))
for i,facing in enumerate((1,2,5,6)):
    sheet.paste(frame(baseline,facing,1,'With ground shadow'),(i*380,0))
    sheet.paste(frame(candidate,facing,1,'Climb without shadow'),(i*380,430))
sheet.save(out/'hoplite_climb_no_shadow_before_after.png')
for facing in (1,5):
    pairs=[]
    for phase in range(1,13):
        pair=Image.new('RGB',(760,430));pair.paste(frame(baseline,facing,phase,'With ground shadow'),(0,0));pair.paste(frame(candidate,facing,phase,'Climb without shadow'),(380,0));pairs.append(pair)
    save_gif(out/f'hoplite_climb_no_shadow_f{facing}.gif',pairs,[200]*12)
(out/'README.md').write_text('Actual delivered red-team climbing sprites before/after omitting the separate ground-shadow layer.\nIdentical approved body render, outfit, alignment, frame rectangles, pivots, scale and timing.\nOffline composition; no game launch or live screenshot.\n')
print(out)

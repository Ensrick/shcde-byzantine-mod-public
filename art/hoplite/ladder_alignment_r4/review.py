"""Compare actual delivered pixels before/after the static horizontal pivot correction."""
from pathlib import Path
import csv,json,sys,math
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];HOP=HERE.parent
sys.path.insert(0,str(HOP/'review/tools'))
from atlas_gif import tinted,TEAMS,font,save_gif
out=HOP/'review/ladder_alignment_r4_2026-10-02';out.mkdir(exist_ok=True)
baseline=ROOT/'runtime/preview/out/units/Hoplite';candidate=HERE/'out/staged/units/Hoplite'
measurement=json.loads((HERE/'out/anchor_measurements.json').read_text())
def frame(unit,facing,phase,title):
    track=unit/'body_pikeman_ladder';manifest=json.loads((track/'manifest.json').read_text())
    rows={int(r['slot']):r for r in csv.DictReader((track/'frames.tsv').open(),delimiter='\t')};r=rows[(phase-1)*8+facing]
    page=manifest['pages'][int(r['page'])];x,y,w,h=(int(r[k]) for k in ('x','y','w','h'))
    with Image.open(track/page['name']) as im,Image.open(track/page['mask']) as mask:
        box=(x,im.height-y-h,x+w,im.height-y);tile=tinted(im.crop(box),mask.crop(box),TEAMS['red']);tile.putalpha(im.crop(box).getchannel('A'))
    scale=64/float(r['ppu']);tile=tile.resize((round(w*scale),round(h*scale)),Image.Resampling.NEAREST)
    canvas=Image.new('RGBA',(190,215),(102,95,84,255));pivot=(95,190)
    angle=math.radians(measurement['facings'][facing]['angle_deg']);pelvis=measurement['pelvis_before_m']
    anchor_x=pivot[0]+(pelvis[0]*math.cos(angle)-pelvis[1]*math.sin(angle))*57.37*.9
    d=ImageDraw.Draw(canvas);d.line((round(anchor_x),28,round(anchor_x),210),fill=(110,170,110,255))
    canvas.alpha_composite(tile,(round(pivot[0]-float(r['pivot_x'])*tile.width),round(pivot[1]-(1-float(r['pivot_y']))*tile.height)))
    d=ImageDraw.Draw(canvas);d.text((4,3),f'{title} | facing {facing}',font=font(12),fill='white')
    return canvas.convert('RGB').resize((380,430),Image.Resampling.NEAREST)
sheet=Image.new('RGB',(380*4,430*4))
for facing in range(8):
    for version,unit in enumerate((baseline,candidate)):
        row=(facing//4)*2+version;sheet.paste(frame(unit,facing,1,('Installed R3','Centered R4')[version]),((facing%4)*380,row*430))
sheet.save(out/'hoplite_ladder_centering_eight_facings.png')
for facing in (1,5):
    pairs=[]
    for phase in range(1,13):
        pair=Image.new('RGB',(760,430));pair.paste(frame(baseline,facing,phase,'Installed R3'),(0,0));pair.paste(frame(candidate,facing,phase,'Centered R4'),(380,0));pairs.append(pair)
    save_gif(out/f'hoplite_ladder_centering_f{facing}.gif',pairs,[200]*12)
(out/'README.md').write_text('Actual atlas pixels before/after the static horizontal pivot correction. Green line marks the original phase-1 pelvis horizontal anchor, not a ladder rail.\nScale 0.9, red team. Images, vertical pivots and per-cycle native movement are unchanged.\nOffline composition only; exact centering on a live game ladder still needs the author\'s test.\n')
print(out)

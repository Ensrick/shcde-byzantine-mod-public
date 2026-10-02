"""Inspect delivered pixels/pivots with the game's native displacement over two rungs."""
from pathlib import Path
import csv,json,sys
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOP=HERE.parent
sys.path.insert(0,str(HOP/'review/tools'))
from atlas_gif import tinted,TEAMS,save_gif,font
out=HOP/'review/ladder_installed_r3_2026-10-02';out.mkdir(exist_ok=True)
track=HERE/'out/package/units/Hoplite/body_pikeman_ladder'
rows={int(r['slot']):r for r in csv.DictReader((track/'frames.tsv').open(),delimiter='\t')}
manifest=json.loads((track/'manifest.json').read_text())
def frame(phase,facing,rung):
    r=rows[(phase-1)*8+facing];p=manifest['pages'][int(r['page'])]
    with Image.open(track/p['name']) as im,Image.open(track/p['mask']) as mask:
        x,y,w,h=(int(r[k]) for k in ('x','y','w','h'));box=(x,im.height-y-h,x+w,im.height-y)
        tile=tinted(im.crop(box),mask.crop(box),TEAMS['red'])
        # tinted fills background; preserve alpha for positioning only.
        tile.putalpha(im.crop(box).getchannel('A'))
    scale=64/float(r['ppu']);tile=tile.resize((round(w*scale),round(h*scale)),Image.Resampling.NEAREST)
    dx,dy=manifest['ladderR3']['native_rung_delta_pixels'][facing]
    canvas=Image.new('RGBA',(190,230),(102,95,84,255))
    px=95+rung*dx-float(r['pivot_x'])*tile.width
    py=205-rung*dy-(1-float(r['pivot_y']))*tile.height
    canvas.alpha_composite(tile,(round(px),round(py)))
    im=canvas.convert('RGB').resize((380,460),Image.Resampling.NEAREST)
    draw=ImageDraw.Draw(im);draw.text((8,5),f'Packed art: facing {facing}, rung {rung+1}, pose {phase}',font=font(14),fill='white')
    return im
for facing in (2,5):
    frames=[frame(p,facing,r) for r in range(2) for p in range(1,13)]
    save_gif(out/f'hoplite_ladder_native_r3_f{facing}.gif',frames,[200]*24)
    sheet=Image.new('RGB',(380*4,460*2))
    for i,n in enumerate((0,5,10,11,12,13,17,23)):sheet.paste(frames[n],((i%4)*380,(i//4)*460))
    sheet.save(out/f'hoplite_ladder_native_r3_f{facing}_seam.png')
angles=Image.new('RGB',(380*4,460*2))
for facing in range(8):angles.paste(frame(12,facing,0),((facing%4)*380,(facing//4)*460))
angles.save(out/'hoplite_ladder_native_r3_eight_facings.png')
(out/'README.md').write_text('Packed sprite pixels and serialized pivots, red team, 0.9 installed scale.\nNative 30-pixel height step and measured per-facing horizontal step applied after each 12-pose cycle.\nTwo-rung loops restart intentionally after 24 frames. This is offline sprite composition, not game footage.\n')
print('Packed-pixel seam and eight-direction proofs:',out)

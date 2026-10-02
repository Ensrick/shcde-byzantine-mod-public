"""R38: align actual waist anchors, preserving independent shooting/gait clocks."""
import sys, json, math
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parents[2]/'review/shoot_anchor_r38'
BG=(45,48,52,255)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)
REPORT=None


def alignment(family,horse,aim,upper,lower,size):
    low=REPORT['anchors'][f'{family}/{horse}/{lower}']['waist_pixel']
    up=REPORT['anchors'][f'upper/{aim}/{upper}']['waist_pixel']
    scale=size/432.
    delta=[(low[k]-up[k])*scale for k in (0,1)]
    offset=tuple(round(d) for d in delta)
    residual=math.hypot(*(delta[k]-offset[k] for k in (0,1)))
    assert residual<=math.sqrt(.5)+1e-6
    return offset,residual


@lru_cache(maxsize=800)
def layer(family,heading,index,size):
    p=OUT/'layers'/family/f'f{heading}'/f'{index:02d}.png'
    with Image.open(p) as im:
        assert im.size==(432,432),p
        return im.convert('RGBA').resize((size,size),Image.Resampling.LANCZOS)


def cell(family,horse,aim,upper,lower,size=216):
    im=Image.new('RGBA',(size,size+26),BG)
    im.alpha_composite(layer(family,horse,lower,size))
    offset,residual=alignment(family,horse,aim,upper,lower,size)
    im.alpha_composite(layer('upper',aim,upper,size),dest=offset)
    ImageDraw.Draw(im).text((5,size+3),f'H{horse+1} / aim {aim+1}',font=FONT,fill='white')
    return im.convert('RGB')


def sheet(family,upper=20,lower=0):
    size=256
    im=Image.new('RGB',(size*8,(size+26)*8),BG[:3])
    for horse in range(8):
        for aim in range(8):
            im.paste(cell(family,horse,aim,upper,lower,size),(aim*size,horse*(size+26)))
    im.save(OUT/f'{family}_full_draw_gait{lower}_64_r38.jpg',quality=96)


def row(family,horse,t,table,size=216):
    upper=table[(t//50)%len(table)]-1
    lower=(t//(100 if family=='standing' else 25))%32
    im=Image.new('RGB',(size*4,(size+26)*2),BG[:3])
    for aim in range(8):
        im.paste(cell(family,horse,aim,upper,lower,size),((aim%4)*size,(aim//4)*(size+26)))
    return im


def gif(frames,dest,durations):
    # One stable palette avoids per-frame color flicker. Keep truthful timing:
    # GIF is in 10 ms units, so 20/30 ms alternation represents the 25 ms game
    # samples with the exact total duration rather than slowing every sample.
    palette=frames[0].quantize(colors=192,method=Image.Quantize.MEDIANCUT)
    frames=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
    frames[0].save(dest,save_all=True,append_images=frames[1:],duration=durations,
                   loop=0,optimize=True,disposal=2)
    with Image.open(dest) as im:
        duration=sum((im.seek(i) or im.info['duration']) for i in range(im.n_frames))
    assert duration==sum(durations),(dest,duration,sum(durations))
    print(dest.name,dest.stat().st_size,'bytes',duration,'ms',flush=True)


def main():
    global REPORT
    probe='--probe' in sys.argv
    report=json.loads((OUT/('probe.json' if probe else 'manifest.json')).read_text())
    REPORT=report
    assert report['probe']==probe
    for family in ('standing','moving'):
        sheet(family)
    if probe:
        for gait in (8,16,24):sheet('moving',lower=gait)
        old=OUT.parent/'shoot_split_r37/layers'
        compare=Image.new('RGB',(432*4,462*2),BG[:3])
        for k,aim in enumerate((1,4,5,7)):
            before=Image.new('RGBA',(432,432),BG)
            with Image.open(old/'moving'/'f1'/'08.png') as lo:before.alpha_composite(lo.convert('RGBA'))
            with Image.open(old/'upper'/f'f{aim}'/'20.png') as up:before.alpha_composite(up.convert('RGBA'))
            compare.paste(before.convert('RGB'),(k*432,0))
            after=cell('moving',1,aim,20,8,432)
            compare.paste(after,(k*432,462))
            ImageDraw.Draw(compare).text((k*432+8,436),'R37 rejected / aim '+str(aim+1),font=FONT,fill='white')
        compare.save(OUT/'anchor_before_after_r38.jpg',quality=95)
        return
    expected={'upper':32,'standing':32,'moving':32}
    for family,n in expected.items():
        for heading in range(8):
            assert len(list((OUT/'layers'/family/f'f{heading}').glob('*.png')))==n
    table=report['shot_table']
    assert len(table)==39
    # Complaint-focused attachment proof: one complete gait with bow held at
    # full draw. This closes the horse loop exactly; short full-shot previews
    # otherwise reset their independent clocks at the GIF boundary.
    held=[]
    for lower in range(32):
        im=Image.new('RGB',(216*4,242*2),BG[:3])
        for aim in range(8):
            im.paste(cell('moving',1,aim,20,lower),((aim%4)*216,(aim//4)*242))
        held.append(im)
    gif(held,OUT/'moving_held_draw_attachment_r38.gif',[20,30]*16)
    # Two complete shot cycles, preserving independent horse clock. This is
    # sampled preview coverage, not proof of all possible initial clock offsets.
    times=list(range(0,3900,25))
    durations=[20 if i%2==0 else 30 for i in range(len(times))]
    for family in ('standing','moving'):
        for horse in range(8):
            frames=[row(family,horse,t,table) for t in times]
            gif(frames,OUT/f'{family}_horse{horse+1}_eight_aims_r38.gif',durations)
        grid=[]
        for t in times:
            upper=table[(t//50)%len(table)]-1
            lower=(t//(100 if family=='standing' else 25))%32
            im=Image.new('RGB',(8*128,8*154),BG[:3])
            for horse in range(8):
                for aim in range(8):
                    im.paste(cell(family,horse,aim,upper,lower,128),(aim*128,horse*154))
            grid.append(im)
        gif(grid,OUT/f'{family}_all64_r38.gif',durations)
    (OUT/'changes.md').write_text(
        'R38: fix rotation order and attach upper body to actual lower waist seam for all independent heading/aim pairs.\n'
        '32 upper phases, 32 standing lower samples, 32 gait samples including alternates, all eight facings.\n'
        'Each loop shows two 1.95-second shots with independent 3.2-second standing / 0.8-second gait clocks.\n'
        '71 actual seam vertices define the anchor; hands/meshes/materials preserved; earlier arrow/string failures remain.\n'
        'Preview only: in-game attachment requires matching per-frame upper offset routing; not yet implemented or installed.\n',encoding='utf-8')
    lines=['# Border Rider R38 anchored shooting review','',
        'Each clip fixes one horse heading and shows all eight independent aim directions.',
        'Two complete shots; horse and rider clocks run independently. Labels are 1-based native facings.',
        '','| Horse heading | Standing | Riding |','|---|---|---|']
    for horse in range(8):
        lines.append(f'| {horse+1} | [Eight aims](standing_horse{horse+1}_eight_aims_r38.gif) | [Eight aims](moving_horse{horse+1}_eight_aims_r38.gif) |')
    lines += ['', '[All 64 standing combinations](standing_all64_r38.gif)',
        '[All 64 riding combinations](moving_all64_r38.gif)', '',
        '[Standing full draw](standing_full_draw_gait0_64_r38.jpg)',
        '[Riding full draw](moving_full_draw_gait0_64_r38.jpg)', '',
        '[Seamless one-gait held-draw attachment proof](moving_held_draw_attachment_r38.gif)', '',
        'The full-shot GIFs show two shots, then reset their independent clocks; 3.9 seconds is not a common horse/shot period.', '',
        'Review pending. R36 arrow/string contacts remain unresolved; inspect severe rear turns, waist seam and equipment occlusion.',
        'Shield fit and bow deformation remain pending. Runtime needs measured upper offset routing to reproduce this attachment. No production atlas or game installation.',
        'See manifest.json for actual source hashes, layer membership, fist preservation and sampled contact diagnostics.']
    (OUT/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__':main()

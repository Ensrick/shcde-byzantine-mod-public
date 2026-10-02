"""Compose actual current-kit layer renders with independent native clocks."""
import sys, json, math
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parents[2]/'review/shoot_split_r37'
BG=(45,48,52,255)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)


@lru_cache(maxsize=800)
def layer(family,heading,index,size):
    p=OUT/'layers'/family/f'f{heading}'/f'{index:02d}.png'
    with Image.open(p) as im:
        assert im.size==(432,432),p
        return im.convert('RGBA').resize((size,size),Image.Resampling.LANCZOS)


def cell(family,horse,aim,upper,lower,size=216):
    im=Image.new('RGBA',(size,size+26),BG)
    im.alpha_composite(layer(family,horse,lower,size))
    im.alpha_composite(layer('upper',aim,upper,size))
    ImageDraw.Draw(im).text((5,size+3),f'H{horse+1} / aim {aim+1}',font=FONT,fill='white')
    return im.convert('RGB')


def sheet(family,upper=20,lower=0):
    size=256
    im=Image.new('RGB',(size*8,(size+26)*8),BG[:3])
    for horse in range(8):
        for aim in range(8):
            im.paste(cell(family,horse,aim,upper,lower,size),(aim*size,horse*(size+26)))
    im.save(OUT/f'{family}_full_draw_64_r37.jpg',quality=96)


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
    probe='--probe' in sys.argv
    report=json.loads((OUT/('probe.json' if probe else 'manifest.json')).read_text())
    assert report['probe']==probe
    for family in ('standing','moving'):
        sheet(family)
    if probe:
        return
    expected={'upper':32,'standing':32,'moving':32}
    for family,n in expected.items():
        for heading in range(8):
            assert len(list((OUT/'layers'/family/f'f{heading}').glob('*.png')))==n
    table=report['shot_table']
    assert len(table)==39
    # Two complete shot cycles, preserving independent horse clock. This is
    # sampled preview coverage, not proof of all possible initial clock offsets.
    times=list(range(0,3900,25))
    durations=[20 if i%2==0 else 30 for i in range(len(times))]
    for family in ('standing','moving'):
        for horse in range(8):
            frames=[row(family,horse,t,table) for t in times]
            gif(frames,OUT/f'{family}_horse{horse+1}_eight_aims_r37.gif',durations)
        grid=[]
        for t in times:
            upper=table[(t//50)%len(table)]-1
            lower=(t//(100 if family=='standing' else 25))%32
            im=Image.new('RGB',(8*128,8*154),BG[:3])
            for horse in range(8):
                for aim in range(8):
                    im.paste(cell(family,horse,aim,upper,lower,128),(aim*128,horse*154))
            grid.append(im)
        gif(grid,OUT/f'{family}_all64_r37.gif',durations)
    (OUT/'changes.md').write_text(
        'R37: current horse/rider layers composed independently for all 64 heading/aim pairs, standing and moving.\n'
        '32 upper phases, 32 standing lower samples, 32 gait samples including alternates, all eight facings.\n'
        'Each loop shows two 1.95-second shots with independent 3.2-second standing / 0.8-second gait clocks.\n'
        'Original hand/mesh/material preservation checked; R36 arrow/string contacts remain recorded failures.\n'
        'Review only: severe relative turns, seam/occlusion and shield fit require QA; no export or install.\n',encoding='utf-8')
    lines=['# Border Rider R37 shooting review','',
        'Each clip fixes one horse heading and shows all eight independent aim directions.',
        'Two complete shots; horse and rider clocks run independently. Labels are 1-based native facings.',
        '','| Horse heading | Standing | Riding |','|---|---|---|']
    for horse in range(8):
        lines.append(f'| {horse+1} | [Eight aims](standing_horse{horse+1}_eight_aims_r37.gif) | [Eight aims](moving_horse{horse+1}_eight_aims_r37.gif) |')
    lines += ['', '[All 64 standing combinations](standing_all64_r37.gif)',
        '[All 64 riding combinations](moving_all64_r37.gif)', '',
        '[Standing full draw](standing_full_draw_64_r37.jpg)',
        '[Riding full draw](moving_full_draw_64_r37.jpg)', '',
        'Review pending. R36 arrow/string contacts remain unresolved; inspect severe rear turns, waist seam and equipment occlusion.',
        'Shield fit and bow deformation remain pending. No production atlas or game installation.',
        'See manifest.json for actual source hashes, layer membership, fist preservation and sampled contact diagnostics.']
    (OUT/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__':main()

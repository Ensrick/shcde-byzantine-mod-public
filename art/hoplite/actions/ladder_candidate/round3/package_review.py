"""Package fixed-camera Cycles reviews; no game sprites are exported."""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'art/hoplite/review/tools'))
from atlas_gif import tinted, TEAMS, save_gif, font

RAW = ROOT / 'art/hoplite/actions/_work/ladder_r3'
OUT = ROOT / 'art/hoplite/review/ladder_lean_r3_2026-10-02'
OUT.mkdir(parents=True, exist_ok=True)


def tile(kind, phase, facing, side=False):
    key = f'p{phase:02d}_f{facing}'
    img = tinted(Image.open(RAW/kind/(key+'.png')),
                 Image.open(RAW/kind/(key+'_raw_m.png')), TEAMS['red'])
    # A single fixed crop for the full two-rung sequence; no following camera.
    box = (0, 125, 390, 745) if side else ((100, 145, 500, 615) if facing == 5 else (240, 145, 610, 615))
    return img.crop(box)


def label(im, title, phase):
    out = Image.new('RGB', (im.width, im.height+64), (58,60,63))
    out.paste(im, (0,34))
    d=ImageDraw.Draw(out)
    d.text((8,6), title, font=font(16), fill='white')
    d.text((8,im.height+39), f'Rung {(phase-1)//12+1}, pose {(phase-1)%12+1}/12 | fixed camera',
           font=font(14), fill='white')
    return out


clips = {}
for kind, facing, side, name, title in [
    ('after',2,False,'hoplite_ladder_30deg_game.gif','30 degrees from vertical | game view'),
    ('after',5,False,'hoplite_ladder_30deg_quarter.gif','30 degrees | opposite game view'),
    ('true_side',5,True,'hoplite_ladder_30deg_side.gif','30 degrees from vertical | true side')]:
    frames=[label(tile(kind,p,facing,side),title,p) for p in range(1,25)]
    assert save_gif(OUT/name,frames,[200]*24) < 5_000_000
    clips[name]=frames

comparison=[]
for p in range(1,25):
    a=label(tile('before',p,2),'Installed: rise removed',p)
    b=label(tile('after',p,2),'Candidate: 30 degrees, rise retained',p)
    pair=Image.new('RGB',(a.width+b.width,a.height))
    pair.paste(a,(0,0)); pair.paste(b,(a.width,0))
    comparison.append(pair)
save_gif(OUT/'hoplite_ladder_before_after.gif', comparison, [200]*24)
clips['hoplite_ladder_before_after.gif']=comparison

# Decode the delivered GIFs for seam/phase inspection, rather than trusting raw frames.
for name in clips:
    with Image.open(OUT/name) as gif:
        assert gif.n_frames==24
        sheet=Image.new('RGB',(gif.width*4,gif.height*2))
        for i,p in enumerate((1,6,11,12,13,14,18,24)):
            gif.seek(p-1)
            assert gif.info['duration']==200
            sheet.paste(gif.convert('RGB'),((i%4)*gif.width,(i//4)*gif.height))
        sheet.save(OUT/(Path(name).stem+'_proof.png'))
        thumb=(gif.width//2,gif.height//2)
        all_phases=Image.new('RGB',(thumb[0]*6,thumb[1]*4))
        for i in range(24):
            gif.seek(i)
            all_phases.paste(gif.convert('RGB').resize(thumb),((i%6)*thumb[0],(i//6)*thumb[1]))
        all_phases.save(OUT/(Path(name).stem+'_all_phases.png'))

records=json.loads((RAW/'after/clip.json').read_text())
checks=records['ladder_fit']['records']
assert len(checks)==48
assert max(abs(r['rail_from_vertical_deg']-30) for r in checks)<0.0001
assert all(r['saved_fingers_exact'] for r in checks)
error=max(r['deform_length_error_m'] for r in checks)
assert error<1e-6
receipt={'status':'Pending author review; revised art not exported or installed',
    'source_model_sha256':records['base_sha256'],
    'source_action_sha256':records['ladder_fit']['source_action_sha256'],
    'renderer':'Cycles OptiX GPU, 16 samples, atlas lighting, red team tint',
    'rungs':2,'pose_duration_ms':200,'total_duration_ms':4800,
    'static_lean_from_vertical_deg':30,'source_rise_per_rung_m':0.3,
    'deform_length_max_error_m':error,'original_fingers_preserved':True,
    'checks':'48 game-angle poses and 24 true-side poses; local joint transforms preserved by whole-rig rigid tilt',
    'limitations':'Native ladder projection/height scale, descent and destruction require separate game alignment verification. Preview loops restart after two rungs.',
    'outputs':{p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
               for p in OUT.iterdir() if p.suffix in ('.gif','.png')}}
(OUT/'review.json').write_text(json.dumps(receipt,indent=2)+'\n')
(OUT/'changes.md').write_text(
    'Whole equipped figure and preview ladder lean 30 degrees from vertical.\n'
    'Original 0.30 m rise retained within each 12-pose rung; camera stays fixed.\n'
    'Joint/finger poses preserved; deform length error below 0.000001 m.\n'
    'Two rungs at 200 ms per pose; loop restart after rung two is intentional.\n'
    'Review only: native ladder alignment and revised sprite deployment remain pending.\n')
print(json.dumps(receipt,indent=2))

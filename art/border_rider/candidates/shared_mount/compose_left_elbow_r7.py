"""Arrange actual R7 Cycles renders for review; no painted model pixels."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]/'review'/'left_elbow_r7'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
BG=(54,57,62,255)
views=[('front','Front'),('left','Left side'),('front_left','Front-left'),('back_left','Back-left')]
sheet=Image.new('RGBA',(2560,1368),BG)
for row,prefix in enumerate(('before','after')):
    for col,(view,label) in enumerate(views):
        tile=Image.new('RGBA',(640,684),BG)
        tile.alpha_composite(Image.open(ROOT/f'{prefix}_{view}.png').convert('RGBA'))
        ImageDraw.Draw(tile).text((12,648),f'{prefix.capitalize()} — {label}',fill='white',font=FONT)
        sheet.alpha_composite(tile,(col*640,row*684))
sheet.convert('RGB').save(ROOT/'before_after.jpg',quality=95)
sheet.crop((0,684,2560,1368)).convert('RGB').save(ROOT/'four_angles.jpg',quality=95)
if (ROOT/'loop/front_left/32.png').is_file() and (ROOT/'loop/left/32.png').is_file():
    report=json.loads((ROOT/'loop_manifest.json').read_text())
    repo=ROOT.parents[3]
    for rel,expected in report['source_sha256'].items():
        assert hashlib.sha256((repo/rel).read_bytes()).hexdigest()==expected, f'Stale loop: {rel}'
    images={}
    for phase in range(1,33):
        frame=Image.new('RGBA',(768,420),BG)
        for col,view in enumerate(('front_left','left')):
            frame.alpha_composite(Image.open(ROOT/'loop'/view/f'{phase:02d}.png').convert('RGBA'),(col*384,0))
        ImageDraw.Draw(frame).text((12,389),f'Phase {phase:02d} — front-left / left side',fill='white',font=FONT)
        images[phase]=frame.convert('RGB').quantize(colors=256)
    timing=[images[p] for p in report['idle_table']]
    timing[0].save(ROOT/'idle.gif',save_all=True,append_images=timing[1:],
                   duration=report['entry_duration_ms'],loop=0,disposal=2,optimize=False)
    contact=Image.new('RGB',(1536,832),BG[:3])
    for i,p in enumerate((1,6,12,16,20,24,28,32)):
        tile=images[p].convert('RGB').crop((0,0,384,384))
        contact.paste(tile,((i%4)*384,(i//4)*416))
        ImageDraw.Draw(contact).text(((i%4)*384+12,(i//4)*416+387),f'Phase {p:02d}',fill='white',font=FONT)
    contact.save(ROOT/'idle_keyframes.jpg',quality=95)
    with Image.open(ROOT/'idle.gif') as gif:
        duration=0
        for i in range(gif.n_frames):
            gif.seek(i);duration+=gif.info.get('duration',0)
        assert duration==len(report['idle_table'])*report['entry_duration_ms']
    original=json.loads((ROOT.parent/'idle_padded_r6'/'manifest.json').read_text())['maps']['maps']
    checked={}
    for key,entry in original.items():
        actual=hashlib.sha256(Path(entry['file']).read_bytes()).hexdigest()
        assert actual==entry['sha256'],f'Original texture changed: {key}'
        checked[key]=actual
    (ROOT/'package_check.json').write_text(json.dumps({'gif_duration_ms':duration,
        'original_texture_hashes_match_r6':checked,
        'rendered_file_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
             for p in ROOT.glob('loop/*/*.png')}},indent=2))
    (ROOT/'changes.md').write_text(
        'Left elbow outside torso; bow grip moved 100mm outward with natural wrist alignment.\n'
        'Original finger poses, R6 right arm and all materials preserved.\n'
        '32 sampled poses: selected forearm/body and tested bow/string/equipment pairs zero.\n'
        'Shoulder garment contacts remain; shield fitting and other actions are separate.\n'
        'Author review pending; no sprites exported or installed.\n')

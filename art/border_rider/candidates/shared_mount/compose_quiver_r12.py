"""Arrange unchanged Cycles renders; never paint or synthesize the review."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]/'review'/'quiver_r12'
repo=ROOT.parents[3]
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
BG=(54,57,62,255)
views=[('right','Right side'),('front_right','Front-right'),('back_right','Back-right'),('mouth','Oval mouth / arrow tails')]
report=json.loads((ROOT/'proof_manifest.json').read_text())
for rel,expected in report['source_sha256'].items():
    assert hashlib.sha256((repo/rel).read_bytes()).hexdigest()==expected,f'Stale review: {rel}'
sheet=Image.new('RGBA',(2560,1368),BG)
for row,prefix in enumerate(('before','after')):
    for col,(view,label) in enumerate(views):
        tile=Image.new('RGBA',(640,684),BG)
        tile.alpha_composite(Image.open(ROOT/f'{prefix}_{view}.png').convert('RGBA'))
        ImageDraw.Draw(tile).text((12,648),f'{prefix.capitalize()} — {label}',fill='white',font=FONT)
        sheet.alpha_composite(tile,(col*640,row*684))
sheet.convert('RGB').save(ROOT/'before_after.jpg',quality=95)
sheet.crop((0,684,2560,1368)).convert('RGB').save(ROOT/'four_angles.jpg',quality=95)
duration=None
if (ROOT/'loop_manifest.json').is_file():
    loop=json.loads((ROOT/'loop_manifest.json').read_text())
    assert loop['source_sha256']==report['source_sha256']
    images={}
    for p in range(1,33):
        frame=Image.new('RGBA',(768,420),BG)
        for col,view in enumerate(('right','back_right')):
            frame.alpha_composite(Image.open(ROOT/'loop'/view/f'{p:02d}.png').convert('RGBA'),(col*384,0))
        ImageDraw.Draw(frame).text((12,389),f'Phase {p:02d} — right / back-right',fill='white',font=FONT)
        images[p]=frame.convert('RGB')
    timing=[images[p].resize((640,350),Image.Resampling.LANCZOS).quantize(colors=128) for p in loop['idle_table']]
    timing[0].save(ROOT/'idle.gif',save_all=True,append_images=timing[1:],duration=loop['entry_duration_ms'],loop=0,disposal=2,optimize=False)
    contact=Image.new('RGB',(1536,832),BG[:3])
    for i,p in enumerate((1,6,12,16,20,24,28,32)):
        contact.paste(images[p].crop((0,0,384,384)),((i%4)*384,(i//4)*416))
        ImageDraw.Draw(contact).text(((i%4)*384+12,(i//4)*416+387),f'Phase {p:02d}',fill='white',font=FONT)
    contact.save(ROOT/'idle_keyframes.jpg',quality=95)
    with Image.open(ROOT/'idle.gif') as gif:
        duration=0
        for i in range(gif.n_frames):gif.seek(i);duration+=gif.info.get('duration',0)
    assert duration==len(loop['idle_table'])*loop['entry_duration_ms']
original=json.loads((ROOT.parent/'idle_padded_r6'/'manifest.json').read_text())['maps']['maps']
hashes={}
for key,entry in original.items():
    actual=hashlib.sha256(Path(entry['file']).read_bytes()).hexdigest()
    assert actual==entry['sha256'],key
    hashes[key]=actual
(ROOT/'package_check.json').write_text(json.dumps({'gif_duration_ms':duration,'original_texture_hashes_match_r6':hashes,
    'rendered_file_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.rglob('*.png')}},indent=2))
print('Review package:',ROOT)

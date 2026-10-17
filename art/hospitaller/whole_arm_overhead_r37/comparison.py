"""Matched right-camera decoded review comparison, no pose/image corrections."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

p=argparse.ArgumentParser()
p.add_argument('--new',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
old=Path('D:/CodexArtProjects/hospitaller-overhead-r36/body_c/rejected_review_20261016.gif')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(old)=='4c4292fe87a271f36c2ed76dc66f2b23552e36354e26ad1f67f77f73c9d49c7d'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
frames,timing=[],[]
with Image.open(old) as before,Image.open(a.new) as after:
    assert before.n_frames==after.n_frames==39 and before.size==after.size==(1200,1050)
    for index in range(39):
        before.seek(index)
        after.seek(index)
        assert before.info['duration']==after.info['duration']
        timing.append(after.info['duration'])
        frame=Image.new('RGB',(800,516),(36,40,42))
        draw=ImageDraw.Draw(frame)
        draw.text((12,8),'Rejected R36 | elbow-driven',font=font,fill='#eceff0')
        draw.text((412,8),'R37 | whole-arm candidate',font=font,fill='#eceff0')
        for column,source in enumerate((before,after)):
            frame.paste(source.convert('RGB').crop((400,58,800,538)),(column*400,36))
        frames.append(frame)
palette=Image.new('RGB',(800,516*5))
for row,index in enumerate((0,10,16,22,38)): palette.paste(frames[index],(0,row*516))
palette=palette.quantize(colors=256)
images=[frame.quantize(palette=palette,dither=Image.Dither.NONE) for frame in frames]
images[0].save(a.out,save_all=True,append_images=images[1:],duration=timing,loop=0,disposal=2,optimize=False)
with Image.open(a.out) as result:
    assert result.n_frames==39
    for index,t in enumerate(timing):
        result.seek(index)
        assert result.info['duration']==t
a.out.with_suffix('.json').write_text(json.dumps(dict(old_sha256=sha(old),new_sha256=sha(a.new),
    output_sha256=sha(a.out),frames=39,view='right',matched_source_frames=list(range(121,198,2)),
    scope='Decoded original native reviews, matching camera/timing; no retouching or resampling.'),indent=2)+'\n')
print('PASS matched right-camera39-frame comparison')

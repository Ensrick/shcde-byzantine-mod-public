"""Expose phases from the encoded GIFs, not only pre-encode render frames."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps

p=argparse.ArgumentParser()
p.add_argument('--review',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--font',required=True)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
font=ImageFont.truetype(a.font,15)
receipt=json.loads((a.review/'media.json').read_text())
reports=[]
for name,record in receipt['media'].items():
    if not name.endswith('.gif'):
        continue
    path=a.review/name
    assert hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256']
    gif=Image.open(path)
    assert gif.n_frames==73 and path.stat().st_size<5_000_000
    chosen=[round(i*72/11) for i in range(12)]
    sheet=Image.new('RGB',(1600,810),(243,246,247))
    duration=[]
    difference=[]
    previous=None
    for i in range(gif.n_frames):
        gif.seek(i)
        rgb=np.array(gif.convert('RGB'))
        assert rgb.std()>10
        if previous is not None:
            difference.append(float(np.abs(rgb.astype(float)-previous).mean()))
        previous=rgb.astype(float)
        duration.append(gif.info['duration'])
        if i in chosen:
            j=chosen.index(i)
            panel=ImageOps.contain(Image.fromarray(rgb),(400,243),Image.Resampling.LANCZOS)
            sheet.paste(panel,(j%4*400+(400-panel.width)//2,j//4*270+26))
            ImageDraw.Draw(sheet).text((j%4*400+8,j//4*270+5),f'Decoded R22 frame {i}',font=font,fill=(26,34,38))
    assert abs(sum(duration[:-1])-5960)<=10 and duration[-1]==1000
    target=a.out/(path.stem+'_decoded.png')
    sheet.save(target)
    reports.append(dict(name=name,sha256=record['sha256'],frames=gif.n_frames,duration_ms=sum(duration),
        max_mean_rgb_step=max(difference),decoded_sheet=target.name,visual_review_pending=True))
(a.out/'media_checks.json').write_text(json.dumps(reports,indent=2))
print(json.dumps(reports))

"""Decode all encoded frames and expose complete-action phases for review."""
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
media=json.loads((a.review/'media.json').read_text())
reports=[]
for name,record in media['media'].items():
    if not name.endswith('.gif'):
        continue
    path=a.review/name
    assert hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256']
    gif=Image.open(path)
    assert gif.n_frames==73 and path.stat().st_size<5_000_000
    sheet=Image.new('RGB',(1600,810),(243,246,247))
    chosen=[round(i*72/11) for i in range(12)]
    times=[]
    for i in range(73):
        gif.seek(i)
        rgb=np.array(gif.convert('RGB'))
        assert rgb.std()>10
        times.append(gif.info['duration'])
        if i in chosen:
            j=chosen.index(i)
            panel=ImageOps.contain(Image.fromarray(rgb),(400,243),Image.Resampling.LANCZOS)
            sheet.paste(panel,(j%4*400,j//4*270+26))
            ImageDraw.Draw(sheet).text((j%4*400+8,j//4*270+5),f'Decoded R24 frame {i}',font=font,fill=(26,34,38))
    assert sum(times[:-1])==5960 and times[-1]==1000
    target=a.out/(path.stem+'_decoded.png')
    sheet.save(target)
    reports.append(dict(name=name,sha256=record['sha256'],frames=73,duration_ms=sum(times),decoded_sheet=target.name))
(a.out/'media_checks.json').write_text(json.dumps(reports,indent=2))
print(json.dumps(reports))

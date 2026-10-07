"""Decode the delivered GIFs and expose phase sheets for actual visual review."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

parser=argparse.ArgumentParser()
parser.add_argument('--review',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--font',required=True)
args=parser.parse_args()
args.out.mkdir(parents=True,exist_ok=False)
font=ImageFont.truetype(args.font,16)
reports=[]
for action,suffix in ((a,s) for a in ('Mount','Dismount') for s in ('','_Rear_Right')):
    path=args.review/f'Crusader_{action}{suffix}_R21.gif'
    image=Image.open(path)
    count=image.n_frames
    assert count==73,(path.name,count)
    chosen=sorted({0,count-1,*[round(i*(count-1)/11) for i in range(12)]})
    sheet=Image.new('RGB',(4*400,3*270),(243,246,247))
    durations=[]
    differences=[]
    previous=None
    for i in range(count):
        image.seek(i)
        frame=np.array(image.convert('RGB'))
        assert frame.std()>10 and np.count_nonzero(frame!=frame[0,0])>10000
        if previous is not None:
            differences.append(float(np.abs(frame.astype(float)-previous).mean()))
        previous=frame.astype(float)
        durations.append(image.info.get('duration',0))
        if i in chosen:
            j=chosen.index(i)
            panel=Image.fromarray(frame).resize((400,243),Image.Resampling.LANCZOS)
            sheet.paste(panel,(j%4*400,j//4*270+26))
            ImageDraw.Draw(sheet).text((j%4*400+8,j//4*270+5),f'{action} decoded frame {i}',font=font,fill=(26,34,38))
    assert abs(sum(durations[:-1])-5960)<=10 and durations[-1]==1000,durations
    assert path.stat().st_size<5_000_000
    target=args.out/f'{action.lower()}{suffix.lower()}_decoded.png'
    sheet.save(target)
    reports.append(dict(action=action,name=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        bytes=path.stat().st_size,frames=count,size=list(image.size),duration_ms=sum(durations),
        endpoint_hold_ms=durations[-1],max_mean_rgb_step=max(differences),
        decoded_sheet=target.name,visual_review_pending=True))
(args.out/'media_checks.json').write_text(json.dumps(reports,indent=2))
print(json.dumps(reports))

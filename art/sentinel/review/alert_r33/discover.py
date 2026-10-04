import json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=HERE/'out';OUT.mkdir(exist_ok=True)
SRC=ROOT/'art/reference_workflow/cases/sentinel-alert-r33-donor'
samples=json.loads((SRC/'joints.json').read_text())['samples'];first=np.array(samples[0]['bones']['Head']['matrix_world'])[:3,:3];rows=[]
for r in samples:
    delta=np.array(r['bones']['Head']['matrix_world'])[:3,:3]@np.linalg.inv(first)
    look=delta@np.array([0,-1,0]);yaw=math.degrees(math.atan2(look[0],-look[1]));pitch=math.degrees(math.asin(np.clip(look[2]/np.linalg.norm(look),-1,1)))
    rows.append({'time_s':r['action_time_seconds'],'yaw_deg':yaw,'pitch_deg':pitch})
(HERE/'scan_reference.json').write_text(json.dumps({'source_sha256':'8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8','action':'Idle_No_Loop','duration_s':2.5,'samples':rows},indent=2)+'\n')
files=sorted((SRC/'labelled/Idle_No_Loop').glob('*.png'))
for first in range(0,len(files),8):
    frames=[Image.open(p).convert('RGB') for p in files[first:first+8]];w,h=frames[0].size
    sheet=Image.new('RGB',(w*2,(h+20)*4),(48,51,58));draw=ImageDraw.Draw(sheet)
    for j,im in enumerate(frames):
        x,y=j%2*w,j//2*(h+20);sheet.paste(im,(x,y));draw.text((x+5,y+h+3),f'Source {(first+j)/12:.3f}s',fill='white')
    sheet.save(OUT/f'donor_complete_{first:02}.jpg')
print('Source scan range',min(r['yaw_deg'] for r in rows),max(r['yaw_deg'] for r in rows),'pitch',min(r['pitch_deg'] for r in rows),max(r['pitch_deg'] for r in rows))

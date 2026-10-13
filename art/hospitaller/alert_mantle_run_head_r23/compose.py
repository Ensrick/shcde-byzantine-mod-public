"""Compose complete same-rate native RGB reviews, with optional close framing."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont

ART=Path(__file__).resolve().parents[2]


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--name',required=True)
    p.add_argument('--label',required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    frames_dir=a.out/'frames'
    frames_dir.mkdir()
    r=json.loads((a.raw/'render.json').read_text())
    assert not r['live_physics'] and r['samples']>=32
    palette=ART/'sentinel/review/team_palette_r64/native_palette.json'
    assert sha(palette)=='b75f8ed4d0b9e99d7efbf002212c967abe9511d6e365487d647ff78fb7c55321'
    rgb=np.array(json.loads(palette.read_text())['colours'][1]['rgb'])
    w,h=r['dimensions']
    states,views=r['states'],r['views']
    width=w*len(views)
    height=42+(h+28)*len(states)
    size=[width//2*2,(height+1)//2*2]
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
    checks=[]
    for i,f in enumerate(r['frames']):
        canvas=Image.new('RGB',tuple(size),(36,40,42))
        draw=ImageDraw.Draw(canvas)
        draw.text((12,10),f'{a.label} | {(f-r["frames"][0])/r["fps"]:.2f}s',font=font,fill='#eceff0')
        for row,state in enumerate(states):
            y=42+row*(h+28)
            for col,view in enumerate(views):
                paths=[a.raw/f'{s}_{state}_{view}_{i:03d}.png' for s in ('neutral','mask')]
                neutral,mask=[np.array(Image.open(x).convert('RGBA')) for x in paths]
                assert neutral.shape==(h,w,4)
                assert np.array_equal(neutral[:,:,3],mask[:,:,3])
                assert np.count_nonzero(neutral[:,:,3])>1000
                amount=mask[:,:,:1]/255
                neutral[:,:,:3]=np.rint(neutral[:,:,:3]*(1-amount+amount*rgb)).clip(0,255).astype('uint8')
                panel=Image.new('RGBA',(w,h),(36,40,42,255))
                panel.alpha_composite(Image.fromarray(neutral))
                canvas.paste(panel.convert('RGB'),(col*w,y+28))
                draw.text((col*w+12,y+4),view+' | '+('cloak on' if state=='clothed' else 'cloak off'),font=font,fill='#eceff0')
                checks.append(dict(frame=f,state=state,view=view,hashes={x.name:sha(x) for x in paths}))
        canvas.save(frames_dir/f'frame_{i:03d}.png')
    job=dict(frames=str(frames_dir),fps=r['preview_fps'],size=size,output=str(a.out/(a.name+'.mp4')))
    (a.out/'encode_job.json').write_text(json.dumps([job],indent=2)+'\n')
    (a.out/'composition.json').write_text(json.dumps(dict(candidate_sha256=r['candidate_sha256'],palette_sha256=sha(palette),
        rgb=list(rgb),frames=r['frames'],size=size,fps=r['preview_fps'],duration_seconds=len(r['frames'])/r['preview_fps'],
        states=states,views=views,render_checks=checks,video=a.name+'.mp4'),indent=2)+'\n')
    print('R23 COMPLETE RGB REVIEW',len(r['frames']),size,flush=True)


if __name__=='__main__':
    main()

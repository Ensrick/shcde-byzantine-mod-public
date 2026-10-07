"""Production-lit R23 review with native palette and paired GIF views."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

p=argparse.ArgumentParser()
p.add_argument('--raw',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
p.add_argument('--font',required=True)
p.add_argument('--receipt',type=Path)
p.add_argument('--before',type=Path)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
r=json.loads((a.receipt or a.raw/'render.json').read_text())
assert r['production'] and r['renderer']=='CYCLES'
font=ImageFont.truetype(a.font,15)
team=np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
panels={}
checks=[]
for view in r['views']:
    for frame in r['frames']:
        neutral=np.array(Image.open(a.raw/f'neutral_{view}_{frame:03d}.png').convert('RGBA'))
        mask=np.array(Image.open(a.raw/f'mask_{view}_{frame:03d}.png').convert('RGBA'))
        assert np.array_equal(neutral[:,:,3],mask[:,:,3])
        coverage=mask[:,:,:1].astype(float)/255
        colored=neutral.copy()
        colored[:,:,:3]=np.rint(neutral[:,:,:3]*(1-coverage+coverage*team)).clip(0,255).astype(np.uint8)
        assert np.array_equal(colored[coverage[:,:,0]==0],neutral[coverage[:,:,0]==0])
        y,x=np.where(colored[:,:,3]>0)
        margin=min(int(x.min()),int(y.min()),399-int(x.max()),439-int(y.max()))
        assert len(x)>1500 and margin>=2,(view,frame,margin)
        checks.append(dict(view=view,frame=frame,margin_pixels=margin))
        bg=Image.new('RGBA',(400,440),(214,222,226,255))
        bg.alpha_composite(Image.fromarray(colored))
        panels[view,frame]=bg.convert('RGB')
action=r['motion']['action'].title()
proof=len(r['frames'])<25
label='Arm Proof - cloth/shield hidden' if r.get('unobstructed') else 'Cloth Cleanup'
frames=r['frames']
times=[round(100*(f-frames[0])/24)*10 for f in frames]
durations=[200]*len(frames) if proof else [times[i+1]-times[i] for i in range(len(times)-1)]+[1000]
outputs=[]
for start in range(0,len(r['views']),2):
    views=r['views'][start:start+2]
    suffix='' if start==0 else '_Rear_Right'
    sequence=[]
    for frame in frames:
        canvas=Image.new('RGB',(400*len(views),486),(243,246,247))
        draw=ImageDraw.Draw(canvas)
        draw.text((12,8),f'{action} | R23 {label} | {(frame-1)/24:.2f}s',font=font,fill=(26,34,38))
        for i,view in enumerate(views):
            canvas.paste(panels[view,frame],(i*400,32))
            draw.text((i*400+12,467),view.replace('_',' ').title(),font=font,fill=(26,34,38))
        sequence.append(canvas)
    if not proof:
        target=a.out/f'Crusader_{action}_Cloth{suffix}_R23.gif'
        sequence[0].save(target,save_all=True,append_images=sequence[1:],duration=durations,loop=0,optimize=False,disposal=2)
        decoded=Image.open(target)
        assert decoded.n_frames==len(frames) and target.stat().st_size<5_000_000
        elapsed=[]
        for i in range(decoded.n_frames):
            decoded.seek(i)
            assert np.array(decoded.convert('RGB')).std()>10
            elapsed.append(decoded.info['duration'])
        assert elapsed==durations
        outputs.append(target)
chosen=frames if proof else [frames[round(i*(len(frames)-1)/7)] for i in range(8)]
sheet=Image.new('RGB',(400*len(chosen),486*len(r['views'])),(243,246,247))
draw=ImageDraw.Draw(sheet)
for row,view in enumerate(r['views']):
    for col,frame in enumerate(chosen):
        sheet.paste(panels[view,frame],(400*col,486*row+32))
        draw.text((400*col+8,486*row+8),f'{view} f{frame} | R23 {label}',font=font,fill=(26,34,38))
target=a.out/f'Crusader_{action}_{"Arm_Proof" if r.get("unobstructed") else "Cloth_Phases"}_R23.png'
sheet.save(target)
outputs.append(target)
if a.before:
    baseline=json.loads((a.before/'render.json').read_text())
    assert baseline['candidate_sha256']=='58f2db1c8520e47d74249030c5005c0e56732ab742f6cfc118eec3a72f1016a5'
    assert baseline['production'] and baseline['renderer']=='CYCLES'
    common=[f for f in (1,59,85,97,125,144) if f in frames and f in baseline['frames']]
    assert len(common)>=4
    compared=Image.new('RGB',(800*len(common),486*len(r['views'])),(243,246,247))
    draw=ImageDraw.Draw(compared)
    for row,view in enumerate(r['views']):
        for col,frame in enumerate(common):
            neutral=np.array(Image.open(a.before/f'neutral_{view}_{frame:03d}.png').convert('RGBA'))
            mask=np.array(Image.open(a.before/f'mask_{view}_{frame:03d}.png').convert('RGBA'))
            assert np.array_equal(neutral[:,:,3],mask[:,:,3])
            coverage=mask[:,:,:1].astype(float)/255
            neutral[:,:,:3]=np.rint(neutral[:,:,:3]*(1-coverage+coverage*team)).clip(0,255).astype(np.uint8)
            bg=Image.new('RGBA',(400,440),(214,222,226,255))
            bg.alpha_composite(Image.fromarray(neutral))
            compared.paste(bg.convert('RGB'),(800*col,486*row+32))
            compared.paste(panels[view,frame],(800*col+400,486*row+32))
            draw.text((800*col+8,486*row+8),f'{view} f{frame} | R22 before',font=font,fill=(26,34,38))
            draw.text((800*col+408,486*row+8),'R23 candidate',font=font,fill=(26,34,38))
    target=a.out/f'Crusader_{action}_Before_After_R23.png'
    compared.save(target)
    outputs.append(target)
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
(a.out/'media.json').write_text(json.dumps(dict(candidate_sha256=r['candidate_sha256'],
    action=action,frames=frames,views=r['views'],unobstructed=r.get('unobstructed',False),
    renderer='cycles-atlas',checks=checks,palette_sha256=sha(a.palette),
    native_tint_formula='sourceRGB*(1-maskR+maskR*rendererTeamRGB)',
    media={path.name:dict(sha256=sha(path),bytes=path.stat().st_size) for path in outputs}),indent=2))
print(json.dumps([path.name for path in outputs]))

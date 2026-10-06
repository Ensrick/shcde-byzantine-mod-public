"""Package an R21 cloth trial's fast playback for author review (Claude, 2026-10-05).

System Python with Pillow: py -3 claude_package_r21.py <trial number>
Input: <trial>/fast_frames/<view>_<motion frame>.png (render_r21.py fast mode,
every 2 motion frames at 30 fps). Output in <trial>/review/:
- one GIF per view and one four-view GIF at 15 fps. GIF delays are stored in
  10 ms units, so delays cycle 70/70/60 ms to keep the true 66.7 ms average;
  the total equals the 160-frame action at 30 fps (5.33 s).
- labelled contact sheets every 10 motion frames.
- manifest.json with input and output SHA-256.
"""
import hashlib,json,sys
from pathlib import Path
from PIL import Image,ImageDraw
# Argument: an R21 trial number, or a trial folder path (e.g. the R22 cloth trial).
ARG=sys.argv[1];ROOT=Path(ARG) if ('/' in ARG or chr(92) in ARG) else Path('D:/CodexArtBackups/lord-attack-r21')/f'cloth_trial_{ARG}'
R23='lord-attack-r23' in str(ROOT);R22=('lord-attack-r22' in str(ROOT)) or R23;T=(('R23-' if R23 else 'R22-')+ROOT.name.split('_')[-1]) if R22 else ARG
SRC=ROOT/'fast_frames';OUT=ROOT/'review';OUT.mkdir(exist_ok=True)
VIEWS=['front','quarter','side','rear'];FRAMES=list(range(0,161,2))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def phase(f):
    # From authoring_report.json source_time / bend_extra_deg: guard hold, strike
    # with the waist bend ramping in (frames 35-60), bent hold at the bottom of
    # the strike (source time ~55, bend 18 deg, frames 60-100), recovery, guard.
    if R23:  # strike_r23.py timing knots: recovery re-timed, guard hold from 148
        return 'guard' if f<6 else 'raise' if f<44 else 'strike' if f<60 else 'follow-through' if f<80 else 'recovery' if f<148 else 'guard'
    if R22:  # strike_r22.py timing knots: hold, wind-up, downswing, follow-through, recovery, hold
        return 'guard' if f<6 else 'wind-up' if f<44 else 'strike' if f<60 else 'follow-through' if f<80 else 'recovery' if f<152 else 'guard'
    return 'guard' if f<15 else 'strike' if f<60 else 'bent, end of strike' if f<100 else 'recovery' if f<140 else 'guard'
def frame(v,f,label=True):
    im=Image.open(SRC/f'{v}_{f:03d}.png').convert('RGB')
    if label:
        d=ImageDraw.Draw(im);d.rectangle((0,0,im.width,16),fill=(20,20,24));d.text((4,2),f'T{T} {v}  motion {f:3d}/160  {phase(f)}',fill=(235,235,235))
    return im
delays=[[70,70,60][i%3] for i in range(len(FRAMES))]
inputs={f'{v}_{f:03d}.png':sha(SRC/f'{v}_{f:03d}.png') for v in VIEWS for f in FRAMES}
outputs={}
for v in VIEWS:
    ims=[frame(v,f) for f in FRAMES];p=OUT/f'lord_{T.lower()}_{v}_15fps.gif' if R22 else OUT/f'lord_r21_t{T}_{v}_15fps.gif'
    ims[0].save(p,save_all=True,append_images=ims[1:],duration=delays,loop=0,optimize=True);outputs[p.name]=sha(p)
    W,H=ims[0].size;sel=list(range(0,161,10));cols=len(sel)
    sheet=Image.new('RGB',(W*cols//2+W*(cols%2),H*2),(10,10,12))
    for k,f in enumerate(sel):sheet.paste(frame(v,f),((k%((cols+1)//2))*W,(k//((cols+1)//2))*H))
    s=OUT/(f'lord_{T.lower()}_{v}_sheet.png' if R22 else f'lord_r21_t{T}_{v}_sheet.png');sheet.save(s);outputs[s.name]=sha(s)
combo=[]
for f in FRAMES:
    row=[frame(v,f) for v in VIEWS];W,H=row[0].size;c=Image.new('RGB',(W*len(row),H))
    for k,im in enumerate(row):c.paste(im,(k*W,0))
    combo.append(c.resize((c.width*3//4,c.height*3//4),Image.LANCZOS))
p=OUT/(f'lord_{T.lower()}_four_views_15fps.gif' if R22 else f'lord_r21_t{T}_four_views_15fps.gif');combo[0].save(p,save_all=True,append_images=combo[1:],duration=delays,loop=0,optimize=True);outputs[p.name]=sha(p)
manifest=dict(trial=T,candidate=str(ROOT/'Lord_R21_Cloth_Attack_REVIEW.blend'),candidate_sha256=sha(ROOT/'Lord_R21_Cloth_Attack_REVIEW.blend'),frames=f'motion 0-160 every 2 (review frames 60-220)',fps=15,total_duration_s=sum(delays[:-1])/1000,delays_ms='70/70/60 cycle',inputs=inputs,outputs=outputs,author_review='pending')
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=1));print('packaged',len(outputs),'files; duration',manifest['total_duration_s'],'s')

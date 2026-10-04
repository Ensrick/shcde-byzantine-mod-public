"""Decode the entire original guarded idle into source-bound review pages."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];REF=ROOT/'art/reference_workflow/cases/sentinel-alert-stance-r36-donor'
gif=Image.open(REF/'Idle_Shield_Loop_multiview.gif');frames=[]
for j in range(gif.n_frames):
    gif.seek(j);frames.append(gif.convert('RGB'))
paths=[]
for start in range(0,len(frames),8):
    page=Image.new('RGB',(960,4*344),(25,29,34));draw=ImageDraw.Draw(page)
    for k,im in enumerate(frames[start:start+8]):
        im=im.copy();im.thumbnail((480,320));x,y=(k%2)*480,(k//2)*344;page.paste(im,(x,y+24));draw.text((x+5,y+4),f'Original Idle_Shield_Loop decoded frame {start+k}',fill='white')
    path=REF/f'donor_complete_{start:02}.jpg';page.save(path,quality=95);paths.append({'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
(HERE/'reference_receipt.json').write_text(json.dumps({'source_sha256':json.loads((REF/'receipt.json').read_text())['source_sha256'],'decoded_frames':len(frames),'evidence':paths,'limits':'Original guarded shield idle; equipment mismatch with Sentinel bow. Static decoded inspection, no GIF playback.'},indent=2)+'\n')

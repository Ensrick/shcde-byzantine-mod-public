"""Assemble unpainted native renders into timed review media."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
import numpy as np
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text());A=json.loads((H/'render_receipt.json').read_text());O=Path(S['scene']).parent
assert A['scene_sha256']==S['sha256'];views=A['views'];frames=list(range(1,234,2));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
edge_rows=[]
for view in views:
    for f in frames:
        a=np.array(Image.open(O/'review'/view/f'p{f:03d}.png').getchannel('A'))
        count=int((a[[0,-1],:]>16).sum()+(a[:,[0,-1]]>16).sum())
        edge_rows.append({'view':view,'frame':f,'border_alpha_pixels':count})
(H/'framing_checks.json').write_text(json.dumps({'scene_sha256':S['sha256'],'samples':len(edge_rows),'alpha_threshold':16,'checks':edge_rows,'failed_samples':[r for r in edge_rows if r['border_alpha_pixels']],'scope':'Native PNG edge coverage; not a continuous projected-geometry certificate.'},indent=2))
assert not any(r['border_alpha_pixels'] for r in edge_rows),'Preview geometry touches the image boundary; widen native cameras before composing.'
boxes={}
for view in views:
    boxes_seen=[Image.open(O/'review'/view/f'p{f:03d}.png').convert('RGBA').getchannel('A').getbbox() for f in frames]
    boxes_seen=[b for b in boxes_seen if b];assert boxes_seen
    boxes[view]=(max(0,min(b[0] for b in boxes_seen)-20),max(0,min(b[1] for b in boxes_seen)-20),min(540,max(b[2] for b in boxes_seen)+20),min(540,max(b[3] for b in boxes_seen)+20))
def native(view,f,size):
    p=O/'review'/view/f'p{f:03d}.png';im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,'#f0ece4');bg.alpha_composite(im)
    return bg.convert('RGB').resize(size,Image.Resampling.LANCZOS)
gif=[];native_hashes={}
for f in frames:
    row=Image.new('RGB',(480*len(views),450),'#f0ece4');d=ImageDraw.Draw(row)
    for j,view in enumerate(views):
        im=native(view,f,(540,540)).crop(boxes[view]);im.thumbnail((480,410),Image.Resampling.LANCZOS)
        # Fixed complete-action crop, same scale at every phase; no art edits.
        row.paste(im,(480*j+(480-im.width)//2,30+(410-im.height)//2));d.text((480*j+12,8),f'{view} | {(f-1)/40:.2f}s',fill='#262522')
        p=O/'review'/view/f'p{f:03d}.png';native_hashes[str(p)]=sha(p)
    gif.append(row)
out=H/'mameluke_arrow_lance_death_r73.gif';gif[0].save(out,save_all=True,append_images=gif[1:],duration=50,loop=0,optimize=True)
check=Image.open(out);durations=[]
for i in range(check.n_frames):check.seek(i);durations.append(check.info['duration'])
assert sum(durations)==len(frames)*50
sheets=[]
for view in views:
    fall=list(range(1,194,2))
    for offset in range(0,len(fall),24):
        batch=fall[offset:offset+24];sheet=Image.new('RGB',(4*270,6*295),'#f0ece4');d=ImageDraw.Draw(sheet)
        for j,f in enumerate(batch):
            x=(j%4)*270;y=(j//4)*295;sheet.paste(native(view,f,(270,270)),(x,y+25));d.text((x+8,y+7),f'{view} f{f} {(f-1)/40:.2f}s',fill='#262522')
        p=H/f'inspect_{view}_{offset//24+1}.jpg';sheet.save(p,quality=93);sheets.append(str(p))
(H/'media_receipt.json').write_text(json.dumps({'scene_sha256':S['sha256'],'gif':str(out),'gif_sha256':sha(out),'input_native_frames_per_view':len(frames),'encoded_gif_frames':check.n_frames,'total_duration_ms':sum(durations),'input_frame_duration_ms':50,'native_png_sha256':native_hashes,'inspection_sheets':sheets,'fixed_complete_action_crop':boxes,'appearance':'Native rendered model only; fixed complete-action crop, white compositing, resize, labels and palette quantization for preview; no image generation or asset painting','author_review':'pending','installed':False},indent=2))
print('Native review assembled:',out,'duration',sum(durations),'ms')

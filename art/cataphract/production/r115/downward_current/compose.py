"""Encode/decode the complete downward action; keep its recovery and endpoint."""
from pathlib import Path
import hashlib, json, sys
import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg
H = Path(__file__).resolve().parent
R = H.parents[4]
sys.path.insert(0, str(H.parent))
from cpu_guard import bound_current_process
bound_current_process()
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rec = read(H/'render_receipt.json')
assert len(rec['rows']) == 153
clips, pages = [], []
for view in ['front_arms', 'quarter', 'clasp']:
    rows = [x for x in rec['rows'] if x['view'] == view]
    assert len(rows) == 51
    for row in rows:
        assert sha(R/row['path']) == row['sha256']
    images = [Image.open(R/row['path']).convert('RGB') for row in rows]
    out = H/f'downward_{view}.mp4'
    assert not out.exists()
    writer = imageio_ffmpeg.write_frames(str(out), images[0].size, fps=20,
        codec='libx264', macro_block_size=16,
        output_params=['-crf', '19', '-preset', 'fast', '-threads', '1'])
    writer.send(None)
    for image in images[:-1]:
        writer.send(np.asarray(image))
    writer.close()
    reader = imageio_ffmpeg.read_frames(str(out), pix_fmt='rgb24')
    meta = next(reader)
    decoded = [Image.fromarray(np.frombuffer(x,np.uint8).reshape(meta['size'][1],meta['size'][0],3)) for x in reader]
    assert len(decoded) == 50 and meta['size'] == images[0].size and meta['fps'] == 20
    decoded.append(images[-1])
    for start in range(0, 51, 18):
        sheet = Image.new('RGB', (1320,720), (49,50,53))
        draw = ImageDraw.Draw(sheet)
        for j,image in enumerate(decoded[start:start+18]):
            x,y = (j%6)*220, (j//6)*240
            sheet.paste(image.resize((220,220),Image.Resampling.LANCZOS),(x,y+20))
            draw.text((x+3,y+3),f'{(start+j)*.05:.2f}s'+(' native endpoint' if start+j==50 else ''),fill='white')
        dest = H/f'{view}_decoded_{start:02d}.jpg'
        sheet.save(dest,quality=95)
        pages.append({'path':dest.relative_to(R).as_posix(),'sha256':sha(dest),'view':view,'decoded_indices':[start,min(start+17,50)]})
    clips.append({'path':out.relative_to(R).as_posix(),'sha256':sha(out),'fps':20,'frames':50,'duration_seconds':2.5})
(H/'media_receipt.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'clips':clips,'pages':pages,'scope':'Complete native downward action and recovery; actual decoded frame review, author verdict separate'},indent=2)+'\n',encoding='utf8')
print('Downward: three complete native-time movies,150 decoded frames and3 endpoints.')

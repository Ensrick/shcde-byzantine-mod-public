"""Native full-action review movies and complete decoded chronological pages."""
from pathlib import Path
import hashlib, json
import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg
from cpu_guard import bound_current_process
bound_current_process()
H = Path(__file__).resolve().parent; R = H.parents[3]
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rec = read(H / 'forward_cuff_render.json'); rows = rec['rows']
assert len(rows) == 153 and not (H / 'forward_cuff_media.json').exists()
for row in rows: assert sha(R / row['path']) == row['sha256']
media, sheets = [], []
for view in ['whole', 'front_arms', 'side_arm']:
    images = [Image.open(R / row['path']).convert('RGB') for row in rows if row['view'] == view]
    assert len(images) == 51
    output = H / f'forward_cuffs_{view}.mp4'
    writer = imageio_ffmpeg.write_frames(str(output), images[0].size, fps=20, codec='libx264',
                                       output_params=['-crf', '20', '-preset', 'fast', '-threads', '1'])
    writer.send(None)
    for im in images[:-1]: writer.send(np.asarray(im))
    writer.close()
    reader = imageio_ffmpeg.read_frames(str(output), pix_fmt='rgb24'); metadata = next(reader)
    decoded = [Image.fromarray(np.frombuffer(x, np.uint8).reshape(metadata['size'][1], metadata['size'][0], 3)) for x in reader]
    assert len(decoded) == 50 and abs(metadata['fps'] - 20) < .001
    decoded.append(images[-1]) # Exact native endpoint retained, labelled apart.
    for start in range(0, len(decoded), 18):
        group = decoded[start:start + 18]; tw = 220; th = round(images[0].height * tw / images[0].width)
        sheet = Image.new('RGB', (tw * 6, (th + 20) * 3), (52, 53, 57)); draw = ImageDraw.Draw(sheet)
        for i, image in enumerate(group):
            x, y = (i % 6) * tw, (i // 6) * (th + 20)
            sheet.paste(image.resize((tw, th), Image.Resampling.LANCZOS), (x, y + 20))
            draw.text((x + 3, y + 3), f'{(start + i) * .05:.2f}s' + (' native endpoint' if start + i == 50 else ''), fill='white')
        p = H / f'forward_cuffs_{view}_decoded_{start:02d}.jpg'; sheet.save(p, quality=94)
        sheets.append({'path': p.relative_to(R).as_posix(), 'sha256': sha(p), 'view': view,
                       'decoded_indices': [start, start + len(group) - 1]})
    media.append({'path': output.relative_to(R).as_posix(), 'sha256': sha(output),
                  'decoded_frames': 50, 'fps': metadata['fps'], 'duration_seconds': 2.5})
    images[0].save(H / f'forward_cuffs_{view}_start.png')
    images[-1].save(H / f'forward_cuffs_{view}_recovery.png')
(H / 'forward_cuff_media.json').write_text(json.dumps({'scene_sha256': rec['scene_sha256'], 'clips': media,
    'sheets': sheets, 'scope': 'All full native action frames decoded for actual inspection; agent/author review pending; no installation.'}, indent=2) + '\n', encoding='utf8')
print('Complete forward fitting: three2.5s movies,150 decoded frames plus three native endpoints, nine inspection pages')

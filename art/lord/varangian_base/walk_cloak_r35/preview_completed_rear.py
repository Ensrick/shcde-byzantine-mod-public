"""Expose the already complete rear motion while other views finish."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import numpy as np
from PIL import Image

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN / 'media_review'))
from media_common import ROOT, SIZE, FF, PROBE, check_executables, sha

check_executables()
build_path = ROOT / 'recovered_v1/build.json'
build = json.loads(build_path.read_text())
source = Path(build['candidate'])
assert sha(source) == build['candidate_sha256']
dispatch = json.loads((ROOT / 'review__rear.dispatch/dispatch.json').read_text(encoding='utf-8-sig'))
assert dispatch['source_sha256'] == build['candidate_sha256']
assert sha(dispatch['recipe_snapshot']) == sha(dispatch['recipe']) == dispatch['recipe_sha256']
complete = json.loads((ROOT / 'ORIGINAL_RENDER_COMPLETION.json').read_text())
assert 'all60 red frames' in complete['rear']['output']
frames = []
hashes = {}
folder = ROOT / 'review__rear/rear_walk'
assert {p.name for p in folder.iterdir()} == {f'{i:03d}.png' for i in range(60)}
for i in range(60):
    p = folder / f'{i:03d}.png'
    with Image.open(p) as im:
        im.load()
        assert im.size == SIZE and im.info['Frame'] == str(240 + 2 * i)
        assert Path(im.info['File']).resolve() == source.resolve()
        assert im.info['Camera'] == 'R35 rear' and im.info['cycles.ViewLayer.samples'] == '16'
        frames.append(np.array(im.convert('RGB')))
    hashes[p.name] = sha(p)
out = ROOT / 'completed_rear_preview'
out.mkdir(exist_ok=False)
video = out / 'rear_walk.mp4'
subprocess.run([str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
    '-framerate', '30', '-i', str(folder / '%03d.png'), '-frames:v', '60', '-an',
    '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709',
    '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-color_range', 'tv',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
    '-movflags', '+faststart', str(video)], capture_output=True, check=True, timeout=60)
raw = subprocess.check_output([str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin',
    '-i', str(video), '-vf', 'scale=in_color_matrix=bt709:in_range=tv:out_range=full',
    '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1'], timeout=60)
decoded = np.frombuffer(raw, np.uint8).reshape(60, SIZE[1], SIZE[0], 3)
errors = [float(np.abs(decoded[i].astype(np.int16) - a.astype(np.int16)).mean())
          for i, a in enumerate(frames)]
assert max(errors) < 5 and np.mean(errors) < 3
# Internal chronological review sheet of every decoded frame, not user delivery.
sheet = Image.new('RGB', (SIZE[0] * 10, SIZE[1] * 6))
for i, a in enumerate(decoded):
    sheet.paste(Image.fromarray(a), (i % 10 * SIZE[0], i // 10 * SIZE[1]))
sheet.save(out / 'all_frames.jpg', quality=92)
(out / 'receipt.json').write_text(json.dumps({
    'candidate_sha256': sha(source), 'original_dispatch_sha256': sha(ROOT / 'review__rear.dispatch/dispatch.json'),
    'recipe_sha256': sha(__file__), 'inherited_png_hashes': hashes,
    'decoded_frames': 60, 'frame_mean_abs_rgb_error': errors,
    'video_sha256': sha(video), 'video_bytes': video.stat().st_size,
    'scope': 'Already completed native rear240..358, full2second walk; other views still rendering. Neckline/loop unfinished; no native save.'}, indent=2), encoding='utf-8')
print('Complete rear motion preview', video)

"""Check every decoded MP4 frame against RGB inputs before review/publication."""
import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from compose import sha

p = argparse.ArgumentParser()
p.add_argument('--media', type=Path, required=True)
p.add_argument('--publish', type=Path)
a = p.parse_args()
r = json.loads((a.media / 'composition.json').read_text())
video = json.loads((a.media / 'video.json').read_text())[0]
path = a.media / video['video']
assert sha(path) == video['sha256']
count = len(r['frames'])
assert video['encoded_frames'] == video['decoded_frames'] == count == 97
assert video['dimensions'] == r['size'] and video['fps'] == r['fps'] == 24
files = sorted((a.media / 'decoded').glob('frame_*.png'))
assert len(files) == count
errors, decoded = [], []
for i, file in enumerate(files):
    source = np.array(Image.open(a.media / 'frames' / file.name).convert('RGB'))
    actual = Image.open(file).convert('RGB')
    assert actual.size == tuple(r['size'])
    delta = np.abs(np.array(actual).astype('int16') - source.astype('int16'))
    mean = float(delta.mean())
    assert mean < 3, ('RGB decode mismatch', i, mean)
    errors.append(dict(index=i, frame=r['frames'][i], mean_absolute_rgb_error=mean,
                       maximum_rgb_error=int(delta.max()), sha256=sha(file)))
    decoded.append(actual)
for start in range(0, count, 12):
    tw = 780
    th = round(decoded[0].height * tw / decoded[0].width)
    sheet = Image.new('RGB', (tw*3, th*4), (22, 25, 27))
    for j, frame in enumerate(decoded[start:start+12]):
        sheet.paste(frame.resize((tw, th), Image.Resampling.LANCZOS), ((j%3)*tw, (j//3)*th))
    out = a.media / f'decoded_chronology_{start//12:02d}.jpg'
    if not out.exists():
        sheet.save(out, quality=94)
published = []
if a.publish:
    a.publish.mkdir(parents=True, exist_ok=True)
    still = a.media / 'Crusader_Alert_Closeup_R22_048.png'
    clipping = a.media / 'frames' / 'frame_084.png'
    for source, name in ((path, path.name), (still, 'Crusader_Sword_Shield_Alert_Closeup_R22.png'),
                         (clipping, 'Crusader_Sword_Shield_Alert_Closeup_R22_Clipping.png')):
        target = a.publish / name
        if target.exists():
            assert sha(target) == sha(source), 'Do not overwrite an older review'
        else:
            shutil.copy2(source, target)
        assert sha(target) == sha(source)
        published.append(dict(path=str(target), sha256=sha(target), bytes=target.stat().st_size))
report = dict(candidate_sha256=r['candidate_sha256'], video=video, samples=errors,
              maximum_mean_rgb_error=max(x['mean_absolute_rgb_error'] for x in errors),
              published=published,
              limitation='Lossy RGB transport check and full decode, not a temporal-artifact or animation-quality certification.')
name = 'published.json' if a.publish else 'verification.json'
(a.media / name).write_text(json.dumps(report, indent=2)+'\n')
print('FULL VIDEO DECODE VERIFIED', count, report['maximum_mean_rgb_error'], len(published))

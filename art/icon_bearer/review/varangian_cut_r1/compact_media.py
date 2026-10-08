"""Two-angle playback from actual renders, with verified frame count/timing."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('--frames', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()
source, out = Path(a.frames), Path(a.out)
out.mkdir(parents=True, exist_ok=True)
render = json.loads((source / 'render_receipt.json').read_text())
frames = render['frames']
assert frames == list(range(85, 161)), 'Complete fixed-rate review required'
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 13)
tiles = []
for i, frame in enumerate(frames):
    tile = Image.new('RGB', (576, 400), '#222426')
    draw = ImageDraw.Draw(tile)
    for j, view in enumerate(('quarter', 'side')):
        im = Image.open(source / f'{view}_{i:03d}.png').convert('RGB')
        tile.paste(im.resize((288, 384), Image.Resampling.LANCZOS), (j * 288, 0))
        draw.text((j * 288 + 6, 384), f'{view} | {(frame - 85) / 30:.2f} s', font=font, fill='white')
    tiles.append(tile)

# One fixed palette avoids changing team/metal colors between GIF frames.
atlas = Image.new('RGB', (144 * 8, 100 * 10))
for i, tile in enumerate(tiles):
    atlas.paste(tile.resize((144, 100)), (i % 8 * 144, i // 8 * 100))
palette = atlas.quantize(colors=96, method=Image.Quantize.MEDIANCUT)
indexed = [tile.quantize(palette=palette, dither=Image.Dither.NONE) for tile in tiles]
duration = [round((i + 1) * 10 / 3) * 10 - round(i * 10 / 3) * 10 for i in range(len(tiles))]
gif = out / 'cut_two_angles.gif'
indexed[0].save(gif, save_all=True, append_images=indexed[1:], duration=duration, loop=0, disposal=2, optimize=False)
with Image.open(gif) as check:
    assert check.n_frames == len(frames)
    total = 0
    for i in range(check.n_frames):
        check.seek(i)
        assert check.info['duration'] == duration[i]
        total += check.info['duration']
    assert total == sum(duration)
assert gif.stat().st_size < 5_000_000, 'Keep inline preview compact'

video = out / 'cut_two_angles.mp4'
process = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-v', 'error',
    '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '576x400', '-r', '30', '-i', '-',
    '-an', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(video)], stdin=subprocess.PIPE)
for tile in tiles:
    process.stdin.write(tile.tobytes())
process.stdin.close()
assert process.wait() == 0
stream = imageio_ffmpeg.read_frames(str(video), pix_fmt='rgb24')
metadata = next(stream)
count = sum(1 for _ in stream)
assert metadata['fps'] == 30 and count == len(frames)

receipt_path = out / 'media_receipt.json'
receipt = json.loads(receipt_path.read_text())
assert receipt['candidate_sha256'] == render['candidate_sha256']
for p in (gif, video):
    receipt['files'][p.name] = {'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size}
receipt['compact_playback'] = {'views': ['quarter', 'side'], 'source': str(source),
    'frames': frames, 'mp4_decoded_frames': count, 'fps': 30, 'gif_total_ms': total,
    'method': 'Actual render pixels, labels/resampling/fixed 96-color GIF palette; no geometry or motion edits.'}
receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
print('Verified compact playback:', count, 'frames;', gif.stat().st_size, 'GIF bytes;', video.stat().st_size, 'MP4 bytes')

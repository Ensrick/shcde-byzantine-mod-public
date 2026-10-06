"""R49 review clips: game camera and side view side by side, per mode, as GIF (and MP4 when ffmpeg exists)."""
import shutil, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path('D:/CodexArt/shcde-mameluke-design/design_r49'); FR = ROOT / 'frames'
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 20); BG = (32, 33, 37)
LABEL = {'stationary': 'Mameluke: Border Rider forward shot, standing horse', 'riding': 'Mameluke: Border Rider forward shot, riding'}
for mode in ('stationary', 'riding'):
    names = sorted(p.name for p in (FR / mode / 'game').glob('*.png'))
    if not names: continue
    frames = []
    for n in names:
        tiles = []
        for view in ('game', 'side'):
            im = Image.open(FR / mode / view / n).convert('RGBA'); bg = Image.new('RGBA', im.size, BG + (255,)); bg.alpha_composite(im)
            tiles.append(bg.convert('RGB'))
        w, h = tiles[0].size; f = Image.new('RGB', (2 * w, h + 34), BG); d = ImageDraw.Draw(f)
        f.paste(tiles[0], (0, 34)); f.paste(tiles[1], (w, 34)); d.text((10, 7), LABEL[mode] + f'  ({n[:3]}/120)', font=font, fill='white')
        frames.append(f)
    step = int(names[1][:3]) - int(names[0][:3]) if len(names) > 1 else 1
    gif = ROOT / f'mameluke_bow_{mode}.gif'
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=int(1000 * step / 30), loop=0)
    print(gif)
    ff = shutil.which('ffmpeg')
    if ff:
        tmp = ROOT / '_mp4' / mode; tmp.mkdir(parents=True, exist_ok=True)
        for k, f in enumerate(frames): f.save(tmp / f'{k:04d}.png')
        mp4 = ROOT / f'mameluke_bow_{mode}.mp4'
        subprocess.run([ff, '-y', '-loglevel', 'error', '-framerate', str(30 // step), '-i', str(tmp / '%04d.png'),
                        '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-pix_fmt', 'yuv420p', str(mp4)], check=True)
        print(mp4)

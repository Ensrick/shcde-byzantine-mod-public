"""Compose the R86 walk review: a real-time 2x2 GIF loop and decoded contact sheets (labels only)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageSequence
import json, hashlib, sys
OUT = Path(sys.argv[1]); probe = '--probe' in sys.argv; phases = '--phases' in sys.argv
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 13)
rep = json.loads((OUT / 'receipt.json').read_text())
rr = json.loads((OUT / ('render_probe.json' if probe else ('render_phases.json' if phases else 'render_receipt.json'))).read_text())
assert rr['candidate_sha256'] == rep['candidate_sha256']
FR = OUT / ('probe' if probe else ('phases' if phases else 'frames')); frames = rr['frames']; views = list(rr['views'])
tiles = []
for i, f in enumerate(frames):
    p = Image.new('RGB', (2 * 288, (1 if len(views) <= 2 else 2) * 400), (30, 32, 33)); d = ImageDraw.Draw(p)
    for j, v in enumerate(views):
        im = Image.open(FR / f'{v}_{i:03}.png').convert('RGB'); assert im.size == (384, 512)
        x, y = j % 2 * 288, j // 2 * 400; p.paste(im.resize((288, 384), Image.Resampling.LANCZOS), (x, y))
        d.text((x + 6, y + 385), f'{v} | f{round(f, 1)} | ' + (f'death phase {i + 1}/24' if phases else f'frame {i + 1}/{len(frames)}'), font=font, fill='white')
    tiles.append(p)
if probe:
    sheet = Image.new('RGB', (len(tiles) * 576, 800)); [sheet.paste(t, (k * 576, 0)) for k, t in enumerate(tiles)]
    sheet.save(OUT / 'probe_sheet.png'); print('probe sheet'); sys.exit(0)
palette = tiles[0].quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
q = [t.quantize(palette=palette, dither=Image.Dither.NONE) for t in tiles]
step = rr.get('step', 1)                                              # real time: 1000/30 ms per source frame
duration = [round((i + 1) * step * 1000 / 30 / 10) * 10 - round(i * step * 1000 / 30 / 10) * 10 for i in range(len(q))]
if phases:   # the healer carrier: arrow death 3 updates a phase (75 ms), melee states about 4 (100 ms); corpse held 1.5 s
    kind = json.loads((OUT / 'body_receipt.json').read_text()).get('kind', 'arrow')
    duration = [(80 if i % 2 == 0 else 70) if kind == 'arrow' else 100 for i in range(len(q))]; duration[-1] = 1500
gif = OUT / ('phases_review.gif' if phases else 'walk_review.gif'); q[0].save(gif, save_all=True, append_images=q[1:], duration=duration, loop=0, disposal=1, optimize=False)
with Image.open(gif) as im: decoded = [x.convert('RGB').copy() for x in ImageSequence.Iterator(im)]
assert len(decoded) == len(frames)
files = [gif]
for v_i, v in enumerate(views):
    sheet = Image.new('RGB', (8 * 192, -(-len(decoded) // 8) * 268), (25, 27, 28)); d = ImageDraw.Draw(sheet)
    for k, t in enumerate(decoded):
        x, y = v_i % 2 * 288, v_i // 2 * 400; crop = t.crop((x, y, x + 288, y + 384)).resize((192, 256))
        sheet.paste(crop, (k % 8 * 192, k // 8 * 268)); d.text((k % 8 * 192 + 3, k // 8 * 268 + 255), f'{v} f{frames[k]}', font=font, fill='white')
    dest = OUT / (f'phases_sheet_{v}.png' if phases else f'walk_sheet_{v}.png'); sheet.save(dest); files.append(dest)
(OUT / ('media_phases_receipt.json' if phases else 'media_receipt.json')).write_text(json.dumps({'candidate_sha256': rep['candidate_sha256'], 'frames': frames, 'durations_ms': duration,
    'agent_review': 'pending', 'files': {p.name: {'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size} for p in files},
    'method': 'Cycles frames, labelling and GIF quantization only. Real time: 24 frames over 0.8 s, the carrier walk cycle.'}, indent=1))
print('walk gif', gif.stat().st_size, 'bytes', len(frames), 'frames')

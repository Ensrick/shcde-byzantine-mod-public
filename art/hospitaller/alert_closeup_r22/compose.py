"""Exact native tint and full-rate RGB close-up frames, with useful stills."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[2]


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--raw', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    frames_dir = a.out / 'frames'
    frames_dir.mkdir()
    r = json.loads((a.raw / 'render.json').read_text())
    assert r['states'] == ['clothed'] and r['views'] == ['front', 'right']
    assert r['samples'] >= 64 and r['preview_fps'] == 24
    palette = ART / 'sentinel/review/team_palette_r64/native_palette.json'
    assert sha(palette) == 'b75f8ed4d0b9e99d7efbf002212c967abe9511d6e365487d647ff78fb7c55321'
    rgb = np.array(json.loads(palette.read_text())['colours'][1]['rgb'])
    w, h = r['dimensions']
    size = [w * 2, (h + 66 + 1) // 2 * 2]
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 21)
    checks, frames, stills = [], [], []
    for i, f in enumerate(r['frames']):
        canvas = Image.new('RGB', tuple(size), (36, 40, 42))
        draw = ImageDraw.Draw(canvas)
        draw.text((12, 6), f'Alert R21 close-up | unchanged motion | {(f-r["frames"][0])/r["fps"]:.2f}s', font=font, fill='#eceff0')
        for j, view in enumerate(r['views']):
            paths = [a.raw / f'{s}_clothed_{view}_{i:03d}.png' for s in ('neutral', 'mask')]
            neutral, mask = [np.array(Image.open(x).convert('RGBA')) for x in paths]
            assert neutral.shape == (h, w, 4)
            assert np.array_equal(neutral[:, :, 3], mask[:, :, 3]), 'Mask alpha drift'
            assert np.count_nonzero(neutral[:, :, 3]) > 10000, 'Blank close-up'
            amount = mask[:, :, :1] / 255
            neutral[:, :, :3] = np.rint(neutral[:, :, :3] * (1-amount+amount*rgb)).clip(0, 255).astype('uint8')
            panel = Image.new('RGBA', (w, h), (36, 40, 42, 255))
            panel.alpha_composite(Image.fromarray(neutral))
            canvas.paste(panel.convert('RGB'), (j*w, 66))
            draw.text((j*w+12, 36), 'front' if view == 'front' else 'sword-arm side', font=font, fill='#eceff0')
            checks.append(dict(frame=f, view=view, hashes={x.name: sha(x) for x in paths}))
        path = frames_dir / f'frame_{i:03d}.png'
        canvas.save(path)
        frames.append(canvas)
        if i in (0, 24, 48, 72, 96):
            still = a.out / f'Crusader_Alert_Closeup_R22_{i:03d}.png'
            canvas.save(still)
            stills.append(dict(path=str(still), sha256=sha(still)))
    for start in range(0, len(frames), 12):
        tw = 780
        th = round(frames[0].height * tw / frames[0].width)
        sheet = Image.new('RGB', (tw*3, th*4), (22, 25, 27))
        for j, frame in enumerate(frames[start:start+12]):
            sheet.paste(frame.resize((tw, th), Image.Resampling.LANCZOS), ((j%3)*tw, (j//3)*th))
        sheet.save(a.out / f'chronology_{start//12:02d}.jpg', quality=94)
    job = dict(frames=str(frames_dir), fps=r['preview_fps'], size=size,
               output=str(a.out / 'Crusader_Sword_Shield_Alert_Closeup_R22.mp4'))
    (a.out / 'encode_job.json').write_text(json.dumps([job], indent=2)+'\n')
    (a.out / 'composition.json').write_text(json.dumps(dict(
        candidate_sha256=r['candidate_sha256'], palette_sha256=sha(palette),
        rgb=list(rgb), frames=r['frames'], size=size, fps=r['preview_fps'],
        duration_seconds=len(frames)/r['preview_fps'], render_checks=checks,
        stills=stills, motion_changed=False, intentional_crop='Lower legs/hem; upper-body and held gear review.'
    ), indent=2)+'\n')
    print('COMPLETE NATIVE RGB CLOSE-UP', len(frames), size)


if __name__ == '__main__':
    main()

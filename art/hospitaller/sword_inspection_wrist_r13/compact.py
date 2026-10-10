"""Two-camera phone-sized loops from actual checked six-view GIF pixels."""
import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from record import sha


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--media', type=Path, required=True)
    p.add_argument('--publish', type=Path, required=True)
    a = p.parse_args()
    media = json.loads((a.media/'media.json').read_text())
    assert media['views'] == ['front', 'right', 'quarter', 'game', 'rear', 'left']
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 17)
    records = []
    for state in ('clothed', 'bare'):
        source = a.media/f'Crusader_Sword_Inspection_R13_{state}.gif'
        gif = Image.open(source)
        assert gif.size == (1080, 979) and gif.n_frames == 121
        palette = Image.new('P', (1, 1))
        palette.putpalette(gif.getpalette())
        frames, durations = [], []
        for i in range(gif.n_frames):
            gif.seek(i)
            raw = gif.convert('RGB')
            frame = Image.new('RGB', (720, 497), (243, 246, 247))
            draw = ImageDraw.Draw(frame)
            draw.text((10, 8), 'Game view | '+state, font=font, fill='#24343b')
            draw.text((370, 8), 'Right side | '+state, font=font, fill='#24343b')
            frame.paste(raw.crop((0, 521, 360, 953)), (0, 34))
            frame.paste(raw.crop((360, 64, 720, 496)), (360, 34))
            draw.text((10, 474), f'{sum(durations)/1000:.2f}s | inward wrist inspection R13',
                      font=font, fill='#24343b')
            frames.append(frame.quantize(palette=palette, dither=Image.Dither.NONE))
            durations.append(gif.info['duration'])
        path = a.media/f'Crusader_Sword_Inspection_R13_{state}_compact.gif'
        assert not path.exists()
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations,
                       loop=0, disposal=1, optimize=False)
        decoded = Image.open(path)
        assert decoded.n_frames == len(frames)
        actual_duration = 0
        for i, expected in enumerate(frames):
            decoded.seek(i)
            assert np.array_equal(np.array(decoded.convert('RGB')), np.array(expected.convert('RGB')))
            actual_duration += decoded.info['duration']
        assert actual_duration == sum(durations) == 8120 and path.stat().st_size < 5_000_000
        destination = a.publish/path.name
        assert not destination.exists()
        shutil.copy2(path, destination)
        assert sha(path) == sha(destination)
        records.append(dict(path=str(path), published=str(destination), sha256=sha(path),
            bytes=path.stat().st_size, source_sha256=sha(source), frames=121,
            duration_ms=actual_duration, decoded_pixels_verified=True, camera_crop_only=True))
    (a.media/'compact.json').write_text(json.dumps(records, indent=2)+'\n')
    print('COMPACT PAIRED LOOPS', json.dumps(records))


if __name__ == '__main__':
    main()

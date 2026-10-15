"""Compact chronological inspection of every native review frame in every view."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--media', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    record = json.loads(args.media.read_text())
    outputs = record['outputs']
    views = ('front', 'right', 'quarter', 'game', 'rear', 'left')
    frames = []
    for row in outputs:
        path = Path(row['path'])
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256']
        frames.append(Image.open(path).convert('RGB'))
    layout = record.get('layout', {})
    columns = layout.get('columns', len(views))
    width = layout.get('panel_width', frames[0].width // len(views))
    height = layout.get('panel_height', frames[0].height - 58)
    assert all(frame.size == frames[0].size for frame in frames)
    args.out.mkdir(parents=True, exist_ok=False)
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 16)
    sheets = []
    for view_index, view in enumerate(views):
        sheet = Image.new('RGB', (7 * width, math.ceil(len(frames) / 7) * (height + 24)), (36, 40, 42))
        draw = ImageDraw.Draw(sheet)
        for index, frame in enumerate(frames):
            x, y = (index % 7) * width, (index // 7) * (height + 24)
            source_x = (view_index % columns) * width
            source_y = 58 + (view_index // columns) * (height + layout.get('row_gap', 0))
            sheet.paste(frame.crop((source_x, source_y, source_x + width, source_y + height)), (x, y + 24))
            draw.text((x + 6, y + 2), f'{view} | {outputs[index]["source_phase"]:g}', font=font, fill='#eceff0')
        path = args.out / (view + '.png')
        sheet.save(path)
        sheets.append(dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(), frames=len(frames)))
    (args.out / 'sheets.json').write_text(json.dumps(dict(candidate_sha256=record['candidate_sha256'],
        source_media_sha256=hashlib.sha256(args.media.read_bytes()).hexdigest(), outputs=sheets), indent=2) + '\n')


if __name__ == '__main__':
    main()

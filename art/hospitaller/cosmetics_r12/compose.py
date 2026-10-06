"""Native RGB tint with invariant white/metal pixels, and review sheets."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tint(folder, palette):
    receipt = json.loads((folder / 'render_receipt.json').read_text())
    beauties = sorted(folder.glob('neutral_*.png'))
    assert len(beauties) == receipt['paired_jobs']
    output = folder / 'tinted'
    output.mkdir(exist_ok=True)
    checks = []
    for beauty_path in beauties:
        name = beauty_path.stem.removeprefix('neutral_')
        mask_path = folder / ('mask_' + name + '.png')
        beauty = np.array(Image.open(beauty_path).convert('RGBA'))
        mask = np.array(Image.open(mask_path).convert('RGBA'))
        assert beauty.shape == mask.shape
        assert np.array_equal(beauty[:, :, 3], mask[:, :, 3])
        coverage = mask[:, :, 0:1].astype(float) / 255
        for team in ('red', 'blue'):
            index = {'red': 1, 'blue': 2}[team]
            rgb = np.array(next(p['rgb'] for p in palette['colours'] if p['index'] == index))
            result = beauty.copy()
            expected = np.rint(beauty[:, :, :3] * (1 + coverage * (rgb - 1))).astype(np.uint8)
            result[:, :, :3] = expected
            assert np.array_equal(result[:, :, 3], beauty[:, :, 3])
            assert np.array_equal(result[:, :, :3][coverage[:, :, 0] == 0], beauty[:, :, :3][coverage[:, :, 0] == 0])
            path = output / (team + '_' + name + '.png')
            Image.fromarray(result).save(path)
            checks.append(dict(view=name, team=team, native_rgb=rgb.tolist(), formula_error=0,
                               alpha_error=0, zero_mask_rgb_error=0, paired_alpha_error=0,
                               team_pixels=int(((coverage[:, :, 0] > 0) & (beauty[:, :, 3] > 0)).sum()),
                               neutral_sha256=sha(beauty_path), mask_sha256=sha(mask_path), tinted_sha256=sha(path)))
    assert checks
    (folder / 'tint_checks.json').write_text(json.dumps({'shader': 'sourceRGB*(1-maskR+maskR*rendererTeamRGB)', 'checks': checks}, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('candidate', type=Path)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('palette', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('font', type=Path)
    parser.add_argument('--tint-only', action='store_true')
    args = parser.parse_args()
    palette = json.loads(args.palette.read_text())
    for folder in args.candidate.iterdir():
        if folder.is_dir() and list(folder.glob('neutral_*.png')):
            tint(folder, palette)
    if args.tint_only:
        return
    title = ImageFont.truetype(str(args.font), 30)
    font = ImageFont.truetype(str(args.font), 23)
    args.output.mkdir(parents=True, exist_ok=True)

    def sheet(filename, heading, rows, cell=(650, 500)):
        width, height = cell
        cols = len(rows[0])
        canvas = Image.new('RGBA', (cols * width, 65 + (height + 42) * len(rows)), (48, 52, 55, 255))
        draw = ImageDraw.Draw(canvas)
        draw.text((18, 13), heading, font=title, fill='white')
        for r, row in enumerate(rows):
            for c, (label, paths) in enumerate(row):
                x, y = c * width, 65 + r * (height + 42)
                for i, path in enumerate(paths):
                    image = Image.open(path).convert('RGBA')
                    size = (width // len(paths), height)
                    image.thumbnail(size, Image.Resampling.LANCZOS)
                    canvas.alpha_composite(image, (x + i * size[0] + (size[0] - image.width) // 2,
                                                  y + (height - image.height) // 2))
                draw.text((x + 16, y + height + 5), label, font=font, fill='white')
        path = args.output / filename
        assert not path.exists(), path
        canvas.convert('RGB').save(path)
        print(path, flush=True)

    patterns = [('white_on_team', 'White on team'), ('team_on_white', 'Team on white'), ('quartered', 'Quartered')]
    for team in ('red', 'blue'):
        rows = []
        for cross in ('hospitaller', 'templar', 'jerusalem'):
            row = []
            for pattern, label in patterns:
                paths = [args.candidate / 'riders/tinted' / (team + '_' + cross + '_' + pattern + '_rider.png'),
                         args.candidate / 'matrix/tinted' / (team + '_' + cross + '_' + pattern + '_side.png')]
                row.append((cross.title() + ' | ' + label, paths))
            rows.append(row)
        sheet('Crusader_Cross_Patterns_R12_' + team.title() + '.png',
              'Cross + pattern: nine independent choices | ' + team.title() + ' | proposed', rows)
    old = args.baseline
    matrix = args.candidate / 'matrix/tinted'
    sheet('Crusader_Red_Brightness_R12.png', 'Colored dye comparison | black source unchanged', [
        [('Original red | shared dye 0.26', [old / 'red-a/tinted/mounted_close.png', old / 'red-a/tinted/construction_left.png'])],
        [('Lighter red | shared dye 0.32', [matrix / 'red_hospitaller_white_on_team_mounted.png', matrix / 'red_hospitaller_white_on_team_side.png'])],
        [('Original black | unchanged', [old / 'black-a/tinted/mounted_close.png', old / 'black-a/tinted/construction_left.png'])],
    ], (1200, 470))
    details = args.candidate / 'details/tinted'
    sheet('Crusader_Shield_Shapes_R12.png', 'Shield shapes | unchanged hand pose | static review', [
        [(name, [details / ('red_' + shape + '_' + view + '.png')]) for shape, name in
         [('kite', 'Current kite'), ('heater', 'Heater'), ('cataphract_kite_no_boss', 'Cataphract kite | no boss')]]
        for view in ('shield_front', 'shield_back', 'mounted')
    ], (550, 550))
    sheet('Crusader_Fittings_R12.png', 'Metal finish + optional bridle ornaments | static review', [
        [(finish.title(), [details / ('red_' + finish + '_' + view + '.png')]) for view in ('helm', 'neck', 'mounted')]
        for finish in ('steel', 'gold')
    ], (550, 550))


if __name__ == '__main__':
    main()

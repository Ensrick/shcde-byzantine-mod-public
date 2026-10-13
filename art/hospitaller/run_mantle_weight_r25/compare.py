"""Matched native-material weight comparison, selecting identical source phases."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'alert_mantle_run_head_r23'))
from compose import ART, sha


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--after', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--after-label', default='R25 trial | mass 0.6')
    parser.add_argument('--title', default='Run mantle weight')
    parser.add_argument('--change', default='Mass only')
    args = parser.parse_args()
    old, new = [json.loads((folder / 'render.json').read_text())
                for folder in (args.before, args.after)]
    for field in ('dimensions', 'views', 'states', 'samples', 'ortho_scale',
                  'lighting', 'denoising', 'preview_fps'):
        assert old[field] == new[field], field
    assert old.get('unobstructed_shield_hidden', False) == new.get('unobstructed_shield_hidden', False)
    assert old['candidate_sha256'] == '45bc8a542cf0bd4342c97637c2a15127f0cc265e0a5dae0beb26e05e4067914c'
    assert new['states'] == ['clothed'] and not new['live_physics']
    palette = ART / 'sentinel/review/team_palette_r64/native_palette.json'
    assert sha(palette) == 'b75f8ed4d0b9e99d7efbf002212c967abe9511d6e365487d647ff78fb7c55321'
    rgb = np.array(json.loads(palette.read_text())['colours'][1]['rgb'])
    width, height = new['dimensions']
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 20)
    args.out.mkdir(parents=True, exist_ok=False)
    outputs = []
    for index, phase in enumerate(new['frames']):
        matches = [i for i, frame in enumerate(old['frames']) if abs(frame - phase) < 1e-6]
        assert len(matches) == 1, phase
        canvas = Image.new('RGB', (width * len(new['views']), 44 + 2 * (height + 30)), (36, 40, 42))
        draw = ImageDraw.Draw(canvas)
        title = f'{args.title} | source phase {phase:g} | identical pose, camera, light and native RGB'
        if new.get('unobstructed_shield_hidden'):
            title += ' | shield hidden for inspection only'
        draw.text((12, 10), title, font=font, fill='#eceff0')
        inputs = []
        for row, (folder, frame_index, label) in enumerate((
                (args.before, matches[0], 'Before R24 | mass 0.3'),
                (args.after, index, args.after_label))):
            for column, view in enumerate(new['views']):
                paths = [folder / f'{stage}_clothed_{view}_{frame_index:03d}.png'
                         for stage in ('neutral', 'mask')]
                neutral, mask = [np.array(Image.open(path).convert('RGBA')) for path in paths]
                assert neutral.shape == (height, width, 4)
                assert np.array_equal(neutral[:, :, 3], mask[:, :, 3])
                assert np.count_nonzero(neutral[:, :, 3]) > 1000
                amount = mask[:, :, :1] / 255
                neutral[:, :, :3] = np.rint(neutral[:, :, :3] * (1 - amount + amount * rgb)).clip(0, 255).astype('uint8')
                panel = Image.new('RGBA', (width, height), (36, 40, 42, 255))
                panel.alpha_composite(Image.fromarray(neutral))
                y = 44 + row * (height + 30)
                draw.text((column * width + 12, y + 4), label + ' | ' + view, font=font, fill='#eceff0')
                canvas.paste(panel.convert('RGB'), (column * width, y + 30))
                inputs.extend(dict(path=str(path), sha256=sha(path)) for path in paths)
        target = args.out / f'comparison_{index:03d}.png'
        canvas.save(target)
        outputs.append(dict(path=str(target), sha256=sha(target), source_phase=phase, inputs=inputs))
    report = dict(baseline_sha256=old['candidate_sha256'], candidate_sha256=new['candidate_sha256'],
                  comparison=args.change + '; fixed native material, mask, RGB, pose, cameras and lighting',
                  shield_hidden_diagnostic=new.get('unobstructed_shield_hidden', False), outputs=outputs)
    (args.out / 'comparison.json').write_text(json.dumps(report, indent=2) + '\n')
    print('R25 MATCHED WEIGHT COMPARISON', len(outputs), flush=True)


if __name__ == '__main__':
    main()

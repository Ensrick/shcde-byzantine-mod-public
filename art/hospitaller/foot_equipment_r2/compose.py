"""Publish a fitted-pose study and separate selected sword detail, using native team RGB."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_new_or_identical(image, path):
    encoded = io.BytesIO()
    image.save(encoded, format='PNG')
    data = encoded.getvalue()
    if path.exists():
        assert path.read_bytes() == data, 'Existing differing output is retained, never overwritten'
    else:
        path.write_bytes(data)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--sword', type=Path, required=True)
    p.add_argument('--palette', type=Path, required=True)
    p.add_argument('--downloads', type=Path, required=True)
    p.add_argument('--font', type=Path, required=True)
    p.add_argument('--fit-name', default='Crusader_Type_XIV_Shield_Fit_R2.png')
    args = p.parse_args()
    raw = args.root / 'still'
    render = json.loads((raw / 'render.json').read_text())
    fit = json.loads((args.root / 'fit.json').read_text())
    audit = json.loads((args.root / 'audit.json').read_text())
    assert audit['bounded_equipment_gate'] == 'PASS'
    assert fit['candidate_sha256'] == audit['candidate_sha256'] == render['candidate_sha256']
    rgb = np.array(json.loads(args.palette.read_text())['colours'][1]['rgb'])
    font = ImageFont.truetype(str(args.font), 20)
    small = ImageFont.truetype(str(args.font), 17)
    w, h = render['dimensions']
    sheet = Image.new('RGB', (w * 2, h * 2 + 115), '#f1f4f6')
    draw = ImageDraw.Draw(sheet)
    draw.text((14, 10), 'Type XIV + dark brown grip | shield fit R2', font=font, fill='#20252b')
    draw.text((14, 36), 'Equipment pose review; inherited clothing bake, not final motion approval.', font=small, fill='#404851')
    checks, files = [], []
    for i, view in enumerate(render['views']):
        neutral = np.array(Image.open(raw / f'neutral_{view}_270.png').convert('RGBA'))
        mask = np.array(Image.open(raw / f'mask_{view}_270.png').convert('RGBA'))
        assert np.array_equal(neutral[:, :, 3], mask[:, :, 3])
        coverage = mask[:, :, :1] / 255.
        tinted = neutral.copy()
        tinted[:, :, :3] = np.rint(neutral[:, :, :3] * (1 - coverage + coverage * rgb)).clip(0, 255).astype(np.uint8)
        y, x = np.where(tinted[:, :, 3] > 0)
        margin = int(min(x.min(), y.min(), w - 1 - x.max(), h - 1 - y.max()))
        assert len(x) > 1500 and margin >= 8, (view, margin)
        bg = Image.new('RGBA', (w, h), '#d6dee2')
        bg.alpha_composite(Image.fromarray(tinted))
        dx, dy = (i % 2) * w, 60 + (i // 2) * (h + 20)
        sheet.paste(bg.convert('RGB'), (dx, dy))
        draw.text((dx + 14, dy + h), view.replace('_', ' ').title(), font=small, fill='#20252b')
        checks.append(dict(view=view, alpha_pixels=len(x), margin=margin))
    output = args.downloads / args.fit_name
    save_new_or_identical(sheet, output)
    files.append(output)
    sword = Image.new('RGB', (824, 750), '#eef0f2')
    draw = ImageDraw.Draw(sword)
    draw.text((20, 14), 'Selected Type XIV | dark brown leather grip', font=font, fill='#20252b')
    for kind, x, y in [('full', 12, 55), ('hilt', 412, 240)]:
        im = Image.open(args.sword / f'A_{kind}.png').convert('RGBA')
        panel = Image.new('RGBA', im.size, '#b9c0c8')
        panel.alpha_composite(im)
        sword.paste(panel.convert('RGB'), (x, y))
    draw.text((422, 210), 'Grip & guard detail', font=small, fill='#404851')
    draw.text((422, 560), 'Model: leeeck, CC BY 4.0', font=small, fill='#404851')
    draw.text((422, 584), 'Original geometry; reversible grip tint.', font=small, fill='#404851')
    draw.text((422, 608), 'Display length is not final in-hand scale.', font=small, fill='#404851')
    output = args.downloads / 'Crusader_Type_XIV_Dark_Brown_Grip.png'
    save_new_or_identical(sword, output)
    files.append(output)
    report = dict(status='PROPOSED FIT; AUTHOR REVIEW PENDING', candidate_sha256=fit['candidate_sha256'],
                  native_team_rgb=rgb.tolist(), palette_sha256=sha(args.palette), checks=checks,
                  preview_phase=270, complete_motion_visual_review=False, inherited_frozen_garments=True,
                  source_sword_scene_sha256=fit['sword_source_sha256'],
                  files={f.name: dict(sha256=sha(f), bytes=f.stat().st_size) for f in files})
    (args.root / 'media.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report['files'], indent=2))


if __name__ == '__main__':
    main()

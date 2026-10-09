"""Matched before/after grasp and full-body native team review; original files retained."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def panel(file):
    im = Image.open(file).convert('RGBA')
    assert im.getchannel('A').getbbox(), file.name
    bg = Image.new('RGBA', im.size, '#d6dee2')
    bg.alpha_composite(im)
    return bg.convert('RGB')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--palette',type=Path,required=True)
    p.add_argument('--downloads',type=Path,required=True)
    p.add_argument('--font',type=Path,required=True)
    args = p.parse_args()
    fit = json.loads((args.root / 'fit.json').read_text())
    audit = json.loads((args.root / 'audit.json').read_text())
    assert audit['bounded_hand_metal_gate'] == 'PASS'
    assert fit['candidate_sha256'] == audit['candidate_sha256']
    font = ImageFont.truetype(str(args.font),22)
    small = ImageFont.truetype(str(args.font),17)
    page = Image.new('RGB',(1040,1455),'#f1f4f6')
    draw = ImageDraw.Draw(page)
    draw.text((16,12),'Type XIV: Guard Clearance With The Original Fist',font=font,fill='#20252b')
    draw.text((16,42),'Blade shape and hand pose unchanged; usable handle length adjusted.',font=small,fill='#404851')
    draw.text((16,68),'Diagnostic views: cloak, mantle and shield hidden only in these renders.',font=small,fill='#404851')
    for row,view in enumerate(('right','front','oblique')):
        for col,(folder,label) in enumerate([('before_detail','Before: rejected R2'),('after_detail','After: proposed R3')]):
            raw = args.root / folder
            receipt = json.loads((raw / 'render.json').read_text())
            assert receipt['source_sha256'] == (fit['baseline_sha256'] if col == 0 else fit['candidate_sha256'])
            x,y = col*520,110+row*447
            page.paste(panel(raw / f'{view}.png'),(x,y))
            draw.text((x+12,y-21),f'{label} / {view}',font=small,fill='#20252b')
    file = args.downloads / 'Crusader_Type_XIV_Grip_R3_Before_After.png'
    assert not file.exists()
    page.save(file)
    files = [file]
    rgb = np.array(json.loads(args.palette.read_text())['colours'][1]['rgb'])
    sheet = Image.new('RGB',(880,1235),'#f1f4f6')
    draw = ImageDraw.Draw(sheet)
    draw.text((14,12),'Type XIV R3 | full equipment pose review',font=font,fill='#20252b')
    draw.text((14,39),'Existing shield and inherited cloth are not accepted or newly baked.',font=small,fill='#404851')
    checks = []
    for i,view in enumerate(('front_left','right','back_left','left')):
        raw = args.root / 'still'
        receipt = json.loads((raw / 'render.json').read_text())
        assert receipt['candidate_sha256'] == fit['candidate_sha256']
        im = np.array(Image.open(raw / f'neutral_{view}_270.png').convert('RGBA'))
        mask = np.array(Image.open(raw / f'mask_{view}_270.png').convert('RGBA'))
        assert np.array_equal(im[:,:,3],mask[:,:,3])
        coverage = mask[:,:,:1] / 255.
        im[:,:,:3] = np.rint(im[:,:,:3]*(1-coverage+coverage*rgb)).clip(0,255).astype(np.uint8)
        y,x = np.where(im[:,:,3] > 0)
        assert len(x) > 1500 and min(x.min(),y.min(),439-x.max(),559-y.max()) >= 8
        checks.append(dict(view=view,alpha_pixels=len(x),mask_alpha_exact=True))
        tile = Image.new('RGBA',(440,560),'#d6dee2')
        tile.alpha_composite(Image.fromarray(im))
        px,py = (i%2)*440,60+(i//2)*580
        sheet.paste(tile.convert('RGB'),(px,py))
        draw.text((px+14,py+560),view.replace('_',' ').title(),font=small,fill='#20252b')
    file = args.downloads / 'Crusader_Type_XIV_Grip_R3_All_Angles.png'
    assert not file.exists()
    sheet.save(file)
    files.append(file)
    report = dict(candidate_sha256=fit['candidate_sha256'],complete_action_visual_review=False,
                  preview_phase=270,views=['right','front','oblique'],native_team_rgb=rgb.tolist(),
                  native_palette_sha256=sha(args.palette),body_checks=checks,
                  files={f.name:dict(sha256=sha(f),bytes=f.stat().st_size) for f in files},
                  author_status='PENDING; shield choice/cloth/complete action review unresolved')
    (args.root/'media.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['files'],indent=2))


if __name__ == '__main__':
    main()

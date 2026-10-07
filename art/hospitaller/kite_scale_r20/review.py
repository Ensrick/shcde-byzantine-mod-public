"""Warm all three current-look shields and make matched, genuine render proofs."""
import argparse
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'shield_pennant_r18'))
from common import SHIELDS, VIEWS, sha
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def main(args):
    args.out.mkdir(parents=True, exist_ok=False)
    font, small = ImageFont.truetype(args.font, 20), ImageFont.truetype(args.font, 15)

    def api(url, path, value=None):
        request = Request(url + path, data=json.dumps(value).encode() if value else None,
                          headers={'Content-Type': 'application/json'})
        with urlopen(request, timeout=90) as response:
            return json.load(response)

    selection = dict(cross='templar', pattern='team_on_white', coat='Bay', finish='gold', ornaments=True)
    jobs = {}
    for stage, url in (('before', args.before_url), ('after', args.after_url)):
        for shape in SHIELDS:
            look = dict(selection, shield=shape)
            jobs[stage, shape] = dict(selection=look, job=api(url, '/render', look)['job'])
    for (stage, shape), item in jobs.items():
        url = args.before_url if stage == 'before' else args.after_url
        deadline = time.monotonic() + 900
        while True:
            result = api(url, '/status/' + item['job'])
            if result['state'] == 'failed':
                raise RuntimeError(result)
            if result['state'] == 'ready':
                item['receipt'] = result
                print('Ready', stage, shape, flush=True)
                break
            if time.monotonic() > deadline:
                raise TimeoutError(item)
            time.sleep(3)

    def path(stage, shape, team, view):
        root = args.before_public if stage == 'before' else args.after_public
        return root / jobs[stage, shape]['receipt']['urls'][str(team)][VIEWS.index(view)].lstrip('/')

    def panel(stage, shape, team, view, size):
        image = Image.open(path(stage, shape, team, view)).convert('RGBA')
        if size != 512:
            image = image.resize((size, size), Image.Resampling.LANCZOS)
        background = Image.new('RGBA', (size, size), (215, 223, 228, 255))
        background.alpha_composite(image)
        return background.convert('RGB')

    def sheet(name, title, cells, columns, size=360):
        rows = (len(cells) + columns - 1) // columns
        gap, caption, top = 12, 48, 60
        canvas = Image.new('RGB', (columns*(size+gap)+gap, rows*(size+caption+gap)+top), (244, 246, 247))
        draw = ImageDraw.Draw(canvas)
        draw.text((16, 16), title, font=font, fill=(28, 37, 42))
        for i, (stage, shape, team, view, label) in enumerate(cells):
            x, y = gap+(i % columns)*(size+gap), top+(i // columns)*(size+caption+gap)
            canvas.paste(panel(stage, shape, team, view, size), (x, y))
            draw.text((x+6, y+size+7), label, font=small, fill=(38, 50, 56))
        canvas.save(args.out / name)

    names = dict(heater='Heater unchanged', kite='Kite +15%', cataphract_kite_no_boss='Triangular kite +15%')
    short = dict(kite='Kite', cataphract_kite_no_boss='Triangular kite')
    sheet('Crusader_Kite_Before_After_R20.png', 'R20 | Both Kite Shields +15% / Fixed Hand And Arm',
        [(stage, shape, 1, view, short[shape]+' / '+('R18' if stage == 'before' else 'R20 +15%')+'\n'+view.replace('_', ' '))
         for view in ('front_left', 'left') for shape in SHIELDS[1:] for stage in ('before', 'after')], 4)
    sheet('Crusader_Three_Shields_R20.png', 'R20 | Heater Unchanged / Both Kites Enlarged',
        [('after', shape, 1, view, names[shape]+' / '+view.replace('_', ' '))
         for view in ('front_left', 'left') for shape in SHIELDS], 3)
    sheet('Crusader_Kite_All_Angles_R20.png', 'R20 | Kite +15% / Eight Fixed Views',
        [('after', 'kite', 1, v, v.replace('_', ' ').title()) for v in VIEWS], 4)
    sheet('Crusader_Triangular_Kite_All_Angles_R20.png', 'R20 | Triangular Kite +15% / Eight Fixed Views',
        [('after', 'cataphract_kite_no_boss', 1, v, v.replace('_', ' ').title()) for v in VIEWS], 4)
    sheet('Crusader_Kite_Red_Blue_R20.png', 'R20 | Native Red And Blue / Both Enlarged Kites',
        [('after', shape, team, 'front_left', names[shape]+(' / Red' if team == 1 else ' / Blue'))
         for shape in SHIELDS[1:] for team in (1, 2)], 4)
    sheet('Crusader_Kite_Reduced_Review_R20.png', 'R20 | 128 px Review Reduction (Not Final Sprite Size)',
        [(stage, shape, 1, 'front_left', short[shape]+'\n'+('R18' if stage == 'before' else 'R20 +15%'))
         for shape in SHIELDS[1:] for stage in ('before', 'after')], 4, 128)
    # Quantify the protected heater from actual PNGs, not just mesh names.
    heater = []
    for team in range(9):
        for view in VIEWS:
            a, b = [np.array(Image.open(path(stage, 'heater', team, view)).convert('RGBA')) for stage in ('before', 'after')]
            assert np.array_equal(a[:, :, 3], b[:, :, 3]), (team, view, 'heater silhouette changed')
            delta = np.abs(a.astype(int)-b.astype(int))
            assert delta.max() <= 1, (team, view, 'protected heater shading changed beyond 1 code value')
            heater.append(dict(team=team, view=view, maximum_rgba_delta=int(delta.max()), identical=bool(np.array_equal(a, b))))
    media = [dict(name=p.name, sha256=sha(p), bytes=p.stat().st_size) for p in args.out.glob('*.png')]
    receipt = dict(state='PROPOSED', renderer='cycles-atlas', real_after_looks=3, views_per_look=8,
        teams_per_look=9, heater_pixel_comparison=heater, media=media,
        jobs=[dict(stage=stage, shape=shape, **item) for (stage, shape), item in jobs.items()])
    (args.out / 'review_receipt.json').write_text(json.dumps(receipt, indent=2))
    if args.downloads:
        import shutil
        for item in media:
            shutil.copy2(args.out / item['name'], args.downloads / item['name'])
            assert sha(args.downloads / item['name']) == item['sha256']
    print(json.dumps(dict(media=media, heater_identical_images=sum(i['identical'] for i in heater))), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--before-url', required=True)
    parser.add_argument('--after-url', required=True)
    parser.add_argument('--before-public', required=True, type=Path)
    parser.add_argument('--after-public', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--font', required=True)
    parser.add_argument('--downloads', type=Path)
    main(parser.parse_args())

"""Show every delivered appearance from its actual packed combat atlas."""
from pathlib import Path
import csv, hashlib, json, sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
HOP = HERE.parent
sys.path.insert(0, str(HOP / 'review/tools'))
from atlas_gif import tinted, TEAMS, GROUND_BG

frozen = json.loads((HERE / 'inputs.json').read_text())
sheet = Image.new('RGB', (640, len(frozen['patterns']) * 220), GROUND_BG)
draw = ImageDraw.Draw(sheet)
proof = []
slot = (32 * 8) + 2  # level aim, low-double guard entry, facing2
for row, pattern in enumerate(frozen['patterns']):
    for column, beard in enumerate(frozen['beards']):
        key = f'{pattern}_{beard}'
        track = HERE / 'out/staged/units/Hoplite/variants' / key / 'body_pikeman_combat'
        rows = {int(r['slot']): r for r in csv.DictReader((track / 'frames.tsv').open(), delimiter='\t')}
        r = rows[slot]
        page = int(r['page'])
        with Image.open(track / f'page{page}.png') as atlas, Image.open(track / f'page{page}_m.png') as mask:
            x, y, w, h = (int(r[n]) for n in ('x', 'y', 'w', 'h'))
            box = (x, atlas.height-y-h, x+w, atlas.height-y)
            colour = 'red' if column == 0 else 'blue'
            tile = tinted(atlas.crop(box), mask.crop(box), TEAMS[colour])
        tile = tile.resize((round(tile.width*1.35), round(tile.height*1.35)), Image.Resampling.LANCZOS)
        x = column*320+160-round(tile.width*float(r['pivot_x']))
        y = row*220+180-round(tile.height*(1-float(r['pivot_y'])))
        assert column*320 <= x and row*220+30 <= y
        assert x+tile.width <= (column+1)*320 and y+tile.height <= (row+1)*220
        sheet.paste(tile, (x, y))
        draw.text((column*320+12, row*220+10), f'{pattern} | {beard} | {colour}', fill=(240,240,240))
        proof.append({'appearance': key, 'slot': slot, 'team': colour,
                      'frames_tsv_sha256': hashlib.sha256((track / 'frames.tsv').read_bytes()).hexdigest()})
out = HOP / 'review/combat_game_ready_r6_2026-10-03'
sheet.save(out / 'all_appearances_packed.png')
(out / 'appearance_proof.json').write_text(json.dumps({'source': 'Delivered combat atlases',
    'display_scale': 'packed .9 scale enlarged1.5x for inspection',
    'appearances': proof, 'live_game_observed': False}, indent=2)+'\n')
print('All fourteen packed appearances sampled with team tint and fixed ground pivots')

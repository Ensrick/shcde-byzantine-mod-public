"""Read-only Sentinel death evidence and installed atlas inspection."""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(out):
    out.mkdir(parents=True, exist_ok=True)
    evidence = out / 'failed_install'
    evidence.mkdir(exist_ok=True)
    files = [GAME / 'BepInEx/LogOutput.log',
             GAME / 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll',
             GAME / 'BepInEx/plugins/ByzantineUnits/info.json']
    bank = GAME / 'BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer'
    files += list(bank.glob('*'))
    receipt = {'collected_utc': datetime.now(timezone.utc).isoformat(),
               'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
               'report': "Somehow the Sentinel in-game dying to arrow doesn't seem to have an arrow in him on death, possibly missing blood too.",
               'files': {}, 'session_boundary': 'Existing log; no game launch or input by this collector.'}
    for source in files:
        if not source.is_file():
            receipt['files'][str(source.relative_to(GAME))] = {'missing': True}
            continue
        key = source.relative_to(GAME).as_posix()
        target = evidence / key
        target.parent.mkdir(parents=True, exist_ok=True)
        before = sha(source)
        if target.exists():
            assert sha(target) == before, ('Preserved evidence differs; use a new output', key)
        else:
            shutil.copy2(source, target)
        after = sha(source)
        receipt['files'][key] = {'before_sha256': before, 'after_sha256': after,
                               'copy_sha256': sha(target), 'changed_during_capture': before != after,
                               'bytes': target.stat().st_size}
        assert before == after == sha(target), ('Collection changed', key)
    (out / 'capture.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print('Preserved', len(receipt['files']), 'installed files and session log')


def sheet(out):
    bank = out / 'failed_install/BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer'
    manifest = json.loads((bank / 'manifest.json').read_bytes())
    with (bank / 'frames.tsv').open(newline='', encoding='utf-8') as f:
        records = {(int(r['slot']), int(r['alt'])): r for r in csv.DictReader(f, delimiter='\t')}
    pages = {}
    canvas = Image.new('RGB', (8 * 190, 6 * 205), '#53616b')
    draw = ImageDraw.Draw(canvas)
    for row, (start, phase, label) in enumerate([(1176, 0, 'arrow phase 1'), (1176, 12, 'arrow phase 13'),
                                              (1176, 23, 'arrow corpse'), (1368, 23, 'melee corpse'),
                                              (1560, 0, 'other death phase 1'), (1560, 23, 'other corpse')]):
        for facing in range(8):
            rec = records[(start + 8 * phase + facing, 0)]
            page = int(rec['page'])
            if page not in pages:
                pages[page] = Image.open(bank / manifest['pages'][page]['name']).convert('RGBA')
            x, y, w, h = (int(rec[k]) for k in ('x', 'y', 'w', 'h'))
            # TSV uses texture bottom-left; PNG is top-left.
            top = pages[page].height - y - h
            crop = pages[page].crop((x, top, x + w, top + h))
            crop.save(out / f'{start}_{phase + 1:02}_{facing}.png')
            crop = crop.resize((w * 2, h * 2), Image.Resampling.NEAREST)
            px = facing * 190 + (190 - crop.width) // 2
            py = row * 205 + 25 + (175 - crop.height) // 2
            canvas.paste(crop, (px, py), crop)
            draw.text((facing * 190 + 4, row * 205 + 4), f'{label} f{facing}', fill='white')
    canvas.save(out / 'installed_deaths.png')
    print('Rendered installed death crops:', out / 'installed_deaths.png')
    canvas = Image.new('RGB', (8 * 190, 7 * 155), '#53616b')
    draw = ImageDraw.Draw(canvas)
    for pattern in range(7):
        for facing in range(8):
            rec = records[(1360 + pattern * 2048 + facing, 0)]
            page = int(rec['page'])
            if page not in pages:
                pages[page] = Image.open(bank / manifest['pages'][page]['name']).convert('RGBA')
            x, y, w, h = (int(rec[k]) for k in ('x', 'y', 'w', 'h'))
            top = pages[page].height - y - h
            crop = pages[page].crop((x, top, x + w, top + h))
            crop = crop.resize((w * 2, h * 2), Image.Resampling.NEAREST)
            px = facing * 190 + (190 - crop.width) // 2
            py = pattern * 155 + 20 + (130 - crop.height) // 2
            canvas.paste(crop, (px, py), crop)
            draw.text((facing * 190 + 4, pattern * 155 + 4), f'arrow corpse bank{pattern} f{facing}', fill='white')
    canvas.save(out / 'installed_arrow_all_banks.png')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--capture', action='store_true')
    args = p.parse_args()
    if args.capture:
        capture(args.out)
    sheet(args.out)


if __name__ == '__main__':
    main()

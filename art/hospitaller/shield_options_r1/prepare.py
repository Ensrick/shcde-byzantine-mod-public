"""Read-only Downloads intake into a new private review directory."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'sword_options_r1'))
from extract import unpack


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--downloads', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--sevenzip', type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    for key, filename in [('K', 'kite-shield.zip'), ('T', 'medieval-mace-shield-and-helmet.zip')]:
        file = args.downloads / filename
        unpack(file, args.out / key)
        rows.append(dict(id=key, file=filename, sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
    heater = args.downloads / 'Medieval+shields.blend'
    (args.out / 'H').mkdir()
    shutil.copy2(heater, args.out / 'H' / heater.name)
    texture = args.downloads / 'textures.rar'
    texture_out = args.out / 'H' / 'textures'
    texture_out.mkdir()
    listing = subprocess.run([str(args.sevenzip), 'l', '-slt', str(texture)],
                             text=True, capture_output=True, check=True).stdout.partition('----------')[2]
    for line in listing.splitlines():
        if line.startswith('Path = '):
            assert (texture_out / line[7:]).resolve().is_relative_to(texture_out.resolve()), line
    subprocess.run([str(args.sevenzip), 'x', str(texture), '-o' + str(texture_out), '-y', '-bso0', '-bsp0'], check=True)
    rows.append(dict(id='H', file=heater.name, sha256=hashlib.sha256(heater.read_bytes()).hexdigest(),
                     textures=texture.name, texture_sha256=hashlib.sha256(texture.read_bytes()).hexdigest(),
                     provenance='User Downloads; source page/creator/license not yet confirmed. Local review only.'))
    for row in rows:
        row['files'] = [str(f.relative_to(args.out / row['id'])).replace('\\', '/')
                        for f in sorted((args.out / row['id']).rglob('*')) if f.is_file()]
    (args.out / 'inventory.json').write_text(json.dumps(rows, indent=2) + '\n')
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()

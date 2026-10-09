"""Read-only source intake into fresh private evaluation directories."""
import argparse
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('shield_safe_zip', HERE.parent / 'sword_options_r1/extract.py')
zip_helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(zip_helper)

ARCHIVES = {
    'N1': 'templar-shield.zip',
    'N2': 'medieval-shield.zip',
    'B': 'Blend.zip',
    'V2': 'Archives/_3D Asset Packs/viking-shield.zip',
    'S': 'seljuk-shield-eagle-re-export.zip',
    'C': 'crussader-knights.zip',
    'V1': 'VikingShield_Textures_1k.rar',
    'V3': 'Viking.rar',
    'P': 'PBR_Textures_kite.zip',
    'H': 'textures.rar',
    'G': 'medieval-guard.zip',
    'A': '196488-armor-for-man-and-horse.zip',
}


def rar_extract(source, out, sevenzip):
    listing = subprocess.run([str(sevenzip), 'l', '-slt', '-sccUTF-8', str(source)],
                             text=True, encoding='utf-8', capture_output=True, check=True).stdout
    section = listing.split('----------', 1)[1]
    for line in section.splitlines():
        if line.startswith('Path = '):
            member = line[7:]
            dest = (out / member).resolve()
            if not dest.is_relative_to(out.resolve()):
                raise ValueError(f'Unsafe archive member: {member}')
    out.mkdir(parents=True, exist_ok=False)
    subprocess.run([str(sevenzip), 'x', str(source), f'-o{out}', '-y', '-bso0', '-bsp0', '-sccUTF-8'],
                   text=True, encoding='utf-8', capture_output=True, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--downloads', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--sevenzip', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    records = []
    for key, name in ARCHIVES.items():
        source = args.downloads / name
        target = args.out / key
        if source.suffix.lower() == '.zip':
            zip_helper.unpack(source, target)
        else:
            rar_extract(source, target, args.sevenzip)
        for nested in list(target.rglob('*.rar')):
            rar_extract(nested, nested.with_name(nested.name + '_unpacked'), args.sevenzip)
        records.append(dict(id=key, source=name, sha256=hashlib.file_digest(source.open('rb'), 'sha256').hexdigest(),
                            files=[str(p.relative_to(target)).replace('\\', '/') for p in target.rglob('*') if p.is_file()]))
        print('INTAKE', key, name, flush=True)
    (args.out / 'intake.json').write_text(json.dumps(records, indent=2) + '\n')


if __name__ == '__main__':
    main()

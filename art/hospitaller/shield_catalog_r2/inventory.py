"""Inventory Downloads model files and archive entries; never extract or modify sources."""
import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

FORMATS = {'.fbx','.obj','.blend','.glb','.gltf','.dae','.stl','.3ds','.max'}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--downloads',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--sevenzip',type=Path,required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    records = []
    for file in sorted(args.downloads.rglob('*')):
        if not file.is_file():
            continue
        relative = str(file.relative_to(args.downloads)).replace('\\','/')
        if file.suffix.lower() in FORMATS:
            records.append(dict(file=relative,kind='direct',bytes=file.stat().st_size,
                                sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
        elif file.suffix.lower() == '.zip':
            with zipfile.ZipFile(file) as archive:
                models = [info.filename for info in archive.infolist()
                          if not info.is_dir() and Path(info.filename).suffix.lower() in FORMATS]
                nested = [info.filename for info in archive.infolist() if info.filename.lower().endswith(('.zip','.rar'))]
                shields = [info.filename for info in archive.infolist() if 'shield' in info.filename.lower()]
            if models or shields or nested:
                records.append(dict(file=relative,kind='zip',bytes=file.stat().st_size,
                                    models=models,shield_named_entries=shields,nested=nested))
        elif file.suffix.lower() in ('.rar','.7z'):
            r = subprocess.run([str(args.sevenzip),'l','-slt','-sccUTF-8',str(file)],
                               capture_output=True,text=True,encoding='utf-8',check=True)
            listing = r.stdout.partition('----------')[2]
            paths = [line[7:] for line in listing.splitlines() if line.startswith('Path = ')]
            models = [path for path in paths if Path(path).suffix.lower() in FORMATS]
            shields = [path for path in paths if 'shield' in path.lower()]
            if models or shields:
                records.append(dict(file=relative,kind='rar',bytes=file.stat().st_size,
                                    models=models,shield_named_entries=shields))
    (args.out/'download_inventory.json').write_text(json.dumps(records,indent=2)+'\n')
    for r in records:
        if r['kind'] == 'direct':
            print('DIRECT',r['file'])
        else:
            print(r['kind'].upper(),r['file'],'models',len(r['models']),
                  'shield entries',len(r.get('shield_named_entries',[])),'nested',r.get('nested',[]))
            for model in r['models'][:15]:
                print('   ',model)


if __name__ == '__main__':
    main()

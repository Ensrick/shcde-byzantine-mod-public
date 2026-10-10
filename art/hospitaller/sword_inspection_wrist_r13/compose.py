"""Reuse the checked paired compositor, publish distinct immutable R13 media."""
import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path

PREVIOUS = Path(__file__).resolve().parent.parent / 'sword_inspection_idle_r12'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--raw', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--publish', type=Path)
    a = p.parse_args()
    spec = importlib.util.spec_from_file_location('r13_paired_compositor', PREVIOUS/'compose_idle.py')
    previous = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(previous)
    sys.argv = [str(PREVIOUS/'compose_idle.py'), '--raw', str(a.raw), '--out', str(a.out)]
    previous.main()
    for path in list(a.out.iterdir()):
        if 'R12' in path.name:
            destination = path.with_name(path.name.replace('R12', 'R13'))
            assert not destination.exists()
            path.rename(destination)
    report = json.loads((a.out/'media.json').read_text())
    for record in report['files']:
        record['path'] = record['path'].replace('R12', 'R13')
        assert previous.sha(record['path']) == record['sha256']
        if a.publish:
            destination = a.publish/Path(record['path']).name
            assert not destination.exists(), 'Refuse existing publication'
            shutil.copy2(record['path'], destination)
            assert previous.sha(destination) == record['sha256']
            record['published'] = str(destination)
    report['revision'] = 'R13 inward blade-face inspection'
    (a.out/'media.json').write_text(json.dumps(report, indent=2)+'\n')
    print('R13 MEDIA READY', json.dumps(report['files']), flush=True)


if __name__ == '__main__':
    main()

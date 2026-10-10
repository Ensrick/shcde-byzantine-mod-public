"""Remove inherited inspection-only fields from the separate quiet-idle receipt."""
import argparse
import json
import shutil
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('receipt',type=Path)
    a = p.parse_args()
    previous = a.receipt.with_name('build_inherited_metadata.json')
    assert not previous.exists()
    r = json.loads(a.receipt.read_text())
    assert r['action'] == 'Foot R14 | quiet slow look around and return'
    shutil.copy2(a.receipt,previous)
    for field in ('gaze_samples','inward_roll','inward_roll_samples','gaze_method'):
        r.pop(field,None)
    r['gaze_scope'] = 'Look-around idle, not a blade-target gaze test.'
    r['metadata_cleanup'] = 'Inherited R13 inspection fields removed; candidate bytes/motion unchanged, original receipt retained.'
    a.receipt.write_text(json.dumps(r,indent=2)+'\n')


if __name__ == '__main__':
    main()

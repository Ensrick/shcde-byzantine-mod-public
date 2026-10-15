"""Structural promotion regressions on the explicitly synthetic lifecycle bank."""
import argparse
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contract


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('fixture', type=Path)
    parser.add_argument('out', type=Path)
    a = parser.parse_args()
    root = a.fixture.resolve()
    manifest_path = root / 'variants.json'
    original = manifest_path.read_bytes()
    assert json.loads(original)['synthetic_fixture'], 'This test mutates synthetic files only'
    checks = []
    result = contract.verify_complete(root, '0.1.3')
    checks.append('complete377-entry synthetic structure accepted')
    def refuse(label, operation):
        try:
            operation()
        except (AssertionError, FileNotFoundError, KeyError):
            checks.append(label)
        else:
            raise AssertionError('Bad package accepted: ' + label)
    refuse('base-only runtime0.1.2 refused', lambda: contract.verify_complete(root, '0.1.2'))
    for label, mutate in [
        ('missing horse layer refused', lambda m: m['layers'].pop(1)),
        ('duplicate shield layer refused', lambda m: m['layers'].append(m['layers'][-1])),
        ('missing approved shield key refused', lambda m: m['shields'].pop()),
        ('unchanged appearance placeholder refused', lambda m: m['layers'][1].update(changed_rgb_pixels=0)),
        ('outside/cross-unit path refused', lambda m: m['layers'][1].update(directory='../cataphract')),
        ('incomplete export refused', lambda m: m.update(complete=False))]:
        data = json.loads(original)
        mutate(data)
        try:
            manifest_path.write_text(json.dumps(data))
            refuse(label, lambda: contract.verify_complete(root, '0.1.3'))
        finally:
            manifest_path.write_bytes(original)
    row = json.loads(original)['layers'][1]
    for label, name, mutate in [('changed pivots refused', 'frames.tsv', lambda b: b.replace(b'0.5', b'0.6', 1)),
                               ('changed color page refused', 'page0.png', lambda b: b + b'changed'),
                               ('changed mask refused', 'page0_m.png', lambda b: b + b'changed')]:
        p = root / row['directory'] / name
        old = p.read_bytes()
        try:
            p.write_bytes(mutate(old))
            refuse(label, lambda: contract.verify_complete(root, '0.1.3'))
        finally:
            p.write_bytes(old)
    p = root / row['directory'] / 'page0_m.png'
    old = p.read_bytes()
    try:
        p.unlink()
        refuse('missing mask page refused', lambda: contract.verify_complete(root, '0.1.3'))
    finally:
        p.write_bytes(old)
    p = root / 'variant-catalog.tsv'
    old = p.read_bytes()
    try:
        p.write_bytes(old.replace(b'Black', b'Bay', 1))
        refuse('runtime/manifest selector divergence refused', lambda: contract.verify_complete(root, '0.1.3'))
    finally:
        p.write_bytes(old)
    contract.verify_complete(root, '0.1.3')
    record = dict(checks=checks, count=len(checks), synthetic_fixture=True, actual_export_or_pixels_proven=False, complete_structure=result, installed=False)
    a.out.write_text(json.dumps(record, indent=2) + '\n')
    print('PASS', len(checks), 'promotion checks; SYNTHETIC structural fixture, not native art proof')


if __name__ == '__main__':
    main()

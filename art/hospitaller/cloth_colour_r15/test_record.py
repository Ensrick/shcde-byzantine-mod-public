"""Reject omitted saved-material protections using the actual production receipts."""
import argparse
import copy
import json
from pathlib import Path

import record


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    records = dict(quiet=record.load(a.root/'quiet_b/material.json'),
        inspection=record.load(a.root/'inspection_b/material.json'),
        render=record.load(a.root/'views_b/render.json'), media=record.load(a.root/'media_b/media.json'))
    record.validate(records)
    cases = [('missing original shader protection', lambda r: r['quiet'].update(
        white_cross_native_mask_original_materials_preserved=False)),
        ('empty original material coverage', lambda r: r['inspection']['preserved_counts'].update(materials=0)),
        ('wrong rendered candidate', lambda r: r['render'].update(source_sha256='0'*64)),
        ('mask drift', lambda r: r['media'].update(mask_alpha_exact=False))]
    rejected = []
    for name, corrupt in cases:
        candidate = copy.deepcopy(records)
        corrupt(candidate)
        try:
            record.validate(candidate)
        except AssertionError:
            print('REJECTED', name)
            rejected.append(name)
        else:
            raise AssertionError('Failed to reject '+name)
    a.out.write_text(json.dumps(dict(actual_receipts_passed=True, rejected=rejected), indent=2)+'\n')
    print('ACTUAL RECEIPT AND FOUR NEGATIVE TESTS PASSED')


if __name__ == '__main__':
    main()

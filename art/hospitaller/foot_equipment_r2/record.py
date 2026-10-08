"""Store path-free source, audit and media receipts for the selected equipment trial."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(root, name):
    return json.loads((root / name).read_text())


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--downloads', type=Path, required=True)
    args = p.parse_args()
    fit, audit, media = [read(args.root, n + '.json') for n in ('fit', 'audit', 'media')]
    assert audit['bounded_equipment_gate'] == 'PASS'
    assert fit['candidate_sha256'] == audit['candidate_sha256'] == media['candidate_sha256']
    render, grips = read(args.root, 'still/render.json'), read(args.root, 'grips/render.json')
    assert render['candidate_sha256'] == grips['candidate_sha256'] == fit['candidate_sha256']
    assert render['frames'] == grips['frames'] == [270]
    assert len(render['views']) == len(grips['views']) == 4
    assert not render['persistent_data'] and not grips['persistent_data']
    for name, meta in media['files'].items():
        assert hashlib.sha256((args.downloads / name).read_bytes()).hexdigest() == meta['sha256']
    result = dict(status='PROPOSED EQUIPMENT FIT; author review and complete motion/fresh cloth pending',
                  private_trial='hospitaller-foot-equipment-r2/d', fit=fit, audit=audit, media=media,
                  review=dict(full_body_views=render['views'], grip_views=grips['views'], phase=270,
                              opened_full_body=True, opened_grips=True, opened_composites=True,
                              shield_back_closeup_occluded=True, complete_action_pixel_review=False,
                              independent_review=False),
                  work_item='X-ORDERS-03', installed=False)
    (HERE / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    print('Path-free equipment receipt recorded; no acceptance or deployment.')


if __name__ == '__main__':
    main()

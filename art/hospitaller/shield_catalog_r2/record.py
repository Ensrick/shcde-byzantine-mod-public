"""Validate every published view and record sanitized source-review evidence."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image


def digest(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sheets', type=Path, required=True)
    parser.add_argument('--intake', type=Path, required=True)
    parser.add_argument('--downloads', type=Path, required=True)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert not args.out.exists()
    spec = json.loads(args.sheets.read_text())
    items = json.loads(Path(spec['overview_jobs']).read_text())
    items += json.loads(Path(spec['newest_jobs']).read_text())['items']
    assert len(items) == 14 and len({item['id'] for item in items}) == 14
    sources = []
    for item in items:
        directory = Path(item['directory'])
        render = next(r for r in json.loads((directory / 'render_receipt.json').read_text()) if r['id'] == item['id'])
        candidate = directory / f"{item['id']}_source_review.blend"
        assert digest(candidate) == render['review_sha256']
        views = []
        for view in ('front', 'back', 'profile', 'oblique'):
            path = directory / f"{item['id']}_{view}.png"
            image = Image.open(path)
            assert image.size == (430, 540)
            bounds = image.getchannel('A').getbbox()
            assert bounds and bounds[0] > 0 and bounds[1] > 0 and bounds[2] < 430 and bounds[3] < 540, (path.name, bounds)
            views.append(dict(file=path.name, sha256=digest(path), alpha_bounds=list(bounds), blank=False, clipped=False))
        sources.append({**render, 'label': item['label'], 'views': views,
                        'orientation_review': 'Final front/back labels visually reviewed from paint/boss and rear grips'})
    archives = []
    for row in json.loads(args.intake.read_text()):
        assert digest(args.downloads / row['source']) == row['sha256'], row['source']
        archives.append({key: row[key] for key in ('id', 'source', 'sha256')})
    inventory = json.loads(args.inventory.read_text())
    direct_before = {Path(r['file']).name: r for r in inventory if r['kind'] == 'direct'}
    direct_checks = []
    for source in sources:
        if source['source_name'] in direct_before:
            prior = direct_before[source['source_name']]
            assert source['source_sha256'] == prior['sha256'], source['source_name']
            assert digest(args.downloads / prior['file']) == prior['sha256']
            direct_checks.append(source['source_name'])
    outputs = []
    for name in spec['output_names']:
        path = args.downloads / name
        receipt = json.loads(path.with_suffix('.json').read_text())
        assert digest(path) == receipt['sha256']
        outputs.append({key: receipt[key] for key in ('file', 'sha256', 'size')})
    record = dict(schema='hospitaller-shield-catalog/2', date='2026-10-08', status='SOURCE_REVIEW_ONLY_AUTHOR_SELECTION_PENDING',
        sources=sources, source_count=14, views_checked=56, outputs=outputs, archives=archives,
        original_direct_files_unchanged=sorted(set(direct_checks)),
        coverage='Standalone and source-pack interchange models found by recursive Downloads inventory; duplicate formats omitted. Legacy game-format mod archives identified but not converted or previewed.',
        exclusions=['Neverwinter Nights HAK/MDL source archives need conversion; not part of this standard-format source catalog.',
                    'Generated review/backup archives repeat project equipment and are not counted as new downloaded sources.',
                    'Rigged Knight in Armor and Viking+Axe had no named shield mesh. Warrior and medieval guard neutral inspections found no carried shield.',
                    'Horse Armor combined mounted model was inspected but no separately identifiable shield was isolated.'],
        license_status='Local evaluation only. Existing kite provenance retained; new source licenses have not been independently verified. No source binaries or texture pixels committed or published.',
        protected='No unit fit, animation, sprite export, runtime, installed game, dependency or desktop changes.',
        author_approval=False, visual_review='Primary-agent self-review of both final sheets; not independent review or unit/game acceptance.')
    args.out.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(sources=14, views_checked=56, outputs=outputs, protected_direct_sources=record['original_direct_files_unchanged'])))


if __name__ == '__main__':
    main()

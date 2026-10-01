"""Matched optional-beard review from verified before/after atlas renders."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw
import atlas_gif as atlas

REPO = Path(__file__).resolve().parents[4]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--frames', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kind', choices=('beard', 'helmet', 'collar'), default='beard')
    parser.add_argument('--candidate', type=Path)
    parser.add_argument('--before-label')
    parser.add_argument('--after-label')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    helmet = args.kind in ('helmet', 'collar')
    prefix = 'hoplite_collar_removal' if args.kind == 'collar' else ('hoplite_helmet_shape' if helmet else 'hoplite_black_beard')
    before_label = args.before_label or ('Current helmet' if helmet else 'Clean-shaven')
    after_label = args.after_label or ('Slender conical crown' if helmet else 'Optional black beard')
    clips, receipts = {}, {}
    for name in ('head_before', 'head_after', 'native_before', 'native_after'):
        root = args.frames / name
        clip = json.loads((root / 'clip.json').read_text())
        assert sha(Path(clip['base'])).upper() == clip['base_sha256']
        assert sha(REPO / clip['config']).upper() == clip['config_sha256']
        assert clip['helmet_flag']['applied']
        sleeve = clip['sleeve_colour_override']
        assert sleeve['geometry_pose_sha256_before'] == sleeve['geometry_pose_sha256_after']
        assert clip['source']['source'] == 'run_candidate/round2/run.json'
        assert sha(REPO / 'art/hoplite/actions' / clip['source']['source']) == clip['source']['sha256']
        assert bool(clip['beard_variant']) == (helmet or name.endswith('after'))
        assert clip['head_close_camera'] == clip['diagnostic_hidden_shield'] == name.startswith('head')
        images = {}
        for entry in clip['frames']:
            for suffix in ('.png', '_raw_m.png'):
                path = root / (entry['key'] + suffix)
                with Image.open(path) as im:
                    im.load()
                    assert im.getbbox()
                images[path.name] = sha(path)
        clips[name] = clip
        receipts[name] = {'clip_sha256': sha(root / 'clip.json'), 'images': images}
        (args.out / f'clip_{name}.json').write_bytes((root / 'clip.json').read_bytes())
    assert clips['head_before']['source'] == clips['head_after']['source']
    assert clips['head_before']['lighting'] == clips['head_after']['lighting']
    assert clips['native_before']['camera'] == clips['native_after']['camera']

    def tile(name, facing):
        root = args.frames / name
        return atlas.tinted(Image.open(root / f'p00_f{facing}.png'),
                            Image.open(root / f'p00_f{facing}_raw_m.png'), atlas.TEAMS['red'])

    def text(draw, xy, value, size=18):
        draw.text(xy, value, fill='white', font=atlas.font(size))

    comparison = Image.new('RGB', (1024, 572), '#20252b')
    draw = ImageDraw.Draw(comparison)
    for col, name in enumerate(('head_before', 'head_after')):
        comparison.paste(tile(name, 2), (col * 512, 36))
        text(draw, (col * 512 + 12, 7), before_label if col == 0 else after_label)
    text(draw, (12, 551), 'Same pose and atlas lighting; shield hidden only for this face comparison.', 15)
    comparison.save(args.out / f'{prefix}_comparison.png')

    views = Image.new('RGB', (1536, 1114), '#20252b')
    draw = ImageDraw.Draw(views)
    for row, name in enumerate(('head_before', 'head_after')):
        for col, facing in enumerate((3, 2, 1)):
            views.paste(tile(name, facing), (col * 512, row * 548 + 30))
            text(draw, (col * 512 + 10, row * 548 + 5),
                 (before_label if row == 0 else after_label) + ' / ' + ('front', 'three-quarter', 'right side')[col])
    text(draw, (12, 1096), 'Cycles 32 / atlas lighting / brushed steel / trouser-matched sleeves. Shield hidden in head views only.', 14)
    views.save(args.out / f'{prefix}_head_views.png')

    roots = ('native_before', 'native_after')
    images = {(name, f): tile(name, f) for name in roots for f in range(8)}
    boxes = []
    for name in roots:
        for f in range(8):
            with Image.open(args.frames / name / f'p00_f{f}.png') as im:
                boxes.append(im.convert('RGBA').getchannel('A').getbbox())
    box = (min(b[0] for b in boxes)-4, min(b[1] for b in boxes)-4,
           max(b[2] for b in boxes)+4, max(b[3] for b in boxes)+4)
    for scale in (1, 4):
        width, height = (box[2]-box[0])*scale, (box[3]-box[1])*scale
        sheet = Image.new('RGB', (width*8, (height+32)*2), '#20252b')
        draw = ImageDraw.Draw(sheet)
        for row, name in enumerate(roots):
            for f in range(8):
                image = images[name, f].crop(box).resize((width, height), Image.Resampling.NEAREST)
                sheet.paste(image, (f*width, row*(height+32)+32))
                label = ('Before' if row == 0 else 'After') if helmet else ('Clean' if row == 0 else 'Beard')
                text(draw, (f*width+4, row*(height+32)+5), f'{label} f{f}', 14)
        sheet.save(args.out / f'{prefix}_native_{scale}x.png')

    # Same saved pose, equipped full figure, easy side-by-side at sprite-camera angle.
    figure_boxes = []
    for name in roots:
        with Image.open(args.frames / name / 'p00_f2.png') as image:
            figure_boxes.append(image.convert('RGBA').getchannel('A').getbbox())
    figure_box = (min(b[0] for b in figure_boxes)-4, min(b[1] for b in figure_boxes)-4,
                  max(b[2] for b in figure_boxes)+4, max(b[3] for b in figure_boxes)+4)
    w, h = figure_box[2]-figure_box[0], figure_box[3]-figure_box[1]
    figure = Image.new('RGB', (w*8, h*4+40), '#20252b')
    draw = ImageDraw.Draw(figure)
    for col, name in enumerate(roots):
        image = images[name, 2].crop(figure_box).resize((w*4, h*4), Image.Resampling.NEAREST)
        figure.paste(image, (col*w*4, 40))
        text(draw, (col*w*4+12, 8), before_label if col == 0 else after_label)
    figure.save(args.out / f'{prefix}_full_figure.png')

    media = {}
    for path in args.out.glob('*.png'):
        with Image.open(path) as im:
            im.load()
        media[path.name] = {'sha256': sha(path), 'bytes': path.stat().st_size}
    candidate = REPO / 'art/hoplite' / ('helmet_shape_candidate' if helmet else 'beard_candidate')
    if args.candidate:
        candidate = args.candidate.resolve()
    manifest = json.loads((candidate / 'manifest.json').read_text())
    audit = json.loads((candidate / 'audit.json').read_text())
    if args.kind == 'collar':
        assert audit['candidate_sha256'] == manifest['candidate_sha256']
        assert audit['removed_object_absent'] and audit['remaining_objects_preserved'] and audit['reopened']
        coverage = audit['coverage']
    elif helmet:
        assert audit['candidate_sha256'] == manifest['candidate_sha256']
        assert len(audit['run_checks']) == 32
        assert all(row['beard_helmet_pairs'] == 0 for row in audit['run_checks'])
        assert all(row['new_crown_skin_pairs'] == row['new_visible_crown_skin_pairs'] == 0 for row in audit['run_checks'])
        if 'convex_profile' in audit:
            assert audit['convex_profile']['successive_radius_slopes_strictly_decrease']
            assert audit['source_helmet_comparison']['protected_vertex_positions_identical'] == 453
            assert all(row['crown_skin_pairs'] == row['visible_crown_skin_pairs'] == 0 for row in audit['run_checks'])
        coverage = audit['skull_fit']['coverage'] + '; ' + audit['surface_coverage'] + '; 32 saved run samples checked for beard/helmet intersections.'
    else:
        assert audit['reopened_candidate_sha256'] == manifest['candidate_sha256']
        assert len(audit['run_sample_checks']) == 32
        assert all(row['helmet_pairs'] == row['gorget_pairs'] == 0 for row in audit['run_sample_checks'])
        coverage = audit['coverage']
    receipt = {'schema': f'hoplite_{args.kind}_review/1', 'inputs': receipts, 'media': media,
               'candidate_manifest_sha256': sha(candidate / 'manifest.json'),
               'candidate_audit_sha256': sha(candidate / 'audit.json'),
               'helper_sha256': {p: sha(REPO / p) for p in (
                   'art/hoplite/gear/beard_variant.py', 'art/hoplite/review/tools/atlas_clip.py',
                   'art/hoplite/review/tools/package_beard.py')},
               'coverage': coverage, 'status': 'appearance awaiting author verdict; no runtime mixture enabled'}
    if args.kind == 'helmet':
        receipt['crown_recipe'] = manifest['helmet_shape']
    elif args.kind == 'collar':
        receipt['removed_object'] = manifest['removed_object']
    (args.out / 'review_receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    proof = 'saved-model preservation audit' if args.kind == 'collar' else 'saved-candidate 32-pose fit audit'
    print('Verified', args.kind, 'review: 22 beauty/mask pairs, 5 comparison sheets, and', proof+'.')


if __name__ == '__main__':
    main()

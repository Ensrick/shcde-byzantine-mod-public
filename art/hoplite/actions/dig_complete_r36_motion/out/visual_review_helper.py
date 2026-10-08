"""Index every manifest-bound rendered PNG without scaling its pixels.

Run only after the final render receipt is complete. This utility reads PNGs;
it never loads, modifies, renders or approves the native scene.
"""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
LABEL = 48
BG = (219, 217, 209)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def portable(path):
    return Path(path).resolve().relative_to(REPO).as_posix()


def font(size):
    for path in ('C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/segoeui.ttf'):
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--scene-sha256', required=True)
    parser.add_argument('--inspection', type=Path, help='Saved independent native report, separately bound without treating its verdict as pixel quality')
    parser.add_argument('--views', default='front,back,left,right')
    parser.add_argument('--columns', type=int, default=2)
    parser.add_argument('--rows', type=int, default=3)
    args = parser.parse_args()
    inp, out = args.input.resolve(), args.out.resolve()
    if not inp.is_relative_to(REPO) or not out.is_relative_to(HERE):
        raise ValueError('Inputs must be in the repo; fresh output must be within owned M36/out')
    if out.exists():
        raise ValueError('Preserve prior review evidence; choose a fresh output folder')
    if not re.fullmatch(r'[0-9a-f]{64}', args.scene_sha256):
        raise ValueError('Explicit final native SHA256 required')
    if min(args.columns, args.rows) < 1 or args.columns * args.rows > 12:
        raise ValueError('Use one to twelve native-sized frames per page')
    manifest_path = inp / 'render_manifest.json'
    manifest_hash = sha(manifest_path)
    m = json.loads(manifest_path.read_text(encoding='utf-8'))
    if m.get('schema') != 'hoplite_r36_native_motion_render/1' or m.get('status') != 'complete':
        raise ValueError('Only complete R36 native render receipts are eligible')
    if m.get('source_sha256') != args.scene_sha256:
        raise ValueError('Render receipt belongs to another scene')
    source = (REPO / m['source_scene']).resolve()
    if not source.is_relative_to(REPO) or sha(source) != args.scene_sha256:
        raise ValueError('Saved native bytes do not match the explicit final scene hash')
    bindings = {}
    for field in ('cycle_path', 'render_script', 'production_recipe', 'sprite_config_path', 'direction_receipt'):
        hash_field = {'cycle_path': 'cycle_sha256', 'sprite_config_path': 'sprite_config_sha256'}.get(field, field + '_sha256')
        bound_path = (REPO / m[field]).resolve()
        if not bound_path.is_relative_to(REPO) or sha(bound_path) != m[hash_field]:
            raise ValueError('Render dependency changed: ' + field)
        bindings[field] = {'path': portable(bound_path), 'sha256': m[hash_field]}
    inspection = None
    if args.inspection:
        inspection_path = args.inspection.resolve()
        if not inspection_path.is_relative_to(REPO):
            raise ValueError('Independent inspection must remain within the repo')
        inspected = json.loads(inspection_path.read_text(encoding='utf-8'))
        if inspected.get('candidate', {}).get('sha256') != args.scene_sha256:
            raise ValueError('Independent inspection belongs to another scene')
        inspection = {'path': portable(inspection_path), 'sha256': sha(inspection_path),
                      'status': inspected.get('status'), 'passed': inspected.get('passed'),
                      'limitations': 'Native report verdict retained; no pixel approval is derived from it.'}
    requested_views = args.views.split(',')
    available_views = m.get('views', [])
    records = m.get('records', [])
    expected = m.get('frames', [])
    if not expected or not records or not available_views or not requested_views:
        raise ValueError('Coverage must be nonempty')
    if len(expected) != len(set(expected)) or len(available_views) != len(set(available_views)):
        raise ValueError('Duplicate requested frame or view')
    if len(requested_views) != len(set(requested_views)) or any(v not in available_views for v in requested_views):
        raise ValueError('Every selected view must be uniquely present in the render')
    if any(not re.fullmatch(r'[A-Za-z0-9_]+', v) for v in available_views):
        raise ValueError('Unsafe view name')
    actual = [r['frame'] for r in records]
    if len(actual) != len(set(actual)) or set(actual) != set(expected):
        raise ValueError('Render record frame coverage differs from the requested selection')
    records.sort(key=lambda r: r['frame'])
    frame_ids = [r['frame'] for r in records]
    timeline = m['saved_timeline']
    all_native = frame_ids == list(range(int(timeline['start']), int(timeline['end']) + 1))
    if bool(m['all_native_frames_rendered']) != all_native:
        raise ValueError('Claimed native timeline coverage differs from actual frame IDs')
    image_evidence, dimensions = [], set()
    # Verify every render view, including those not selected for these pages.
    for row in records:
        if not math.isfinite(float(row['t'])) or set(row.get('views', {})) != set(available_views):
            raise ValueError('Incomplete or invalid frame/view record')
        for view in available_views:
            entry = row['views'][view]
            path = (inp / entry['image']).resolve()
            if not path.is_relative_to(inp) or not path.is_file() or not path.stat().st_size:
                raise ValueError('Missing, empty or escaping native PNG')
            if sha(path) != entry['sha256']:
                raise ValueError('Native PNG hash mismatch: ' + portable(path))
            with Image.open(path) as im:
                im.load()
                if im.format != 'PNG':
                    raise ValueError('Source is not PNG')
                dimensions.add(im.size)
            image_evidence.append({'frame': row['frame'], 'view': view,
                                   'path': portable(path), 'sha256': entry['sha256']})
    if len(dimensions) != 1:
        raise ValueError('Native frame dimensions differ')
    width, height = next(iter(dimensions))
    if (width, height) != (m['size_px'], m['size_px']):
        raise ValueError('Dimensions differ from render receipt')
    if m.get('native_image_count') != len(image_evidence):
        raise ValueError('Render native image count mismatch')
    out.mkdir(parents=True)
    per_page = args.columns * args.rows
    pages, coverage = [], {}
    label_font = font(16)
    for view in requested_views:
        coverage[view] = []
        for start in range(0, len(records), per_page):
            selected = records[start:start + per_page]
            page = Image.new('RGB', (width * args.columns, (height + LABEL) * args.rows), BG)
            draw = ImageDraw.Draw(page)
            for index, row in enumerate(selected):
                x = (index % args.columns) * width
                y = (index // args.columns) * (height + LABEL)
                entry = row['views'][view]
                with Image.open(inp / entry['image']) as original:
                    # Copy original native pixels; there is no resize operation.
                    page.paste(original.convert('RGB'), (x, y + LABEL))
                label = m.get('view_labels', {}).get(view, view)
                draw.text((x + 7, y + 4), f"{label} | f{row['frame']:05d} | {row['t']:.3f}s",
                          font=label_font, fill=(28, 28, 28))
                draw.text((x + 7, y + 25), str(row['phase']), font=label_font, fill=(28, 28, 28))
                coverage[view].append(row['frame'])
            path = out / f'{view}_page{start // per_page + 1:03d}.png'
            page.save(path)
            pages.append({'view': view, 'path': portable(path), 'sha256': sha(path),
                          'frames': [r['frame'] for r in selected], 'size_px': list(page.size)})
        if coverage[view] != frame_ids:
            raise RuntimeError('Page coverage differs from manifest selection')
    if sha(manifest_path) != manifest_hash or sha(source) != args.scene_sha256:
        raise RuntimeError('Render receipt or native changed during indexing')
    if any(sha(REPO / entry['path']) != entry['sha256'] for entry in image_evidence):
        raise RuntimeError('Source PNG changed during indexing')
    receipt = {
        'schema': 'hoplite_r36_native_pixel_pages/1',
        'scene': portable(source), 'scene_sha256': args.scene_sha256,
        'render_manifest': portable(manifest_path), 'render_manifest_sha256': manifest_hash,
        'render_dependencies_verified': bindings,
        'bound_independent_native_inspection': inspection,
        'helper': portable(__file__), 'helper_sha256': sha(__file__),
        'frames': frame_ids, 'selected_views': requested_views,
        'native_image_dimensions_px': [width, height], 'native_pixels_scaled': False,
        'coverage': coverage, 'verified_source_images': image_evidence,
        'render_claim_all_native_frames': m.get('all_native_frames_rendered', False),
        'independently_verified_all_native_frame_ids': all_native,
        'saved_timeline': m.get('saved_timeline'), 'pages': pages,
        'diagnostic_hidden_objects_by_view': m.get('diagnostic_hidden_objects_by_view'),
        'limitations': [
            'Pages cover exactly the rendered selection; skipped native frames remain unviewed.',
            'Indexing and hashes do not establish visual quality or joint, contact or mesh safety.',
            'Still images show successive poses; no real-time playback claim follows from indexing.',
        ],
        'author_approved': False,
    }
    receipt_path = out / 'pixel_pages_manifest.json'
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'manifest': portable(receipt_path), 'sha256': sha(receipt_path),
                      'pages': len(pages), 'frames_per_view': len(frame_ids),
                      'source_images_verified': len(image_evidence)}, indent=2))


if __name__ == '__main__':
    main()

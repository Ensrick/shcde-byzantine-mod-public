"""Merge four completed native view renders without changing their pixels.

python merge_render_shards.py --shards out/FINAL_shard_front out/FINAL_shard_back \
    out/FINAL_shard_left out/FINAL_shard_right --out out/FINAL_raw

All input identities, native timestamps/pose hashes and PNGs are checked before
copying. The output is for review assembly; it cannot be resumed by the renderer.
"""
import argparse
import copy
import hashlib
import json
import math
import re
import shutil
from pathlib import Path

from PIL import Image

ACTION = Path(__file__).resolve().parent
REPO = ACTION.parents[3]
RAW_ROOT = ACTION / 'out'
VIEWS = ('front', 'back', 'left', 'right')
PER_VIEW_FIELDS = {'views', 'cameras', 'view_labels', 'diagnostic_hidden_objects_by_view',
                   'records', 'native_image_count'}
PIN_FIELDS = (('source_scene', 'source_sha256'), ('cycle_path', 'cycle_sha256'),
              ('render_script', 'render_script_sha256'),
              ('production_recipe', 'production_recipe_sha256'),
              ('sprite_config_path', 'sprite_config_sha256'),
              ('direction_receipt', 'direction_receipt_sha256'))


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inside(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f'Path is outside the owned workspace: {path}')
    return path


def portable(path):
    return inside(path, REPO).relative_to(REPO).as_posix()


def repo_path(value):
    path = Path(value)
    return inside(path if path.is_absolute() else REPO / path, REPO)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest_string(value, label):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{64}', value):
        raise ValueError(f'Exact lowercase SHA256 required: {label}')
    return value


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'Finite numeric value required: {label}')
    return float(value)


def vector(value, label, length=3):
    if not isinstance(value, list) or len(value) != length:
        raise ValueError(f'{length}-element vector required: {label}')
    return [number(x, label) for x in value]


def equal_vector(actual, expected, label, tolerance=2e-5):
    if len(actual) != len(expected) or any(abs(a-b) > tolerance for a, b in zip(actual, expected)):
        raise ValueError(f'Camera differs from the pinned level view: {label}')


def verify_camera(manifest, view, direction):
    camera = manifest['cameras'][view]
    if camera.get('projection') != 'ORTHO':
        raise ValueError('All shard cameras must be orthographic')
    focus = vector(manifest['focus'], 'focus')
    equal_vector(vector(camera['focus'], 'camera focus'), focus, 'focus')
    if number(camera['ortho_scale'], 'camera scale') != number(manifest['ortho_scale'], 'ortho scale'):
        raise ValueError('Shard camera scale differs from its render settings')
    unit = vector(direction['camera_directions'][view], 'frozen direction')
    if abs(unit[2]) > 1e-8 or abs(sum(x*x for x in unit)-1) > 2e-6:
        raise ValueError('Frozen cardinal camera direction must be unit length and level')
    offset = [4*x for x in unit]
    equal_vector(vector(camera['offset'], 'camera offset'), offset, view+' offset')
    matrix = camera['matrix_world']
    if not isinstance(matrix, list) or len(matrix) != 4:
        raise ValueError('Four-row camera matrix required')
    matrix = [vector(row, 'camera matrix row', 4) for row in matrix]
    equal_vector(matrix[3], [0, 0, 0, 1], 'matrix bottom row')
    equal_vector([matrix[i][3] for i in range(3)], [a+b for a, b in zip(focus, offset)], 'location')
    x_axis, y_axis, z_axis = [-unit[1], unit[0], 0], [0, 0, 1], unit
    for column, expected in enumerate((x_axis, y_axis, z_axis)):
        equal_vector([matrix[row][column] for row in range(3)], expected, view+' basis')


def read_shard(directory):
    directory = inside(directory, RAW_ROOT)
    path = directory / 'render_manifest.json'
    data = path.read_bytes()
    manifest = json.loads(data)
    if manifest.get('schema') != 'hoplite_r36_native_motion_render/1' or manifest.get('status') != 'complete':
        raise ValueError('Every shard must have a complete native R36 render manifest')
    if manifest.get('scene_saved') is not False or manifest.get('diagnostic_static_checkpoint', False):
        raise ValueError('Static checkpoints or scene-saving renders are not full-motion shards')
    views = manifest.get('views')
    if not isinstance(views, list) or len(views) != 1 or views[0] not in VIEWS:
        raise ValueError('Each shard must own exactly one anatomical cardinal view')
    view = views[0]
    for field in ('cameras', 'view_labels', 'diagnostic_hidden_objects_by_view'):
        if not isinstance(manifest.get(field), dict) or set(manifest[field]) != {view}:
            raise ValueError(f'Shard per-view metadata must match its one owned view: {field}')
    hidden = manifest['diagnostic_hidden_objects_by_view'][view]
    if canonical(hidden) != canonical(manifest.get('diagnostic_hidden_objects')):
        raise ValueError('Shard visibility differs from the common render visibility policy')
    frames, records = manifest.get('frames'), manifest.get('records')
    if not isinstance(frames, list) or len(frames) < 2 or any(type(f) is not int for f in frames):
        raise ValueError('At least two integer native sample frames required')
    if any(b <= a for a, b in zip(frames, frames[1:])):
        raise ValueError('Native frames must be unique and increasing')
    if not isinstance(records, list) or frames != [r.get('frame') for r in records]:
        raise ValueError('Shard records must exactly cover its declared sample frames')
    timeline = manifest['saved_timeline']
    start, end = timeline['start'], timeline['end']
    if type(start) is not int or type(end) is not int or end <= start or frames[0] != start or frames[-1] != end:
        raise ValueError('Every shard must cover the full action including both endpoints')
    fps, duration = number(manifest['fps'], 'fps'), number(timeline['duration_s'], 'duration')
    if fps <= 0 or abs(duration-(end-start)/fps) > 1e-6:
        raise ValueError('Native fps and timeline duration disagree')
    all_native = frames == list(range(start, end+1))
    if manifest.get('full_timeline_endpoints_rendered') is not True or manifest.get('all_native_frames_rendered') is not all_native:
        raise ValueError('Shard timeline coverage flags do not match its actual sample frames')
    size = manifest['size_px']
    if type(size) is not int or not 1 <= size <= 600:
        raise ValueError('Native PNG size must be a positive integer at most 600px')
    if manifest.get('native_image_count') != len(frames):
        raise ValueError('Single-view native image count is inconsistent')
    images = []
    seen = set()
    for record in records:
        if abs(number(record['t'], 'native time')-(record['frame']-start)/fps) > 1e-6:
            raise ValueError('Record time differs from its native frame ordinal')
        if not isinstance(record.get('phase'), str) or not record['phase']:
            raise ValueError('Each native sample requires a phase label')
        digest_string(record.get('native_pose_basis_sha256'), 'native pose basis')
        if set(record.get('views', {})) != {view}:
            raise ValueError('Each sample must contain exactly its one owned view')
        item = record['views'][view]
        image = inside(directory / item['image'], directory)
        if image in seen:
            raise ValueError('A native PNG cannot represent multiple frame/view pairs')
        seen.add(image)
        digest = digest_string(item['sha256'], 'native PNG')
        if not image.is_file() or sha(image) != digest:
            raise ValueError(f'Native PNG hash mismatch: {image}')
        with Image.open(image) as pixels:
            if pixels.format != 'PNG' or pixels.size != (size, size):
                raise ValueError(f'Native PNG format/dimensions differ from the manifest: {image}')
            pixels.verify()
        images.append({'frame': record['frame'], 'view': view, 'source': image, 'sha256': digest})
    return {'directory': directory, 'manifest_path': path, 'manifest_sha256': hashlib.sha256(data).hexdigest(),
            'manifest': manifest, 'view': view, 'images': images}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shards', type=Path, nargs=4, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(argv)
    output = inside(args.out, RAW_ROOT)
    if output.exists() and any(output.iterdir()):
        raise ValueError('Merged output must be fresh and empty; preserve prior media')
    shards = [read_shard(path) for path in args.shards]
    if len({s['directory'] for s in shards}) != 4 or {s['view'] for s in shards} != set(VIEWS):
        raise ValueError('Exactly one completed shard for each front/back/left/right view required')
    if any(output == s['directory'] or output.is_relative_to(s['directory']) or s['directory'].is_relative_to(output) for s in shards):
        raise ValueError('Merged output and shard inputs must be separate sibling trees')
    shards.sort(key=lambda s: VIEWS.index(s['view']))
    base = shards[0]['manifest']
    identity = {k: v for k, v in base.items() if k not in PER_VIEW_FIELDS}
    for shard in shards[1:]:
        other = {k: v for k, v in shard['manifest'].items() if k not in PER_VIEW_FIELDS}
        if canonical(other) != canonical(identity):
            different = sorted(k for k in set(identity) | set(other) if canonical(identity.get(k)) != canonical(other.get(k)))
            raise ValueError('Shard immutable render metadata differs: '+', '.join(different))
    pins = []
    for field, hash_field in PIN_FIELDS:
        path = repo_path(base[field])
        digest = digest_string(base[hash_field], hash_field)
        if not path.is_file() or sha(path) != digest:
            raise ValueError('Pinned source/render configuration changed: '+field)
        pins.append({'field': field, 'path': portable(path), 'sha256': digest})
    if base.get('sprite_config') != base['sprite_config_path']:
        raise ValueError('Sprite configuration path aliases disagree')
    cycle = json.loads(repo_path(base['cycle_path']).read_text(encoding='utf-8'))
    if abs(number(cycle['fps'], 'cycle fps')-base['fps']) > 1e-6 or abs(number(cycle['duration'], 'cycle duration')-base['saved_timeline']['duration_s']) > 1e-6:
        raise ValueError('Pinned cycle and rendered native timeline disagree')
    direction = json.loads(repo_path(base['direction_receipt']).read_text(encoding='utf-8'))
    if canonical(direction['camera_directions']) != canonical(base['fixed_anatomical_camera_vectors']) or canonical(direction['camera_heading_basis']) != canonical(base['camera_heading_basis']):
        raise ValueError('Render camera directions differ from their pinned native direction receipt')
    if base.get('cardinal_views_level') is not True:
        raise ValueError('All four merged anatomical views must be level')
    for shard in shards:
        verify_camera(shard['manifest'], shard['view'], direction)
        for expected, actual in zip(base['records'], shard['manifest']['records']):
            expected = {k: v for k, v in expected.items() if k != 'views'}
            actual = {k: v for k, v in actual.items() if k != 'views'}
            if canonical(expected) != canonical(actual):
                raise ValueError(f'Native time/phase/pose metadata differs at frame {actual.get("frame")}')
    output.mkdir(parents=True, exist_ok=True)
    merged = copy.deepcopy(base)
    merged['views'] = list(VIEWS)
    merged['cameras'], merged['view_labels'], merged['diagnostic_hidden_objects_by_view'] = {}, {}, {}
    for field in ('cameras', 'view_labels', 'diagnostic_hidden_objects_by_view'):
        for shard in shards:
            merged[field].update(copy.deepcopy(shard['manifest'][field]))
    merged['records'] = []
    native_inputs = []
    for index, original in enumerate(base['records']):
        row = {k: copy.deepcopy(v) for k, v in original.items() if k != 'views'}
        row['views'] = {}
        for shard in shards:
            view = shard['view']
            item = copy.deepcopy(shard['manifest']['records'][index]['views'][view])
            source = shard['images'][index]['source']
            target = output / view / f'f{row["frame"]:05d}.png'
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(source, target)
            if sha(target) != item['sha256']:
                raise ValueError('Native PNG copy changed its bytes')
            item['image'] = target.relative_to(output).as_posix()
            row['views'][view] = item
            native_inputs.append({'frame': row['frame'], 'view': view, 'source_image': portable(source),
                                  'merged_image': portable(target), 'sha256': item['sha256']})
        merged['records'].append(row)
    for pin in pins:
        if sha(repo_path(pin['path'])) != pin['sha256']:
            raise ValueError('Pinned source/configuration changed during merge')
    for shard in shards:
        if sha(shard['manifest_path']) != shard['manifest_sha256']:
            raise ValueError('Input render manifest changed during merge')
    merged['native_image_count'] = len(merged['records'])*4
    merged['all_native_frames_rendered'] = merged['frames'] == list(range(merged['saved_timeline']['start'], merged['saved_timeline']['end']+1))
    merged['full_timeline_endpoints_rendered'] = True
    merged['shard_merge'] = {'schema': 'hoplite_r36_view_shard_merge/1', 'receipt': portable(output / 'merge_receipt.json'),
                             'renderer_resume_supported': False, 'pixel_operation': 'byte-identical copies only'}
    path = output / 'render_manifest.json'
    path.write_text(json.dumps(merged, indent=2)+'\n', encoding='utf-8')
    receipt = {'schema': 'hoplite_r36_view_shard_merge/1', 'status': 'complete',
               'scope': 'Review media merge only; no native scene or pose edits, image interpolation, motion approval or installation.',
               'merge_script': portable(__file__), 'merge_script_sha256': sha(__file__),
               'merged_manifest': portable(path), 'merged_manifest_sha256': sha(path),
               'source_scene': merged['source_scene'], 'source_sha256': merged['source_sha256'],
               'cycle_path': merged['cycle_path'], 'cycle_sha256': merged['cycle_sha256'],
               'immutable_metadata_sha256': hashlib.sha256(canonical(identity).encode()).hexdigest(),
               'pinned_inputs': pins, 'views': list(VIEWS), 'frames': merged['frames'],
               'sample_frame_count': len(merged['records']), 'native_image_count': merged['native_image_count'],
               'all_native_frames_rendered': merged['all_native_frames_rendered'],
               'full_timeline_endpoints_rendered': True, 'fps': merged['fps'], 'saved_timeline': merged['saved_timeline'],
               'input_shards': [{'view': s['view'], 'directory': portable(s['directory']),
                                 'manifest': portable(s['manifest_path']), 'manifest_sha256': s['manifest_sha256'],
                                 'source_sha256': s['manifest']['source_sha256'], 'native_image_count': len(s['images'])} for s in shards],
               'native_images': native_inputs, 'native_pose_basis_hashes_equal_across_views': True,
               'pose_hash_scope': 'The renderer-provided rig matrix_basis digest. Tool/soil/shield scene identity is pinned by the same saved scene hash.',
               'renderer_resume_supported': False, 'author_approved': False}
    (output / 'merge_receipt.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    print('R36_VIEW_SHARDS_MERGED', portable(path), len(merged['records']), merged['native_image_count'], flush=True)
    return merged, receipt


if __name__ == '__main__':
    main()

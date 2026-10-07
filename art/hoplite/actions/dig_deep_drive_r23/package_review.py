"""Pin the saved R23 study and existing review evidence without saving Blender."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
REPO = H.parents[3]
REVIEW = REPO / 'art/hoplite/review/dig_deep_drive_r23'
OUT = H / 'out'
CANDIDATE_SHA = 'c9467ce69a3e95133bcaff2ef5a3b5b00bb826de62e9745882fdd50cedb0539d'
R22_SHA = '32477469a1a500b7f11f3116506187af5deab789c12eb4950fb4bb5b6dba4e63'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def record(path):
    path = Path(path)
    return {'path': path.resolve().relative_to(REPO).as_posix(),
            'sha256': sha(path), 'bytes': path.stat().st_size}


def portable(value):
    if isinstance(value, dict): return {k: portable(v) for k, v in value.items()}
    if isinstance(value, list): return [portable(v) for v in value]
    if isinstance(value, str):
        for prefix in (str(REPO) + '/', str(REPO) + '\\', REPO.as_posix() + '/'):
            value = value.replace(prefix, '')
        return value.replace('\\', '/')
    return value


def receipt(source, name):
    data = portable(json.loads(source.read_text()))
    data['raw_receipt'] = record(source)
    target = REVIEW / name
    target.write_text(json.dumps(data, indent=2) + '\n')
    return record(target)


def read_render(root, expected_sha):
    data = json.loads((root / 'render_manifest.json').read_text())
    if data['source_sha256'] != expected_sha:
        raise ValueError('Wrong render source: ' + str(root))
    if data['render_script_sha256'] != sha(H / 'render_review.py'):
        raise ValueError('Render receipt predates current renderer')
    return data


def compare_drive():
    old_root, new_root = OUT / 'comparison_final_r22', OUT / 'review_final'
    old, new = read_render(old_root, R22_SHA), read_render(new_root, CANDIDATE_SHA)
    for key in ('sprite_config_sha256', 'production_recipe_sha256', 'render_script_sha256',
                'focus', 'ortho_scale', 'size_px', 'samples', 'preview_soil'):
        if old[key] != new[key]: raise ValueError('Unmatched comparison setting: ' + key)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 19)
    canvas = Image.new('RGB', (960, 1016), (219, 217, 209))
    draw = ImageDraw.Draw(canvas)
    pins = []
    for row, view in enumerate(('right', 'front34')):
        if old['cameras'][view] != new['cameras'][view]: raise ValueError('Unmatched camera')
        for col, (root, data, label) in enumerate(((old_root, old, 'R22'), (new_root, new, 'R23 deep drive'))):
            frame = next(r for r in data['records'] if r['frame'] == 73)
            entry = frame['views'][view]
            path = root / entry['image']
            if sha(path) != entry['sha256']: raise ValueError('Stale comparison PNG')
            with Image.open(path) as image:
                canvas.paste(image.convert('RGB'), (col * 480, row * 508 + 28))
            draw.text((col * 480 + 8, row * 508 + 5), f'{label} | {view} | 1.20s', font=font, fill=(28, 28, 28))
            pins.append(record(path))
    target = REVIEW / 'drive_comparison_r22_r23.png'
    canvas.save(target)
    return {'media': record(target), 'source_images': pins,
            'scope': 'Matched materials, lights, camera, soil context, image size and elapsed time; each motion has its own phase timing.'}


def diagnostic_sheet():
    root = OUT / 'diagnostic_final'
    data = read_render(root, CANDIDATE_SHA)
    frames, views = (1, 15, 49, 70, 118, 163), ('front', 'right', 'front34')
    canvas = Image.new('RGB', (840, 310 * len(frames)), (219, 217, 209))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 15)
    pins = []
    for row, frame in enumerate(frames):
        item = next(r for r in data['records'] if r['frame'] == frame)
        for col, view in enumerate(views):
            path = root / item['views'][view]['image']
            if sha(path) != item['views'][view]['sha256']: raise ValueError('Stale diagnostic PNG')
            with Image.open(path) as image:
                canvas.paste(image.convert('RGB').resize((280, 280), Image.Resampling.LANCZOS), (col * 280, row * 310 + 30))
            draw.text((col * 280 + 5, row * 310 + 7), f"{view} | shield hidden | {item['t']:.2f}s", font=font, fill=(28, 28, 28))
            pins.append(record(path))
    target = REVIEW / 'arms_unobstructed_r23.png'
    canvas.save(target)
    return {'media': record(target), 'source_images': pins,
            'scope': 'Shield hidden for diagnostic renders only; saved equipped candidate unchanged.'}


def main():
    REVIEW.mkdir(parents=True, exist_ok=True)
    checks = json.loads((OUT / 'reopened_first.json').read_text())
    candidate = OUT / 'hoplite_deep_drive_r23.blend'
    if not checks['mechanical_checks_passed']: raise ValueError('Mechanical checks failed')
    if sha(candidate) != checks['candidate_sha256'] or sha(candidate) != CANDIDATE_SHA:
        raise ValueError('Candidate changed after validation')
    source = H.parent / 'dig_r20/out/key/p14.blend'
    if sha(source) != '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4':
        raise ValueError('Protected p14 changed')
    master = H.parents[1] / 'sleeve_join_r1/model/hoplite_sleeve_join.blend'
    if sha(master) != '9e711895fa6b36ef92ebe4ec672f7b6d1623de31c13ac27604e402624357384c':
        raise ValueError('Protected repaired master changed')
    read_render(OUT / 'review_final', CANDIDATE_SHA)
    reports = [receipt(OUT / 'reopened_first.json', 'reopened_checks.json'),
               receipt(OUT / 'review_final/render_manifest.json', 'render_manifest.json'),
               receipt(OUT / 'diagnostic_final/render_manifest.json', 'diagnostic_render_manifest.json'),
               receipt(OUT / 'comparison_final_r22/render_manifest.json', 'comparison_render_manifest.json'),
               receipt(OUT / 'inspection_final/inspection_manifest.json', 'inspection_manifest.json')]
    path = REVIEW / 'media_manifest.json'
    media = portable(json.loads(path.read_text()))
    if media['gif_duration_ms'] != 2700: raise ValueError('Wrong playback duration')
    path.write_text(json.dumps(media, indent=2) + '\n')
    comparison, diagnostic = compare_drive(), diagnostic_sheet()
    manifest = {
        'schema': 'hoplite_deep_drive_r23_review/1', 'date': '2026-10-07',
        'state': 'PROPOSED', 'author_approved': False, 'installed': False,
        'scope': 'Stronger fixed-grip approach/contact/deep drive/empty lift/recovery study; actual soil load and throw remain pending.',
        'candidate': record(candidate), 'fps': 60, 'duration_s': 2.7,
        'baseline': {'scene': record(source),
                     'key': record(H.parents[1] / 'review/dig_motion_r21/protected_baseline_key.json'),
                     'repaired_master': record(master), 'tag': 'hoplite-dig-primed-v14', 'commit': '6e98a28b',
                     'approved_detail': 'Primed pose only; complete hand-to-shovel matrices and all fingers preserved.'},
        'preceding_study': {'candidate': record(H.parent / 'dig_arm_drive_r22/out/hoplite_arm_drive_r22.blend'),
                            'commit': '4a9d981a',
                            'author_feedback': 'You got the general motion right, but that\'s too gentle and not enough movement. You can move the shoulder joints and elbow joints to allow him to really stick that shovel in deep',
                            'scope': 'General direction acknowledged; stronger amplitude requested. No full digging approval.'},
        'recipe_inputs': [record(H / n) for n in ('cycle.json', 'build_cycle.py', 'arm_solver.py', 'validate_cycle.py', 'render_review.py', 'assemble_review.py', 'inspect_frames.py', 'package_review.py')],
        'reports': reports,
        'references': [record(H / 'reference' / n) for n in ('deep_endpoint_search.json', 'deep_bridge_check.json', 'r23_saved_motion_audit.json', 'r23_native_mesh_audit.json', 'motion_review_r23.md', 'root_visual_review.md')],
        'media': [record(REVIEW / n) for n in ('dig_deep_drive_r23_multiview.gif', 'dig_deep_drive_r23_phases.png', 'dig_deep_drive_r23_hand_strips.png', 'media_manifest.json')],
        'comparison': comparison, 'unobstructed_diagnostic': diagnostic,
        'checks': {'full_and_half_samples': checks['sample_count'],
                   'full_grip_position_m': checks['maxima']['full_hand_position_error_m']['value'],
                   'half_grip_position_m': checks['maxima']['half_hand_position_error_m']['value'],
                   'mesh_phase_sample_crossing_pairs': checks['mesh_triangle_crossing_pairs'],
                   'original_assets_rest_fingers_feet_loop_preserved': True},
        'observations': [
            'Right elbow flexion137.91deg at preparation,110.12deg at contact,95.95deg at deep drive; continues14.17deg opening during final14.5cm descent.',
            'Right wrist arm contribution after subtracting torso carriage is19.01cm at deep drive, versus13.05cm at R22 press.',
            'Deep drive blade tip center is12cm below z0; evaluated iron vertices extend12.58cm below z0.',
            'Clavicle, shoulder and elbow rotations accommodate exact original hands and original limb lengths; no hand slide or anatomical bound expansion.',
            'All163 native frames: no right-arm/cuirass or shield crossing, no left-arm/shield crossing. Left cuirass contacts are clear through frames36-117; prep/recovery skin intersections use the same five source/adjacent seam triangles as R22.',
            'Right fist remains face-adjacent; diagnostic surface distance9.72cm at deep drive. Mechanical checks do not establish natural motion or universal collision freedom.',
        ],
        'preview_soil': {'top_z_m': 0, 'bottom_z_m': -.22, 'saved_in_candidate': False, 'scope': 'Render context to show blade depth, not exported game geometry.'},
        'shared_animation_status': 'R21 full bank quarantined; R22/R23 are focused motion studies, not approved shared full dig banks.',
        'installed_dig_fill': 'B4', 'source_files_saved': False,
    }
    (REVIEW / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('R23_PACKAGE_DONE', json.dumps({'candidate': manifest['candidate'], 'manifest': record(REVIEW / 'manifest.json')}))


if __name__ == '__main__': main()

"""Package the arm study's existing evidence; no Blender/source file is changed."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
REPO = H.parents[3]
REVIEW = REPO / 'art/hoplite/review/dig_arm_drive_r22'
OUT = H / 'out'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def relative(path):
    return Path(path).resolve().relative_to(REPO).as_posix()


def record(path):
    return {'path': relative(path), 'sha256': sha(path), 'bytes': Path(path).stat().st_size}


def portable(value):
    if isinstance(value, dict): return {k: portable(v) for k, v in value.items()}
    if isinstance(value, list): return [portable(v) for v in value]
    if isinstance(value, str):
        for prefix in (str(REPO) + '/', str(REPO) + '\\', str(REPO).replace('\\', '/') + '/'):
            value = value.replace(prefix, '')
        return value.replace('\\', '/')
    return value


def receipt(source, name):
    data = portable(json.loads(source.read_text()))
    data['raw_receipt'] = record(source)
    target = REVIEW / name
    target.write_text(json.dumps(data, indent=2) + '\n')
    return record(target)


def compare_press():
    previous = H.parent / 'dig_motion_r21/out/review_final_C'
    current = OUT / 'review_B'
    old, new = [json.loads((p/'render_manifest.json').read_text()) for p in (previous, current)]
    if old['source_sha256'] != '78cc18a268865b2a54ab3cde7287d5944d666ccc4432c4163fec042adb6b54f1':
        raise ValueError('Comparison is not the shown R21 candidate')
    for key in ('sprite_config_sha256', 'production_recipe_sha256', 'focus', 'ortho_scale', 'size_px', 'samples'):
        if old[key] != new[key]: raise ValueError('Unmatched comparison setting: ' + key)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 19)
    canvas = Image.new('RGB', (960, 1016), (219, 217, 209))
    draw = ImageDraw.Draw(canvas)
    pins = []
    for row, view in enumerate(('right', 'front34')):
        if old['cameras'][view] != new['cameras'][view]: raise ValueError('Unmatched camera')
        for col, (root, data, label) in enumerate(((previous, old, 'R21'), (current, new, 'R22 arm study'))):
            frame = next(r for r in data['records'] if r['frame'] == 73)
            entry = frame['views'][view]
            image_path = root/entry['image']
            if sha(image_path) != entry['sha256']: raise ValueError('Stale comparison PNG')
            with Image.open(image_path) as image:
                canvas.paste(image.convert('RGB'), (col*480, row*508+28))
            draw.text((col*480+8, row*508+5), f'{label} | {view} | 1.20s', font=font, fill=(28,28,28))
            pins.append(record(image_path))
    path = REVIEW/'press_comparison_r21_r22.png'
    canvas.save(path)
    return {'media': record(path), 'source_images': pins, 'scope': 'Same camera, materials, light, time and size; empty R22 shovel versus R21 illustrative soil.'}


def diagnostic_sheet():
    root=OUT/'diagnostic_B'
    data=json.loads((root/'render_manifest.json').read_text())
    frames=(1,19,73,101,118,163)
    views=('front','right','front34')
    canvas=Image.new('RGB',(840,310*len(frames)),(219,217,209))
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
    for row,frame in enumerate(frames):
        item=next(r for r in data['records'] if r['frame']==frame)
        for col,view in enumerate(views):
            image_path=root/item['views'][view]['image']
            if sha(image_path)!=item['views'][view]['sha256']: raise ValueError('Stale diagnostic PNG')
            with Image.open(image_path) as image:
                canvas.paste(image.convert('RGB').resize((280,280),Image.Resampling.LANCZOS),(col*280,row*310+30))
            draw.text((col*280+5,row*310+7),f"{view} | shield hidden | {item['t']:.2f}s",font=font,fill=(28,28,28))
    path=REVIEW/'arms_unobstructed_r22.png'
    canvas.save(path)
    return record(path)


def main():
    REVIEW.mkdir(parents=True, exist_ok=True)
    checks = json.loads((OUT/'reopened_B.json').read_text())
    if not checks['mechanical_checks_passed']: raise ValueError('Mechanical checks failed')
    candidate = OUT/'hoplite_arm_drive_r22.blend'
    if sha(candidate) != checks['candidate_sha256']: raise ValueError('Candidate changed after checks')
    reports = [receipt(OUT/'reopened_B.json', 'reopened_checks.json'),
               receipt(OUT/'review_B/render_manifest.json', 'render_manifest.json'),
               receipt(OUT/'diagnostic_B/render_manifest.json', 'diagnostic_render_manifest.json'),
               receipt(OUT/'inspection_B/inspection_manifest.json', 'inspection_manifest.json')]
    # The media receipt already lives in review; make its path strings portable.
    path = REVIEW/'media_manifest.json'
    media = portable(json.loads(path.read_text()))
    path.write_text(json.dumps(media, indent=2)+'\n')
    comparison = compare_press()
    diagnostic = diagnostic_sheet()
    manifest = {
        'schema': 'hoplite_arm_drive_r22_review/1', 'date': '2026-10-07',
        'state': 'PROPOSED', 'author_approved': False, 'installed': False,
        'scope': 'Focused empty-shovel approach, press, lift and exact primed recovery; soil/pry/throw choreography remains pending.',
        'candidate': record(candidate), 'fps': 60, 'duration_s': 2.7,
        'baseline': {'scene': record(H.parent/'dig_r20/out/key/p14.blend'),
                     'key': record(H.parents[1]/'review/dig_motion_r21/protected_baseline_key.json'),
                     'repaired_master': record(H.parents[1]/'sleeve_join_r1/model/hoplite_sleeve_join.blend'),
                     'tag': 'hoplite-dig-primed-v14', 'commit': '6e98a28b',
                     'approved_detail': 'Primed pose only; both full contact matrices and all fingers preserved.'},
        'recipe_inputs': [record(H/n) for n in ('cycle.json', 'build_cycle.py', 'arm_solver.py', 'validate_cycle.py', 'render_review.py', 'assemble_review.py', 'inspect_frames.py', 'package_review.py')],
        'reports': reports,
        'references': [record(H/'reference'/n) for n in ('r21_world_relative_audit.json', 'r22_world_relative_audit.json', 'r22_native_mesh_audit.json', 'motion_review.md', 'motion_review_r22.md')],
        'media': [record(REVIEW/n) for n in ('dig_arm_drive_r22_multiview.gif', 'dig_arm_drive_r22_phases.png', 'dig_arm_drive_r22_hand_strips.png')],
        'comparison': comparison,
        'unobstructed_diagnostic': diagnostic,
        'checks': {'full_and_half_samples': checks['sample_count'],
                   'full_grip_position_m': checks['maxima']['full_hand_position_error_m']['value'],
                   'half_grip_position_m': checks['maxima']['half_hand_position_error_m']['value'],
                   'mesh_phase_sample_crossing_pairs': checks['mesh_triangle_crossing_pairs'],
                   'original_assets_rest_fingers_feet_loop_preserved': True},
        'observations': [
            'Right elbow stays137.91 degrees at preparation; unfolds to105.41 during descent, then110.51 at press. Final6cm lowering refolds3.95 degrees from approach.',
            'Press right-arm residual after torso carriage is13.05cm versus4.16cm in R21; pelvis drop13cm versus25cm.',
            'Right fist remains close to helmet; evaluated eye-center distance22.62cm versus27.02cm in R21. Do not claim increased face separation.',
            'Shaft pitch changes47 to60 degrees and looks steeper in side view; author arm/angle review remains pending.',
            'Mesh phase checks retain source under-cuirass joins and additional preparation contact; inspected production pixels do not show an exposed sleeve gap.',
        ],
        'shared_animation_status': 'R21 full bank rejected with its motion; R22 is an arm study and is not an approved shared dig bank.',
        'installed_dig_fill': 'B4',
        'source_files_saved': False,
    }
    (REVIEW/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print('R22_PACKAGE_DONE', json.dumps({'candidate': manifest['candidate'], 'manifest': record(REVIEW/'manifest.json')}))


if __name__ == '__main__': main()

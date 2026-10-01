"""Package a Quaternius-derived run candidate at explicit review timing with the current look."""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import atlas_gif
from package_alert import compact_bands, gif_sequence

REPO = Path(__file__).resolve().parents[4]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def arm_comparison(frames, out):
    """Matched complaint-focused pose, whole arm visible with shield hidden."""
    canvas = Image.new('RGB', (1120, 790), '#20252b')
    draw = ImageDraw.Draw(canvas)
    receipts = {}
    for col, facing in enumerate((3, 1, 2)):
        pair, boxes = [], []
        for name in ('arm_before', 'arm_after'):
            root = frames / name
            clip = json.loads((root / 'clip.json').read_text())
            assert clip['diagnostic_hidden_shield']
            (out / f'clip_{name}.json').write_bytes((root / 'clip.json').read_bytes())
            receipts.setdefault(name, {'clip_sha256': sha(root / 'clip.json'), 'source': clip['source'], 'images': {}})
            for suffix in ('.png', '_raw_m.png'):
                path = root / f'p04_f{facing}{suffix}'
                receipts[name]['images'][path.name] = sha(path)
            beauty = Image.open(root / f'p04_f{facing}.png')
            mask = Image.open(root / f'p04_f{facing}_raw_m.png')
            pair.append(atlas_gif.tinted(beauty, mask, atlas_gif.TEAMS['red']))
            boxes.append(beauty.convert('RGBA').getchannel('A').getbbox())
        box = (min(b[0] for b in boxes) - 8, min(b[1] for b in boxes) - 8,
               max(b[2] for b in boxes) + 8, max(b[3] for b in boxes) + 8)
        for row, image in enumerate(pair):
            crop = image.crop(box)
            crop.thumbnail((350, 345))
            canvas.paste(crop, (col * 370 + (370 - crop.width) // 2, row * 385 + 35))
            label = 'Before' if row == 0 else 'Lower carry'
            view = ('front', 'right side', 'three-quarter')[col]
            draw.text((col * 370 + 15, row * 385 + 10), f'{label} / {view}', fill='white', font=atlas_gif.font(16))
    draw.text((15, 772), 'Diagnostic: shield hidden in both views; same phase, camera and lighting.', fill='white')
    canvas.save(out / 'hoplite_run_arm_before_after.png')
    return receipts


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--frames', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--source', default='run_candidate/run.json')
    p.add_argument('--cycle-ms', type=int, default=670)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    inputs = {}
    for name in ('native', 'native_x', 'close', 'close_x', 'proof'):
        root = args.frames / name
        clip = json.loads((root / 'clip.json').read_text())
        assert clip['source']['source'] == args.source
        assert clip['config'].endswith('sleeve_match/sprite_config.candidate.json')
        assert sha(REPO / clip['config']).upper() == clip['config_sha256']
        assert sha(Path(clip['base'])).upper() == clip['base_sha256']
        assert sha(REPO / 'art/hoplite/actions' / clip['source']['source']) == clip['source']['sha256']
        assert clip['helmet_flag']['applied']
        override = clip['sleeve_colour_override']
        assert override['geometry_pose_sha256_before'] == override['geometry_pose_sha256_after']
        assert override['geometry_and_source_material_unchanged']
        images = {}
        for entry in clip['frames']:
            for suffix in ('.png', '_raw_m.png'):
                path = root / (entry['key'] + suffix)
                with Image.open(path) as image:
                    image.load()
                    assert image.getbbox() is not None
                    if suffix == '.png':
                        box = image.convert('RGBA').getchannel('A').getbbox()
                        assert box and box[0] > 0 and box[1] > 0 and box[2] < image.width and box[3] < image.height, path
                images[path.name] = sha(path)
        inputs[name] = {'clip_sha256': sha(root / 'clip.json'),
                        'frame_count': len(clip['frames']), 'images': images}
        (args.out / f'clip_{name}.json').write_bytes((root / 'clip.json').read_bytes())

    # Source donor: 20 frames at 30 fps, sampled into 32 poses.
    # Explicit review clock; no in-game run clock exists yet.
    phases = [entry for i in range(16) for entry in (i, f'{i}x')]
    sequence = gif_sequence(phases, [args.cycle_ms / 32] * 32, 'run preview')
    seqfile = args.out / 'sequence.json'
    seqfile.write_text(json.dumps(sequence, indent=2) + '\n')
    atlas_gif.with_bands = compact_bands

    def assemble(root, name, scale, extra=()):
        sys.argv = ['atlas_gif.py', '--frames', str(args.frames / root),
                    '--out', str(args.out), '--name', name, '--title', f'Hoplite run / current look / {args.cycle_ms} ms preview cycle',
                    '--scale', str(scale), '--still-phase', '4', *extra]
        atlas_gif.main()

    for root, name, scale in (('native', 'hoplite_run_native', 2), ('close', 'hoplite_run_close', 2)):
        assemble(root, name, scale, ['--sequence', 'walk', '--x-frames', str(args.frames / (root + '_x')),
                                   '--sequence-file', str(seqfile)])
    # Eight-facing proof sheets, using only the two stride extremes.
    for phase in (4, 12):
        assemble('proof', f'hoplite_run_proof_p{phase:02d}', 1,
                 ['--facing-sheet', str(phase), '--still-phase', str(phase), '--stills-only'])
    diagnostic = arm_comparison(args.frames, args.out) if (args.frames / 'arm_after').exists() else {}
    media = {}
    for path in sorted(args.out.glob('*.gif')):
        with Image.open(path) as image:
            duration = 0
            for i in range(image.n_frames):
                image.seek(i)
                image.load()
                duration += image.info['duration']
            assert image.n_frames == 32 and duration == args.cycle_ms
            assert path.stat().st_size < 4_500_000
            media[path.name] = {'sha256': sha(path), 'frames': image.n_frames,
                                'duration_ms': duration, 'bytes': path.stat().st_size}
    for path in sorted(args.out.glob('*.png')):
        with Image.open(path) as image:
            image.load()
        media[path.name] = {'sha256': sha(path), 'bytes': path.stat().st_size}
    donor = REPO / 'art/shared_humanoid/assets/UAL1_Standard.glb'
    data = donor.read_bytes()
    length, kind = struct.unpack_from('<II', data, 12)
    assert kind == 0x4E4F534A
    document = json.loads(data[20:20 + length])
    assert 'Sprint_Loop' in [a['name'] for a in document['animations']]
    candidate = (REPO / 'art/hoplite/actions' / args.source).parent
    source = json.loads((candidate / 'run.json').read_text())
    assert source['fps'] == 30
    assert source['actions']['Hoplite_Run']['frames'][-1] == source['meta'].get('preview_cycle_ms', 1000 * 20 / 30) * 30 / 1000
    assert source['meta'].get('preview_cycle_ms', 670) == args.cycle_ms
    # Quaternions can differ in norm or sign while representing the same rotation.
    seam_degrees = []
    for values in source['actions']['Hoplite_Run']['rotation_quaternion'].values():
        a, b = values[0], values[-1]
        denom = math.sqrt(sum(v*v for v in a) * sum(v*v for v in b))
        dot = abs(sum(x*y for x, y in zip(a, b)) / denom)
        seam_degrees.append(math.degrees(2 * math.acos(min(1.0, dot))))
    assert max(seam_degrees) < 0.001, 'continuous run must close on its first orientation'
    assert all(v[0] == v[-1] for v in source['actions']['Hoplite_Run']['location'].values())
    assert sha(candidate / 'build.py') == source['meta']['builder_sha256']
    checks = json.loads((candidate / 'checks.json').read_text())
    assert checks == source['meta']['checks']
    assert checks['pelvis_vertical_range_mm'] <= 80
    assert checks['feet']['planted_drift_mm'] <= 1
    assert all(checks['feet']['plants'][s] for s in 'lr')
    if 'protected_motion' in checks:
        baseline_path = candidate.parent / 'run.json'
        baseline = json.loads(baseline_path.read_text())
        assert sha(baseline_path) == checks['protected_motion']['baseline_sha256']
        assert source['digit_pose_wxyz'] == baseline['digit_pose_wxyz']
        for action, rows in source['actions'].items():
            for channel in ('rotation_quaternion', 'location'):
                for bone, values in rows[channel].items():
                    if values != baseline['actions'][action][channel][bone]:
                        assert channel == 'rotation_quaternion' and bone in ('upperarm_r', 'lowerarm_r', 'hand_r')
    receipt = {'schema': 'hoplite_run_review/1', 'inputs': inputs, 'media': media, 'arm_diagnostic': diagnostic,
               'helper_sha256': {path: sha(REPO / path) for path in (
                   'art/hoplite/actions/b1_common.py', 'art/hoplite/actions/b2_common.py',
                   'art/hoplite/actions/b3_common.py', 'art/hoplite/actions/b3_jog.py',
                   'art/hoplite/actions/b3_walk.py', 'art/hoplite/sprites/render_sprites.py',
                   'art/hoplite/gear/helmet_metal.py', 'art/hoplite/gear/sleeve_colour.py',
                   'art/hoplite/review/tools/atlas_clip.py', 'art/hoplite/review/tools/atlas_gif.py',
                   'art/hoplite/review/tools/package_alert.py', 'art/hoplite/review/tools/package_run.py')},
               'donor': {'file': 'art/shared_humanoid/assets/UAL1_Standard.glb',
                         'sha256': sha(donor), 'action': 'Sprint_Loop',
                         'source_url': 'https://quaternius.com/packs/universalanimationlibrary.html',
                         'license': 'CC0 1.0 Universal',
                         'license_sha256': sha(donor.parent / 'LICENSE_AnimationLibrary.txt')},
               'candidate': {'builder_sha256': sha(candidate / 'build.py'),
                             'shared_builder_sha256': sha(REPO / 'art/hoplite/actions/b3_walk.py'),
                             'checks_sha256': sha(candidate / 'checks.json'),
                             'continuous_endpoint_orientation_difference_deg_max': max(seam_degrees),
                             'checks': checks},
               'cadence': {'donor_frames': 20, 'donor_fps': 30, 'source_cycle_ms': 1000 * 20 / 30,
                           'gif_cycle_ms': args.cycle_ms,
                           'playback_rate_relative_to_donor': (1000 * 20 / 30) / args.cycle_ms,
                           'status': 'review timing; no installed run or measured travel match'}}
    (args.out / 'review_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('Verified', sum(v['frame_count'] for v in inputs.values()), 'beauty/mask pairs,',
          len(media), 'review files, and', args.cycle_ms, 'ms run loops.')


if __name__ == '__main__':
    main()

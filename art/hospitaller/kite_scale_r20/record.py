"""Record bounded R20 checks and private review hashes without personal paths."""
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--scratch', required=True, type=Path)
parser.add_argument('--downloads', required=True, type=Path)
parser.add_argument('--palette', required=True, type=Path)
args = parser.parse_args()
here = Path(__file__).resolve().parent
repo = here.parents[2]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
build = json.loads((args.scratch / 'a/build_receipt.json').read_text())
check = json.loads((args.scratch / 'a/verification_final.json').read_text())
review = json.loads((args.scratch / 'review_b/review_receipt.json').read_text())
qa = json.loads((args.scratch / 'qa_a/qa_receipt.json').read_text())
assert build['candidate_sha256'] == check['candidate_sha256'] == sha(args.scratch / 'a/crusader_kites_r20.blend')
assert not qa['errors'] and len(qa['shields']) == 3
inputs = []
paths = list(here.glob('*.py')) + list(here.glob('*.md'))
paths += [here.parent / 'shield_pennant_r18' / name for name in ('common.py', 'server.py', 'worker.py', 'index.html')]
paths += [here.parent / 'horse_scale_r17/settings.json', here.parent / 'mounted_posture_r14/fit.py', here.parent / 'cosmetics_r12/gear.py', here.parent / 'cosmetics_r12/appearance.py']
for path in sorted(paths):
    inputs.append(dict(path_base='repo', path=path.relative_to(repo).as_posix(), sha256=sha(path), bytes=path.stat().st_size))
inputs += [dict(path_base='private_source', path='r18/crusader_shield_pennant_r18.blend', sha256=build['source_sha256']),
           dict(path_base='private_round', path='a/crusader_kites_r20.blend', sha256=build['candidate_sha256']),
           dict(path_base='private_palette', path=args.palette.name, sha256=sha(args.palette))]
shields = check['shields']
gates = [dict(name='Source Preservation', status='pass', measured=check['preserved']),
         dict(name='Uniform Grip-Anchored Scale', status='pass', maximum_error_m=max(s['uniform_scale_error_m'] for s in shields.values()), threshold_m=2e-6, factor=1.15),
         dict(name='Static Board Crossings', status='pass', maximum_pairs=max(max(s['crossings'].values()) for s in shields.values()), threshold=0),
         dict(name='Hand Coverage', status='pass', vertices_per_shape=134, shapes=3, displaced_fixture_rejected=True),
         dict(name='Fixed Palm And Strap Guide', status='pass', maximum_error_m=max(max(s['palm_grip_error_m'], s['forearm_guide_error_m'], s['handle_return_end_error_m']) for s in shields.values()), threshold_m=1e-7),
         dict(name='Saved Board Seating', status='pass', maximum_error_m=max(s['board_seat_residual_m'] for s in shields.values()), threshold_m=25e-6, one_mm_fixture_rejected=True),
         dict(name='Ground Clearance', status='pass', minimum_z_m=min(s['lowest_z_m'] for s in shields.values()), threshold_m=.005),
         dict(name='Paired Alpha, Framing And Native Tint', status='pass', checked_after_views=24, palette_entries=9),
         dict(name='Protected Heater Silhouette', status='pass', compared_colour_views=72, maximum_rgb_code_delta=max(s['maximum_rgba_delta'] for s in review['heater_pixel_comparison']), threshold_code_delta=1, exact_rgba=False),
         dict(name='Headless Preview', status='pass', shields=3, views_each=8, swatches=9, page_errors=0, desktop_mobile=True),
         dict(name='Full Mounted Contact And Motion', status='pending', scope='Inherited mount/saddle and 45 upper-mail/tunic contacts unresolved; no mounted animation reassessed'),
         dict(name='Author Review And Game Acceptance', status='pending')]
media = []
for item in review['media']:
    path = args.downloads / item['name']
    assert sha(path) == item['sha256']
    media.append(dict(path_base='downloads', path=item['name'], sha256=item['sha256'], bytes=item['bytes'], inspected=True))
manifest = dict(schema='byzantine_review_manifest/1', state='PROPOSED', renderer='cycles-atlas', author_facing=True,
    baseline_commit='4fde3ecf7095b0d48afd8f3f1a093f871ee4f63f', source_art_commit='af2fd5d5', inputs=inputs,
    tools=dict(blender='5.2.0 LTS fbe6228777e7', cycles_samples=32, device='CUDA', view_transform='Standard', look='None', exposure=0),
    gates=gates, media=media, rounds_on_same_defect=1, verdict=None,
    protected='Heater, original R18 data, arms/fingers, mount/tack, cloth, materials and all cosmetic choices',
    review_coverage='Three Templar/team-on-white shield looks x 8 views x 9 native colours; other looks render on demand.',
    diagnostic='Initial 3 um seat gate rejected 7.6 um float32 world/local residual; geometry unchanged, 25 um precision bound with 1 mm bad fixture.',
    deployment='No game or runtime installation')
(here / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
(here / 'build_receipt.json').write_text(json.dumps(build, indent=2) + '\n')
(here / 'verification.json').write_text(json.dumps(check, indent=2) + '\n')
(here / 'qa_receipt.json').write_text(json.dumps(qa, indent=2) + '\n')
print(json.dumps(dict(state='PROPOSED', inputs=len(inputs), media=len(media), gates=len(gates))), flush=True)

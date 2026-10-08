"""Emit bounded path-free receipts after actual scene and media review."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument('root', type=Path)
p.add_argument('--reviewed', action='store_true', required=True)
p.add_argument('--render', default='review-no-cache')
p.add_argument('--media', default='media-no-cache')
a = p.parse_args()
read = lambda name: json.loads((a.root / name).read_text())
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
build, bake, audit, preservation = [read(n + '.json') for n in ('build', 'bake', 'audit', 'preservation')]
render = read(a.render + '/render.json')
media = read(a.media + '/media.json')
helmet_pixels = read(a.render + '/helmet_pixels.json')
assert helmet_pixels['passed'] and len(helmet_pixels['samples']) == 156
fix = read('display_fix.json')
material_inputs = read('material_inputs.json')
assert material_inputs['passed']
candidate = sha(a.root / 'foot_shield_frozen.blend')
assert all(r['candidate_sha256'] == candidate for r in (bake, audit, preservation, render, media, fix, material_inputs))
assert preservation['status'] == 'PASS original assets'
assert render['complete_action'] and len(render['frames']) == 39
assert len(media['checks']) == 156 and min(c['margin'] for c in media['checks']) >= 8
assert audit['native_to_frozen_coordinate_error'] < .00001
assert audit['max_sword_nonhand_crossings'] == 0
for name, info in media['files'].items():
    assert sha(a.root / a.media / name) == info['sha256']
grips = read('grips/render.json')
assert grips['candidate_sha256'] == candidate and grips['grip_detail_only']
for report, name in ((audit, 'audit.json'), (preservation, 'preservation.json'),
                     (bake, 'bake.json'), (fix, 'display_fix.json')):
    (HERE / name).write_text(json.dumps(report, indent=2) + '\n')
(HERE / 'helmet_pixels.json').write_text(json.dumps(helmet_pixels, indent=2) + '\n')
(HERE / 'material_inputs.json').write_text(json.dumps(material_inputs, indent=2) + '\n')
manifest = dict(status='PARTIAL ready-idle study; author review pending',
    candidate=dict(private_trial='hospitaller-foot-shield-r1/e', file='foot_shield_frozen.blend', sha256=candidate),
    sources=dict(standing_sha256=build['source_sha256'], cosmetics_sha256=build['cosmetics_sha256'],
        original_grip_sha256='33a90ffdae59c865b3dfb8d6999162fa5a8af2b285bde30756c778b8def84b93',
        donor_sha256=build['donor_sha256'], donor_action=build['donor_action'],
        donor='CC0 Quaternius UAL2, art/shared_humanoid/assets/UAL2_Standard.glb'),
    frames=build['frames'], fps=30, appearance=build['appearance'],
    simulation=bake['metrics'], wind=bake['wind'], media=media['files'], native_team_rgb=media['native_team_rgb'],
    original_sources_unchanged=True, install_changed=False,
    open=['Garment/body and shield/mantle contacts', 'Nonmatching cloth loop endpoint',
          'Author equipment/stance review', 'All attacks and recovery', 'Other required actions and alternate shields',
          'Sprite export and cloakless native replacement', 'Runtime and in-game acceptance'])
(HERE / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
coverage = dict(candidate_sha256=candidate, reviewer='Sol (Codex), self-review', author_verdict='pending',
    donor_review='Actual complete donor overview, five angles at six phases; UAL1 and UAL2 auditioned separately',
    production_review=dict(views=render['views'], frames=render['frames'], all_decoded_phases_opened=True,
        passes=['Cycles production materials', 'Native team-coverage emission mask'],
        native_team_rgb=media['native_team_rgb'], minimum_alpha_margin=min(c['margin'] for c in media['checks']),
        gif_frames=39, decoded_gif_equals_encoded_frames=True, persistent_data=render['persistent_data'],
        helmet_pixel_regression=helmet_pixels['passed']),
    grips=dict(views=grips['views'], frame=grips['frames'][0], opened=True,
               scope='First-pose rigid equipment and closed-finger fit; not full-loop finger enclosure',
               limitations=['Shield back view occluded by mantle; right view shows handle grasp',
                            'Forearm strap fit remains a separate contact review']),
    numerical_checks='See audit.json and preservation.json for actual sampled checks and exclusions',
    production_quality='NOT certified: contacts and cloth loop seam remain',
    export=False, runtime=False, installed=False, live_game=False)
(HERE / 'review_coverage.json').write_text(json.dumps(coverage, indent=2) + '\n')
print(json.dumps(dict(candidate_sha256=candidate, media=media['files'], status=manifest['status'])))

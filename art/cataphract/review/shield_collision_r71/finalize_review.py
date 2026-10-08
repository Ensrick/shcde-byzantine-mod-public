"""Seal exact native review evidence after a human/agent inspects all six clips.

This records self-review, never author approval. It cannot infer visual quality
from physics, hashes or rendering completion. Run only after inspection.
"""
from pathlib import Path
import argparse
import hashlib
import json
from PIL import Image

H = Path(__file__).resolve().parent
R = H.parents[3]
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/shield_collision_r71')
p = argparse.ArgumentParser()
p.add_argument('--visual-reviewed', action='store_true')
args = p.parse_args()
assert args.visual_reviewed, 'Full decoded media must be visually inspected first'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

evidence = {}
for shape in ('round', 'teardrop'):
    scene = json.loads((H / (shape + '_scene_receipt.json')).read_text(encoding='utf-8'))
    checks = json.loads((H / (shape + '_saved_checks.json')).read_text(encoding='utf-8'))
    media = json.loads((H / (shape + '_media_receipt.json')).read_text(encoding='utf-8'))
    assert sha(Path(scene['scene'])) == scene['sha256'] == checks['candidate_sha256']
    assert sha(Path(scene['source'])) == scene['source_sha256']
    assert sha(Path(scene['native_physics_raw'])) == scene['native_physics_raw_sha256']
    assert checks['original_assets_materials_rig_poses_evaluated_body_preserved']
    assert checks['contact_sample_count'] == 385 and not checks['contact_failures']
    assert set(media) == {'game', 'right', 'opposite'}
    sheets = []
    for view, receipt in media.items():
        assert sha(H / receipt['path']) == receipt['sha256']
        with Image.open(H / receipt['path']) as gif:
            assert gif.n_frames == 97 and gif.size == (480, 480)
            for i in range(97):
                gif.seek(i)
                assert gif.info['duration'] == 50
        for block in range(4):
            path = W / shape / 'decoded_audit' / (view + '_' + str(block) + '.jpg')
            assert path.is_file()
            sheets.append({'path': str(path), 'sha256': sha(path)})
    evidence[shape] = {
        'scene_sha256': scene['sha256'],
        'saved_checks': shape + '_saved_checks.json',
        'media': media,
        'inspected_decoded_audit_sheets': sheets,
        'poses_checked': 385,
        'decoded_frames_reviewed': 291,
        'minimum_rendered_shield_floor_z_m': checks['minimum_shield_z_m'],
    }

review = {
    'status': 'PROPOSED; self-review complete; author verdict and attachment choice pending',
    'reviewer': 'Sol (ChatGPT Codex, Cataphract chat)',
    'method': 'Native saved-file full fall, 97 decoded phases in each of three fixed views per candidate; every decoded audit tile inspected. Numerical checks are separate evidence.',
    'attachment': 'Proposed shield release at frame 15; not a strapped-shield result',
    'observations': [
        'Mounted entry is retained. Released shields move clear of the original rider, tumble and settle on the ground.',
        'No obvious shield/body or floor clipping observed in the inspected views; exact sampled actual-surface checks also passed.',
        'The larger teardrop travels farther than the round shield. Release timing, distance and weight require the author visual verdict.',
        'Original body and fists, whole fall, cloth, lance, horse arrow, blood and materials are protected by the saved-file comparison.',
        'Final rendered phases show the actual solver result. Tiny late solver drift is retained rather than hidden by an early hold.',
    ],
    'evidence': evidence,
    'review_recipe_sha256': {str(path.relative_to(R)).replace('\\', '/'): sha(path)
        for path in [H / 'render.py', H / 'compose.py', H / 'check_candidate.py',
                     H / 'contact_geometry.py', R / 'art/tools/gear_kit.py',
                     R / 'art/hoplite/sprites/render_sprites.py',
                     R / 'art/hoplite/sprites/sprite_config.json']},
    'coverage': 'Floral round and white-chevron teardrop. All seven round designs have identical measured physical surfaces; nine teardrop appearances form five geometry groups. Other teardrop groups have not received their own motion review.',
    'limitations': [
        'Self-review is not independent or author approval.',
        'No continuous collision or containment proof; tests sample integer/half-frame actual triangle surfaces.',
        'A 2 mm floor tolerance is declared; the teardrop lowest referenced surface is about 0.56 mm below the floor.',
        'A strapped alternative would need coupled arm/attachment changes, not simply a fixed hand tether.',
        'No sprite export, runtime binding, game installation or in-game acceptance in this change.',
    ],
    'installed': False,
}
(H / 'visual_review.json').write_text(json.dumps(review, indent=2) + '\n', encoding='utf-8')
print('Verified exact sources, scenes, raw physics, six GIFs and 24 inspected audit sheets.')

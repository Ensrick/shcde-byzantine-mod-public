"""Record root's actual completed frame-sheet/still inspection, not acceptance."""
from pathlib import Path
import json
import sys
OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN / 'media_review'))
from media_common import OUT, ROOT, sha, read_json, VIEWS

media = read_json(OUT / 'MEDIA.json')
assert media['decoded_frames'] == 240 and len(media['sheets']) == 12
assert len(media['stills']) == 5
for name, digest in media['files'].items():
    assert sha(OUT / name) == digest
for name in ('quarter.png', 'rear_blue.png'):
    view = 'quarter' if name == 'quarter.png' else 'rear'
    assert sha(ROOT / ('review__' + view) / name) == media['files'][name]
resume_recipes = {sha(OWN / 'media_review' / name): name
                  for name in ('resume_render.py', 'resume_render_v2.py')}
for view in VIEWS:
    record = read_json(ROOT / ('review__' + view) / 'render.json')
    resume = record['resume_provenance']
    assert resume['resume_recipe_sha256'] in resume_recipes
    for relative, digest in resume['resume_dependencies'].items():
        assert sha(OWN.parents[3] / relative) == digest
    assert sha(resume['inherited_manifest']) == resume['inherited_manifest_sha256']
    assert resume['inherited_frames_unchanged'] and resume['native_saves'] == 0

review = {
    'status': 'SELF-REVIEW COMPLETE; AUTHOR PENDING',
    'decision': 'REVIEWABLE PROTOTYPE; NECKLINE AND LOOP OPEN',
    'reviewer': 'Root Sol; independent native audit reported separately',
    'inspection': 'Actually inspected all12 chronological decoded contact sheets and5 native stills with view_image. Sheets displayed1578x1568, stills640x720; no claim of having played video through desktop controls.',
    'candidate_sha256': media['native_sha256'],
    'actor_source_sha256': media['actor_source_sha256'],
    'media_sha256': sha(OUT / 'MEDIA.json'),
    'decoded_frames_inspected': 240,
    'views_inspected': 4,
    'sheets_inspected': 12,
    'native_frames': {'first': 240, 'last': 358, 'step': 2},
    'cloth_simulation_frames': {'first': 120, 'last': 238, 'step': 2},
    'inspected_file_sha256': {name: media['files'][name]
                             for name in media['stills'] + media['sheets']},
    'observations': {
        'quarter': 'Full figure/weapon remain in frame throughout. Compact closed-fist carry retained. Purple cloth and gold fittings stable. Cape sweeps behind legs; angular front neckline corners and upper folds require correction.',
        'right_side': 'Full stride and carry visible throughout. Cape descends behind shoulder, varies with stride and wind. Upper mantle forms a rigid-looking ledge near the neck; do not call this a finished fit.',
        'rear_quarter': 'Large red team-color surface, moving folds and lower hem. Dense upper-back wrinkles and angular hem remain. Original armor/boots stay visible as the garment moves.',
        'rear': 'Continuous visible red sheet across complete walk; lower sweep changes over the cycle, without an obvious rendered open hole. Visible upper bunching remains. Discrete native contact checks are stronger evidence of crossings than this covered view.',
        'blue': 'Same shape/light/cloth-PBR with scoped blue cape; preserved non-cape pieces remain red deliberately. This is a cloak color proof, not all-eight game acceptance.'},
    'unresolved': [
        'Actual upper cape intersects torso/neck/chest armor, including new attachment-strip contacts.',
        'End-to-start cape gap283.373mm: incomplete loop with a visible reset expected.',
        'Upper folds and angular hem are still a prototype; native physics is not proof of natural cloth quality.',
        'Other Lord actions, sprites, game installation and author acceptance remain open.'],
    'native_saves_during_media': 0,
    'export_ready': False,
    'installed': False}
target = OWN / 'VISUAL_REVIEW.json'
assert not target.exists()
target.write_text(json.dumps(review, indent=2), encoding='utf-8')
print('Recorded actual240-frame/five-still review; author pending, cloak prototype')

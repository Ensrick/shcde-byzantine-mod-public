"""Record root's completed native-render inspection; no asset modifications."""
from pathlib import Path
import hashlib
import json
import shutil

OWN = Path(__file__).resolve().parent
EXTERNAL = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32')
DOWNLOADS = Path('C:/Users/danjo/Downloads/Lord_Elbow_R32')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
media = json.loads((DOWNLOADS/'MEDIA.json').read_text())
assert media['sha256'] == 'f68c4539d51339a7e89ae5d329e9bcd19549f6c6a40c0ce7c51cafedbe063ce6'
assert sha(media['candidate']) == media['sha256']
for name, digest in media['files'].items():
    assert sha(DOWNLOADS/name) == digest
names = ['side_left.png', 'side_right.png', 'quarter_left.png',
         'quarter_right.png', 'phase284_left.png', 'phase284_right.png']
closes = {}
for name in names:
    source = EXTERNAL/'donor_fit/patch_views_v2'/name
    target = DOWNLOADS/('elbow_'+name)
    assert not target.exists()
    shutil.copyfile(source, target)
    assert sha(target) == sha(source)
    closes[target.name] = {'source': str(source), 'sha256': sha(source)}
review = {
    'status': 'ROOT VISUAL REVIEW COMPLETE; AUTHOR VERDICT PENDING',
    'candidate': media['candidate'], 'candidate_sha256': media['sha256'],
    'media_manifest': str(DOWNLOADS/'MEDIA.json'),
    'media_manifest_sha256': sha(DOWNLOADS/'MEDIA.json'),
    'reviewer': 'root', 'date': '2026-10-11',
    'inspected': {
        'views': ['quarter', 'right_quarter', 'left_side'],
        'complete_native_frames_per_view': 60, 'total_native_frames': 180,
        'native_frame_range': [240, 358], 'step': 2,
        'native_fps': 60, 'complete_action_duration_ms': 2000,
        'nine_contact_sheets': {k: v for k, v in media['files'].items() if '_frames_' in k},
        'three_full_figure_stills': {k: v for k, v in media['files'].items() if k.endswith('.png')},
        'six_closeups': closes,
        'method': 'Each of all 180 frames inspected on unscaled contact sheets using original image detail; full figure stills and six true-side/quarter/two-phase closeups inspected separately.'
    },
    'finding': 'Two fitted cloth underlayers bridge the scale elbow into the forearm cuff. The unfitted source tunic bulge is absent; no new obvious disconnect or protrusion appears during the complete reviewed carry walk.',
    'limits': [
        'Human visual inspection at render resolution is not proof of microscopic collision freedom.',
        'Narrow rear shoulder opening, source shoulder underlaps and rear trim irregularities remain outside this elbow fit.',
        'Old cape replay preserved hidden for model fitting; fresh equipped bake and other action checks still required.',
        'No game or sprite acceptance, and no whole-model author approval inferred.'
    ],
    'retouching': 'None; contact packing and GIF palette conversion only.',
    'native_preservation_verdict': 'Separate final saved audit and adjoining-surface receipts; not inferred from this review.'
}
(OWN/'VISUAL_REVIEW.json').write_text(json.dumps(review, indent=2), encoding='utf-8')
(DOWNLOADS/'VISUAL_REVIEW.json').write_text(json.dumps(review, indent=2), encoding='utf-8')
print('Recorded 180 inspected native frames, three stills and six closeups.')

"""Record authoring-agent self-review AFTER actually inspecting these images."""
from pathlib import Path
import hashlib, json, shutil

H = Path(__file__).resolve().parent
S = json.loads((H/'scene_receipt.json').read_text())
M = json.loads((H/'media_receipt.json').read_text())
F = json.loads((H/'framing_checks.json').read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert M['scene_sha256'] == F['scene_sha256'] == S['sha256']
assert len(M['inspection_sheets']) == 15 and F['samples'] == 351 and not F['failed_samples']
assert M['total_duration_ms'] == 5850 and sha(M['gif']) == M['gif_sha256']
assert sha(S['scene']) == S['sha256']
reviewed = M['inspection_sheets'] + [
    str(H/'inspect_encoded_gif_start.png'),
    str(Path(S['scene']).parent/'review/game/p193.png'),
    str(Path(S['scene']).parent/'review/opposite/p033.png'),
]
review = {
    'reviewer': 'Authoring agent self-review; not independent or author acceptance',
    'scene_sha256': S['sha256'], 'gif_sha256': M['gif_sha256'],
    'self_review_status': 'ready for author native review',
    'actually_inspected_images': {p: sha(p) for p in reviewed},
    'coverage': 'All fifteen phase sheets:97 native fall poses per each of game/right/opposite views, plus final pose and critical falling pose at full native PNG resolution and decoded GIF start.',
    'observations': [
        'Complete original lance fall and shield drop remain visually consistent with the approved source; exact original equipped geometry preservation also passes independently of the images.',
        'Original-sized arrow remains in horse front flank through fall and corpse, as in the approved arrow donor; entry is hidden from some opposing views by the intact horse/armor.',
        'Released lance and shield remain inside the native and composed frame; no new visible missing gear or arrow drift observed in sampled images.',
        'The current ruddy/gold appearance and original fall timing are retained. GIF duration is5.85s with one-second final hold; sampled numerical hold verifies no drift.',
    ],
    'real_time_playback_observed': False,
    'limitations': 'Static phase inspection and discrete geometry checks, not continuous collision/containment proof or real-time motion acceptance. Author native verdict, other palettes/loadouts, sprites and game acceptance remain separate.',
    'author_native_approval': False, 'installed': False,
}
(H/'visual_review.json').write_text(json.dumps(review, indent=2), encoding='utf-8')
L = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/varangian/_scratch/logs')
for stage in ['build', 'probe', 'arrow_donor', 'arrow_floor', 'render_bow', 'saved_verify', 'complete_review']:
    for suffix in ['.log', '.err']:
        p = L/('mam_r73_'+stage+suffix)
        if p.exists(): shutil.copy2(p, H/p.name)
print('Actual inspected native media and completed headless logs recorded')

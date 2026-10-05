"""Bind the R54 review media, scene and checks into review_receipt.json."""
import hashlib, json
from pathlib import Path
H = Path(__file__).resolve().parent; W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_headwind_r54')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
scene = json.loads((H / 'preview_scene.json').read_text(encoding='utf-8')); check = json.loads((H / 'reopen_check.json').read_text(encoding='utf-8'))
media = {p.name: {'path': str(p), 'sha256': sha(p)} for p in sorted((W / 'review').glob('*')) if p.suffix in ('.gif', '.jpg')}
frames = {v: len(list((W / 'frames' / v).glob('p*.png'))) for v in ['side', 'quarter', 'rear', 'plume_close']}
assert all(n == 64 for n in frames.values()), frames
receipt = {'status': 'PROPOSED; author 3D review pending; not installed', 'scene': scene['scene'], 'scene_sha256': scene['sha256'],
           'scene_unchanged_since_render': sha(scene['scene']) == scene['sha256'], 'loop_sha256': scene['cache_sha256'],
           'cameras': {'side': 'from the horse left, whole horse', 'quarter': 'front-right three-quarter, whole horse (same as R53)',
                       'rear': 'rear-right three-quarter from above, whole horse; straight-back motion projects to the right of the rider',
                       'plume_close': 'helmet and plume from the left'},
           'rendered_frames_per_view': frames, 'timing': '64 samples per view at 20 fps over the 3.2 s loop; native 128 frames at 40 fps + endpoint',
           'media': media, 'reopened_scene_checks': check['summary'], 'check_scope': check['scope'],
           'not_covered': ['other loadouts, coats, shields and gold armour', 'other actions', 'sprite/carrier timing (128-frame cloth vs 32-frame carrier)', 'in-game review'],
           'agent_watched_playback': False}
(H / 'review_receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8'); print('## receipt', frames, receipt['scene_unchanged_since_render'])

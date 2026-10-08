"""Seal completed and actually inspected two-view material evidence."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
AR = HERE.parent
REPO = HERE.parents[3]
m = json.loads((HERE / 'manifest.json').read_text())
c = json.loads((HERE / 'saved_checks.json').read_text())
assert c['gates_passed'] and c['sha256'] == m['sha256']
assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest() == m['sha256']
root = Path(m['raw_render_root']) / 'review'
views = {}
for v in ('front_quarter', 'sword_side'):
    receipt = json.loads((HERE / f'{v}_receipt.json').read_text())
    assert receipt['scene_sha256'] == m['sha256'] and len(receipt['frames']) == 50
    files = [root / f'vanguard_javelin2_throw_{v}_r112.gif', root / f'all_phases_{v}_1.jpg', root / f'all_phases_{v}_2.jpg']
    views[v] = [{'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
media = {
    'sha256': m['sha256'], 'state': 'PROPOSED', 'author_review': 'pending',
    'views': views, 'renderer': 'Cycles CPU, production sprite lighting,512px/6samples',
    'timing': '50 independently decoded frames at50ms each;2500ms per full clip',
    'inspected': 'Sol self-review: all100 complete material phases across front-quarter and throwing-arm side. Two javelins at preparation; one retained spare after release. Same accepted grip, body, arm path, appearance and recovery. No new motion or grasp edits. The failed static-visibility trial is excluded.',
    'limits': c['scope']
}
(HERE / 'media_review.json').write_text(json.dumps(media, indent=2) + '\n')
m.update(status='PROPOSED visibility-only two-javelin throw; saved preservation gates and complete two-view material inspection passed; no export/install', checks='saved_checks.json', media_review='media_review.json', preview_gifs=[paths[0]['path'] for paths in views.values()])
(HERE / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n')
p = AR / 'CURRENT_REVIEW.json'
d = json.loads(p.read_text())
d['javelin_count2_throw_r112'] = {k: m[k] for k in ('scene', 'sha256', 'rig', 'action', 'kit', 'frames', 'release_frame', 'status', 'author_review', 'installed_in_game', 'native_export_migration_done', 'preview_gifs')}
d['javelin_count2_throw_r112'].update(manifest='javelin_count2_r112/manifest.json', checks='javelin_count2_r112/saved_checks.json', media_review='javelin_count2_r112/media_review.json')
p.write_text(json.dumps(d, indent=2) + '\n')
p = AR.parent / 'APPROVALS.md'
s = p.read_text()
old = next(r for r in s.splitlines() if r.startswith('| Corrected spare grip on equipped walk/sprint (R106) |'))
new = '| Corrected spare grip on equipped walk/sprint (R106) | 3D-APPROVED | animation_review/javelin_carry_r106/approval_walk.json and approval_sprint.json | Author approved corrected walk: "Good next?"; corrected sprint: "Good! Next?" (2026-10-07) | Source gait/body/fingers and corrected spare translations retained. Reduced-count coverage, native migration/export and game QA remain open. |'
s = s.replace(old, new, 1)
assert '| Two-javelin throw derivative (R112) |' not in s
s += '\n| Two-javelin throw derivative (R112) | PROPOSED | animation_review/javelin_count2_r112/manifest.json | Author verdict pending | Approved R111 complete action preserved; only spare C visibility changed in an isolated action.801 saved poses, active body/equipment curve and model/material comparisons;100 full material phases/two views inspected. Static-flag trial failed and preserved. Native count/release mapping, export and game QA open. |\n'
p.write_text(s)
p = REPO / 'PROJECT_WORK_ITEMS.json'
d = json.loads(p.read_text())
item = next(i for parent in d['deliverables'] if parent['id'] == 'U-VAN' for i in parent['items'] if i['id'] == 'U-VAN-02')
assert item['status'] == 'open'
item['evidence'] = 'R105 grip/relaxed idle, corrected-grip R106 walk/sprint, R108 attentive idle and complete R111 revised throw 3D-approved. R107 ranged-combat only; rejected R109/R110 preserved. R112 visibility-only two-javelin throw proposed after complete saved/material checks. Remaining reduced-count coverage/native export and game acceptance open.'
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
print('R112 complete two-view/count2 proposal recorded; prior source approvals preserved.')

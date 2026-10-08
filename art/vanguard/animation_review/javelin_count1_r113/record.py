"""Seal the actually inspected complete last-javelin clips; no game approval."""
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
    files = [root / f'vanguard_javelin1_throw_{v}_r113.gif', root / f'all_phases_{v}_1.jpg', root / f'all_phases_{v}_2.jpg']
    views[v] = [{'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
media = {
    'sha256': m['sha256'], 'state': 'PROPOSED', 'author_review': 'pending',
    'views': views, 'renderer': 'Cycles CPU, production sprite lighting,512px/6samples',
    'timing': '50 independently decoded frames at50ms each;2500ms per full clip',
    'inspected': 'Sol self-review: all100 material phases across front-quarter and throwing-arm side. One right-hand javelin before release; both spares hidden throughout; no remaining javelin after release. Shield grip, full body/arm path, appearance and recovery preserved from the approved R112/R111. No new joint, grasp or material edit.',
    'limits': c['scope']
}
(HERE / 'media_review.json').write_text(json.dumps(media, indent=2) + '\n')
m.update(status='PROPOSED visibility-only last-javelin throw; saved preservation gates and complete two-view material inspection passed; no export/install', checks='saved_checks.json', media_review='media_review.json', preview_gifs=[paths[0]['path'] for paths in views.values()])
(HERE / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n')
p = AR / 'CURRENT_REVIEW.json'
d = json.loads(p.read_text())
assert 'javelin_count1_throw_r113' not in d
d['javelin_count1_throw_r113'] = {k: m[k] for k in ('scene', 'sha256', 'rig', 'action', 'kit', 'frames', 'release_frame', 'status', 'author_review', 'installed_in_game', 'native_export_migration_done', 'preview_gifs')}
d['javelin_count1_throw_r113'].update(manifest='javelin_count1_r113/manifest.json', checks='javelin_count1_r113/saved_checks.json', media_review='javelin_count1_r113/media_review.json')
p.write_text(json.dumps(d, indent=2) + '\n')
p = AR.parent / 'APPROVALS.md'
s = p.read_text()
assert '| Last-javelin throw derivative (R113) |' not in s
s += '\n| Last-javelin throw derivative (R113) | PROPOSED | animation_review/javelin_count1_r113/manifest.json | Author verdict pending | Approved R112 complete action preserved; only spare B visibility changed in an isolated action, C remains hidden.801 saved poses, active curve/model/material comparisons;100 material phases/two views inspected. Native count/release mapping, export and game QA open. |\n'
p.write_text(s)
p = AR / 'GAME_STATE_CHECKLIST.md'
s = p.read_text()
old = next(r for r in s.splitlines() if r.startswith('| Javelin throw |'))
new = '| Javelin throw | 1496–1751; release phase20 | R109/R110 full motion rejected; R111 complete throw and R112 two-javelin derivative 3D-approved 2026-10-07; R113 last-javelin derivative PROPOSED after complete two-view checks | Native phase/release mapping, reduced-count kit export and game QA remain open |'
p.write_text(s.replace(old, new, 1))
p = REPO / 'PROJECT_WORK_ITEMS.json'
d = json.loads(p.read_text())
item = next(i for parent in d['deliverables'] if parent['id'] == 'U-VAN' for i in parent['items'] if i['id'] == 'U-VAN-02')
assert item['status'] == 'open'
item['evidence'] = 'R105 grip/relaxed idle, corrected-grip R106 walk/sprint, R108 attentive idle, complete R111 revised throw and R112 two-javelin derivative 3D-approved. R107 ranged-combat only; rejected R109/R110 preserved. R113 visibility-only last-javelin throw proposed after complete saved/material checks. Remaining reduced-count idle/gait/death coverage/native export and game acceptance open.'
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
print('R113 complete two-view proposal recorded; R112 author approval preserved.')

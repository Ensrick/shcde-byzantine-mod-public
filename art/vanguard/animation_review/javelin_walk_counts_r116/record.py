"""Record actual complete visual inspection and owned pending-review evidence."""
import hashlib
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
AR = HERE.parent
REPO = HERE.parents[3]
root = Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-walk-counts-r116/review')
def read(p):
    return json.loads(p.read_text(encoding='utf-8'))
def write(p, d):
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
media = {'state': 'PROPOSED', 'author_review': 'pending', 'scene_hashes': {}, 'views': {}}
for count in (2, 1):
    m = read(HERE / f'manifest{count}.json')
    checks = read(HERE / f'saved_checks{count}.json')
    assert checks['gates_passed'] and checks['sha256'] == m['sha256']
    assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest() == m['sha256']
    media['scene_hashes'][str(count)] = m['sha256']
for view in ('front_quarter', 'sword_side'):
    files = [root / f'vanguard_walk_counts_{view}_r116.gif'] + [root / f'all_phases_{view}_{i}.jpg' for i in (1, 2)]
    media['views'][view] = [{'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
media.update(timing='Both complete 40-phase walk cycles, 30fps, 1330ms GIF; decoded pixels and durations checked.',
    inspected='Sol self-review: all80 paired phases across front-quarter and throwing-arm side,160 unit poses. Approved gait, original fists, right-hand javelin and shield retained. Count2 carries one left spare; count1 carries none. No surplus prop reappears. Current appearance retained.',
    scope=checks['scope'], renderer='Production sprite lighting; Cycles CPU512px/6samples; fixed R106 walk cameras. Paired delivery scaled only.')
write(HERE / 'media_review.json', media)
p = AR / 'CURRENT_REVIEW.json'
d = read(p)
for count in (2, 1):
    m = read(HERE / f'manifest{count}.json')
    m.update(status='PROPOSED visibility-only reduced-count walk; saved preservation/visibility gates and complete material inspection passed; no export/install',
        checks=f'saved_checks{count}.json', media_review='media_review.json', preview_gifs=[media['views'][v][0]['path'] for v in media['views']])
    write(HERE / f'manifest{count}.json', m)
    key = f'javelin_count{count}_walk_r116'
    assert key not in d
    d[key] = {k: m[k] for k in ('scene', 'sha256', 'rig', 'action', 'kit', 'frames', 'status', 'author_review', 'installed_in_game', 'native_export_migration_done', 'preview_gifs')}
    d[key].update(manifest=f'javelin_walk_counts_r116/manifest{count}.json', checks=f'javelin_walk_counts_r116/saved_checks{count}.json', media_review='javelin_walk_counts_r116/media_review.json')
write(p, d)
p = AR.parent / 'APPROVALS.md'
s = p.read_text(encoding='utf-8', errors='surrogateescape')
assert '| Reduced-count walk (R116) |' not in s
s += '\n| Reduced-count walk (R116) | PROPOSED | animation_review/javelin_walk_counts_r116/manifest2.json and manifest1.json | Author verdict pending | Approved R106 walk retained, surplus spares hidden only. Saved original active curves/model/materials and 641 exact poses per candidate checked; complete paired front/side material views inspected. Sprint, native export and game QA open. |\n'
p.write_text(s, encoding='utf-8', errors='surrogateescape')
p = AR / 'GAME_STATE_CHECKLIST.md'
s = p.read_text(encoding='utf-8', errors='surrogateescape')
for prefix, new in (
    ('| Walk/run with javelin |', '| Walk/run with javelin | 0–127 / 256–383 plus x alternates | R106 corrected-grip walk and sprint 3D-approved; R116 reduced-count walk proposed after complete saved/material review | Reduced-count sprint and native migration/export remain |'),
    ('| Alert/relaxed idle with javelin |', '| Alert/relaxed idle with javelin | 984–1239 | R105/R114 relaxed full/reduced-count idles and R108/R115 attentive full/reduced-count idles 3D-approved; R107 ranged combat only; R103/R104 rejected | Native migration/export and game review remain |')):
    old = next(r for r in s.splitlines() if r.startswith(prefix))
    s = s.replace(old, new, 1)
p.write_text(s, encoding='utf-8', errors='surrogateescape')
p = REPO / 'PROJECT_WORK_ITEMS.json'
d = read(p)
item = next(i for parent in d['deliverables'] if parent['id'] == 'U-VAN' for i in parent['items'] if i['id'] == 'U-VAN-02')
assert item['status'] == 'open'
item['evidence'] = 'R105/R114 relaxed and R108/R115 attentive full/reduced-count idles, corrected-grip R106 walk/sprint and R111/R112/R113 full/reduced-count throws 3D-approved. R107 ranged-combat only; rejected R109/R110 preserved. R116 reduced-count walk proposed after complete saved/material checks. Remaining reduced-count sprint/deaths, native export and game acceptance open.'
write(p, d)
print('R116 full paired walk review recorded; R115 exact approval preserved.')

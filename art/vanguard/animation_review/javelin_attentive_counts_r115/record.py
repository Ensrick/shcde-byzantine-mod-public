"""Seal complete material inspection; retain source approvals and open game work."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
AR = HERE.parent
REPO = HERE.parents[3]
root = Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-attentive-counts-r115/review')
media = {'state': 'PROPOSED', 'author_review': 'pending', 'scene_hashes': {}, 'views': {}}
for count in (2, 1):
    m = json.loads((HERE / f'manifest{count}.json').read_text(encoding='utf-8', errors='surrogateescape'))
    checks = json.loads((HERE / f'saved_checks{count}.json').read_text(encoding='utf-8', errors='surrogateescape'))
    assert checks['gates_passed'] and checks['sha256'] == m['sha256']
    assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest() == m['sha256']
    media['scene_hashes'][str(count)] = m['sha256']
for view in ('front_quarter', 'sword_side'):
    files = [root / f'vanguard_attentive_counts_{view}_r115.gif'] + [root / f'all_phases_{view}_{i}.jpg' for i in range(1, 5)]
    media['views'][view] = [{'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
media.update(
    timing='Both full6.5-second loops:78 phases each at12fps with80/90ms GIF timing; every decoded pixel/duration checked.',
    inspected='Sol self-review: all156 matched-count phases across front-quarter and throwing-arm side,312 unit poses. Body look-around, subtle breathing, original cupped fists, shield and current metal/team materials retained; one spare for count2, no spares for count1. No surplus prop reappears; no pose or grasp changes.',
    scope=checks['scope'], renderer='Production sprite lighting; Cycles CPU512px/6samples; fixed R108 camera bank; paired previews scaled only for delivery.'
)
(HERE / 'media_review.json').write_text(json.dumps(media, indent=2) + '\n', encoding='utf-8')
p = AR / 'CURRENT_REVIEW.json'
d = json.loads(p.read_text(encoding='utf-8', errors='surrogateescape'))
for count in (2, 1):
    m = json.loads((HERE / f'manifest{count}.json').read_text(encoding='utf-8', errors='surrogateescape'))
    m.update(status='PROPOSED visibility-only reduced-count attentive idle; saved preservation/visibility gates and complete material inspection passed; no export/install', checks=f'saved_checks{count}.json', media_review='media_review.json', preview_gifs=[media['views'][v][0]['path'] for v in media['views']])
    (HERE / f'manifest{count}.json').write_text(json.dumps(m, indent=2) + '\n', encoding='utf-8')
    key = f'javelin_count{count}_attentive_idle_r115'
    assert key not in d
    d[key] = {k: m[k] for k in ('scene', 'sha256', 'rig', 'action', 'kit', 'frames', 'status', 'author_review', 'installed_in_game', 'native_export_migration_done', 'preview_gifs')}
    d[key].update(manifest=f'javelin_attentive_counts_r115/manifest{count}.json', checks=f'javelin_attentive_counts_r115/saved_checks{count}.json', media_review='javelin_attentive_counts_r115/media_review.json')
p.write_text(json.dumps(d, indent=2) + '\n', encoding='utf-8')
p = AR.parent / 'APPROVALS.md'
s = p.read_text(encoding='utf-8', errors='surrogateescape')
assert '| Reduced-count attentive idles (R115) |' not in s
s += '\n| Reduced-count attentive idles (R115) | PROPOSED | animation_review/javelin_attentive_counts_r115/manifest2.json and manifest1.json | Author verdict pending | Approved R108 full attentive idle retained; surplus spares hidden only. Complete saved active-curve/model/material comparisons and1,249 exact poses per candidate; two complete matched-count material views inspected. Remaining count/action coverage, native export and game QA open. |\n'
p.write_text(s, encoding='utf-8', errors='surrogateescape')
p = AR / 'GAME_STATE_CHECKLIST.md'
s = p.read_text(encoding='utf-8', errors='surrogateescape')
old = next(r for r in s.splitlines() if r.startswith('| Javelin throw |'))
new = '| Javelin throw | 1496–1751; release phase20 | R109/R110 full motion rejected; R111 complete throw and R112/R113 reduced-count derivatives 3D-approved 2026-10-07 | Native phase/release mapping, reduced-count kit export and game QA remain open |'
s = s.replace(old, new, 1)
old = next(r for r in s.splitlines() if r.startswith('| Alert/relaxed idle with javelin |'))
new = '| Alert/relaxed idle with javelin | 984–1239 | R103/R104 rejected; R105 corrected grip/relaxed idle and R114 reduced-count relaxed idles approved; R107 ranged combat only; R108 attentive idle approved; R115 one/two-javelin attentive idles proposed after full checks/material review | Reduced-count gait/death coverage and native migration/export remain |'
p.write_text(s.replace(old, new, 1), encoding='utf-8', errors='surrogateescape')
p = REPO / 'PROJECT_WORK_ITEMS.json'
d = json.loads(p.read_text(encoding='utf-8', errors='surrogateescape'))
item = next(i for parent in d['deliverables'] if parent['id'] == 'U-VAN' for i in parent['items'] if i['id'] == 'U-VAN-02')
assert item['status'] == 'open'
item['evidence'] = 'R105 grip/relaxed idle, corrected-grip R106 walk/sprint, R108 attentive idle, R111/R112/R113 full/reduced-count throws and R114 reduced-count relaxed idles 3D-approved. R107 ranged-combat only; rejected R109/R110 preserved. R115 one/two-javelin attentive idles proposed after complete saved/material checks. Remaining reduced-count gait/death coverage, native export and game acceptance open.'
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('R115 full matched-count material review recorded; exact R114 approval preserved.')

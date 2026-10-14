"""Freeze actual D full-motion review and preserve all trials privately."""
from pathlib import Path
import hashlib, json, shutil, zipfile
from cpu_guard import bound_current_process
bound_current_process()
H = Path(__file__).resolve().parent; R = H.parents[3]
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rec = read(H / 'forward_cuff_D_receipt.json'); check = read(H / 'forward_cuff_D_checks.json')
media = read(H / 'forward_cuff_D_media.json'); native = read(H / 'forward_cuff_D_readback.json')
assert sha(R / rec['scene']) == rec['scene_sha256'] == check['scene_sha256'] == native['scene_sha256']
assert max(check['maximum_outer_rim_to_original_hand_m'].values()) < .010
assert len(media['sheets']) == 9
for row in media['sheets'] + media['clips']: assert sha(R / row['path']) == row['sha256']
review = {'date': '2026-10-14', 'reviewer': 'Codex, single-agent actual visual review',
          'status': 'SELF-REVIEWED source-specific D forward cuff fitting; author verdict pending',
          'scene_sha256': rec['scene_sha256'], 'actually_opened_complete_decoded_pages': media['sheets'],
          'additional_actual_views': ['_work/forward_cuffs_D/comparison/after_front.png', '_work/forward_cuffs_D/comparison/after_side.png', '_work/forward_cuffs_D/comparison/after_quarter.png'],
          'observed': 'D retains original metal bracer silhouette and makes its opening meet the original glove; ordered full source thrust and recovery remain coherent. Matched views do not show the A transfer silhouette distortion. Original fist/UV/weights/actions retained by actual readback.',
          'coverage': 'All50 decoded source-time frames plus native endpoint in each of three views,153 inspected panels,201 half-phase wrist measurements. Arm diagnostics expose original/corrected wrists with shield hidden only for those images.',
          'scope': 'Existing scale/steel forward-thrust source only. No new motion, whole unit/other loadout approval, continuous collision proof or game installation.'}
(H / 'forward_cuff_D_self_review.json').write_text(json.dumps(review, indent=2) + '\n', encoding='utf8')
stage = read(H / 'CURRENT_STAGE.json'); stage['forward_cuff_trials']['C'] = 'FAILED unchanged right proximity gate33.41mm; preserved'
stage['forward_cuff_trials']['D_1e99f7be'] = 'SELF-REVIEWED source-specific actual-wrist fit: left6.03/right7.61mm across201 half phases, original hand/UV/weights/actions read back; three complete native views. Author verdict pending'
stage['next'] = 'Author review D before propagation to remaining distinct source bindings; preserve all earlier approved models/motions. Complete atlases, long-loop/variant/owner-color routing, bounded memory loading, committed installation and live acceptance remain open.'
(H / 'CURRENT_STAGE.json').write_text(json.dumps(stage, indent=2) + '\n', encoding='utf8')
with (H / 'README.md').open('a', encoding='utf8') as f:
    f.write('\n## Source-specific forward cuff fitting D\n\n'
            'During export preparation, nine older action sources were found to use different actual right-arm skin bindings. '
            'Their sampled outer cuff distances were45–75mm on the right and51mm on the left. '
            'Blind rest-coordinate transfer is not valid. Failed A/B/C files and logs remain preserved. '
            'D uses the original action’s actual hand section and smooth existing-cuff fitting, without posing or deforming its original hands. '
            'The saved D source passes201 half phases at maximum6.03/7.61mm left/right; actual source/candidate topology, UVs, all cuff weights and whole original hand read back. '
            'Nine complete decoded movie pages and matched front/side/quarter arms inspected. '
            '**SELF-REVIEWED; author verdict pending.** This is a correction proposal on an older action, not a new motion or installed unit. '
            'Review forward_cuffs_D_whole.mp4 and forward_cuffs_D_front_arms.mp4. Original R114 approval and completed rest export remain intact.\n')
paths = set(p for p in H.iterdir() if p.is_file())
for pattern in ['forward_cuffs', 'forward_cuffs_B', 'forward_cuffs_C', 'forward_cuffs_D']:
    paths.update(p for p in (H / '_work' / pattern).rglob('*') if p.is_file())
for p in (H / '_work').glob('*'):
    if p.is_file() and p.suffix in ['.log', '.err'] and ('cuff' in p.name or 'wrist' in p.name): paths.add(p)
rows = [{'path': p.relative_to(H).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(paths)]
total = sum(x['bytes'] for x in rows)
folder = Path('C:/CodexArtBackups/cataphract/production_r115') / rec['scene_sha256'][:16]; folder.mkdir(parents=True, exist_ok=True)
assert shutil.disk_usage(folder).free > total * 2 + 100_000_000
target = folder / 'forward_cuff_trials_and_review.zip'; assert not target.exists()
with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=1) as z:
    for row in rows: z.write(H / row['path'], row['path'])
with zipfile.ZipFile(target) as z:
    for row in rows: assert hashlib.sha256(z.read(row['path'])).hexdigest() == row['sha256']
(H / 'forward_cuff_backup.json').write_text(json.dumps({'path': str(target), 'zip_sha256': sha(target), 'entries': len(rows),
    'payload_bytes': total, 'all_entries_read_back': True, 'contains_failed_trials': True,
    'current_candidate_scene_sha256': rec['scene_sha256'], 'status': 'Author review pending, no installation', 'entries_manifest': rows}, indent=2) + '\n', encoding='utf8')
print('Verified current D and retained failure backup', len(rows), 'entries,', total, 'payload bytes')

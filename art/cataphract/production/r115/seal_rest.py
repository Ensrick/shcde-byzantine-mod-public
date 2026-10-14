"""Record actual complete-sheet inspection and read-back verified private backup."""
from pathlib import Path
import hashlib, json, shutil, zipfile
from cpu_guard import bound_current_process
bound_current_process()
H = Path(__file__).resolve().parent; R = H.parents[3]
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
finished = read(H / 'rest_finish_receipt.json')
assert finished['frames'] == 576 and finished['team_on_shadow_only'] == 0 and finished['maximum_raw_mask_alpha_difference'] <= 1
assert not (H / 'self_review.json').exists()
review = {'date': '2026-10-14', 'reviewer': 'Codex, single-agent visual review',
          'status': 'SELF-REVIEWED complete exported rest',
          'source_sha256': read(H / 'rest_render_receipt.json')['source_sha256'],
          'actually_opened_at_original_resolution': finished['sheets'],
          'coverage': 'All72 sampled phases in all8 native facings, nine chronological64-pose sheets;576 actual finished sprite poses over the complete original3.6s loop.',
          'observed': 'Stable rider/horse attachment, retained clear scale/helmet detail, deep red cloth, small round white-flower shield follows forearm, continuous source horse/rider/cloth motion in ordered poses, shadow present at every facing; no observed source-facing drift or frame cropping.',
          'numeric': {'native_snapshot_maximum_error_m': read(H / 'rest_geometry.json')['native_snapshot_maximum_error_m'],
                      'maximum_loop_endpoint_error_m': max(read(H / 'rest_geometry.json')['loop_endpoint_error_m'].values()),
                      'mask_alpha_maximum_difference': finished['maximum_raw_mask_alpha_difference'],
                      'minimum_shadow_only_pixels': finished['minimum_shadow_only_pixels']},
          'author_approval': 'R114 shown art approval99f700f30e retained; this is exporter self-review, not new author/game acceptance',
          'limits': 'Complete source order and eight-facing pixels inspected; no GIF playback claim, no continuous collision certification, other actions/looks/owner-color banks/runtime/install remain separate.'}
for row in finished['sheets']: assert sha(R / row['path']) == row['sha256']
(H / 'self_review.json').write_text(json.dumps(review, indent=2) + '\n', encoding='utf8')
files = set(p for p in H.iterdir() if p.is_file())
for rel in ['_work/raw/rest', '_work/finished/rest', '_work/component_proof', '_work/failures/finish_affinity_A']:
    files.update(p for p in (H / rel).rglob('*') if p.is_file())
for rel in ['_work/rest_render.log', '_work/rest_render.err', '_work/source_audit.log', '_work/source_audit.err', '_work/cuff_compatibility.log', '_work/cuff_compatibility.err', '_work/component_proof.log', '_work/component_proof.err']:
    if (H / rel).exists(): files.add(H / rel)
rows = [{'path': p.relative_to(H).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(files)]
total = sum(x['bytes'] for x in rows)
folder = Path('C:/CodexArtBackups/cataphract/production_r115') / finished['raw_manifest_sha256'][:16]
folder.mkdir(parents=True, exist_ok=True)
assert shutil.disk_usage(folder).free > total * 2 + 100_000_000
path = folder / 'approved_rest_and_preparation.zip'; assert not path.exists()
with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=1) as z:
    for row in rows: z.write(H / row['path'], row['path'])
with zipfile.ZipFile(path) as z:
    assert len(z.infolist()) == len(rows)
    for row in rows: assert hashlib.sha256(z.read(row['path'])).hexdigest() == row['sha256']
record = {'path': str(path), 'zip_sha256': sha(path), 'payload_bytes': total, 'entries': len(rows),
          'all_entries_read_back': True,
          'scope': 'Completed approved rest raw/finished sprites, source/recipe receipts, actual reviews and retained preparation/prototype/guard evidence. Original native actors retain their separate case backups; forward fitting trial native is not part of this rest archive.',
          'entries_manifest': rows}
(H / 'backup_manifest.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf8')
print('Verified rest/preparation backup:', len(rows), 'entries,', total, 'payload bytes')

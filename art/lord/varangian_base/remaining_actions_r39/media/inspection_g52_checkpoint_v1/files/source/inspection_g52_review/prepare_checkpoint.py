"""Prepare a reversible, non-launchable sanitized snapshot of owned G52 evidence."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
import sys

REPO = Path('__R39_BIND_REPO_FWD__')
MEDIA = REPO / 'art/lord/varangian_base/remaining_actions_r39/media'
WORK = Path('__R39_BIND_WORK_FWD__/media')
OUT = MEDIA / 'inspection_g52_checkpoint_v1'
PRIVATE = WORK / 'inspection_g52_checkpoint_work_v1'
parser = argparse.ArgumentParser()
parser.add_argument('--peer', type=Path, required=True)
args = parser.parse_args()
assert args.peer.is_file()
assert not OUT.exists() and not PRIVATE.exists()
OUT.mkdir(); PRIVATE.mkdir()

def digest(data): return hashlib.sha256(data).hexdigest()
roots = {
    'REPO': str(REPO), 'WORK': '__R39_BIND_WORK_FWD__',
    'BACKUP': '__R39_BIND_BACKUP_FWD__', 'LEGACY_BACKUP': '__R39_BIND_LEGACY_BACKUP_FWD__',
    'RUNTIME': '__R39_BIND_RUNTIME_FWD__',
    'BLENDER': '__R39_BIND_BLENDER_FWD__', 'USER': '__R39_BIND_USER_FWD__',
}
bindings = {}
for name, raw in roots.items():
    forward = raw.replace('\\', '/')
    for suffix, value in [('FWD', forward), ('BSL', forward.replace('/', '\\')),
                          ('ESC', forward.replace('/', '\\\\'))]:
        bindings[f'__R39_BIND_{name}_{suffix}__'] = value
replacements = sorted(bindings.items(), key=lambda p: len(p[1]), reverse=True)

def sanitize(raw):
    text = raw.decode('utf-8'); crlf = [i for i, line in enumerate(text.split('\n')) if line.endswith('\r')]
    text = text.replace('\r\n', '\n'); used = []
    for marker, value in replacements:
        if value in text:
            text = text.replace(value, marker); used.append(marker)
    assert not re.search(r'(?i)(?:c:[/\\]+users[/\\]+danjo|d:[/\\]+codexart|c:[/\\]+codexart)', text)
    return text.encode('utf-8'), used, crlf

sources = []
for relative in ['common.py', 'package.py', 'adopt_frames.py', 'pixel_guard.py',
                 'overview_v2/build.py', 'CURRENT_REVIEW.md', 'READY_COMMANDS.md', 'README.md',
                 'inspection_g52_review/check_sheet_frames.py', 'inspection_g52_review/publish_delivery.py',
                 'inspection_g52_review/prepare_checkpoint.py', 'inspection_g52_review/CASE.md']:
    sources.append((MEDIA / relative, 'files/source/' + relative))
for relative in ['check_and_freeze.py', 'FREEZE.json', 'prepare.py', 'README.md',
                 'render_missing_first_v1.py', 'run_missing_first_v2.py', 'TEST_RECEIPT.json',
                 'V1_REFUSAL_AND_V2_DERIVATION.json']:
    sources.append((MEDIA / 'inspection_missing_first_v2' / relative, 'files/missing_first_v2/' + relative))
for relative in ['launch_gate_media_v3.py', 'run_media_v3.py', 'FREEZE_V3.json',
                 'V3_DERIVATION.json', 'test_media_gate_v3.py', 'V3_TEST_RECEIPT.json']:
    sources.append((MEDIA / 'guarded_dispatch_r1' / relative, 'files/media_dispatch_v3/' + relative))
full = WORK / 'inspection_body_v6_source_v4'
hold = WORK / 'inspection_body_v6_first_pose_v4'
for original, prefix, names in [
    (full, 'files/full_bank/', ['SPEC.json', 'FREEZE.json', 'RENDER.json', 'review/MEDIA.json',
                              'review/overview_inspection_v1/OVERVIEW.json',
                              'guarded_dispatch_2f21b67d48094349a6ae1ae8ce56e5b4/COMPLETE.json',
                              'guarded_dispatch_b8ae53221ed64716a4f4a7c447608632/COMPLETE.json',
                              'review/diagnostic_sheet_cells_g52/OBSERVATIONS.json']),
    (hold, 'files/held_bank/', ['SPEC.json', 'FREEZE.json', 'RENDER.json', 'review/MEDIA.json',
                              'review/overview_inspection_hold_v1/REFUSAL.json']),
]:
    for name in names: sources.append((original / name, prefix + name))
sources.append((WORK / 'inspection_g52_delivery_v1/DELIVERY.json', 'files/delivery/DELIVERY.json'))
sources.append((args.peer, 'files/independent_pixel_review/' + args.peer.name))
for name in ['DIAGNOSTIC.md', 'compare_pixels.py']:
    source = args.peer.parent / name
    if source.is_file(): sources.append((source, 'files/independent_pixel_review/' + name))
rows = []
for source, relative in sources:
    raw = source.read_bytes(); safe, markers, crlf = sanitize(raw)
    target = OUT / relative; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(safe)
    locator, _, _ = sanitize(str(source).encode('utf-8'))
    rows.append({'path': relative, 'source_locator': locator.decode(), 'original_sha256': digest(raw),
                 'original_bytes': len(raw), 'sanitized_sha256': digest(safe), 'bindings': markers,
                 'original_crlf_line_indices': crlf, 'role': 'owned source/evidence snapshot; not a launchable'})
restore_source = REPO / 'art/lord/varangian_base/remaining_actions_r39/signature_memory/eevee_checkpoint_v1/restore.py'
(OUT / 'restore.py').write_bytes(restore_source.read_bytes())
manifest = {'schema': 'lord_r39_reversible_media_delivery_checkpoint/1', 'files': rows,
            'binding_markers': list(bindings), 'source_scene_and_images_excluded': True,
            'restorer_original_sha256': digest(restore_source.read_bytes()),
            'scope': 'G52 complete media transport, preserved historical displayed QA and independent pixel classification; author and armor/cape acceptance remain open.'}
(OUT / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
(PRIVATE / 'bindings.json').write_text(json.dumps(bindings, indent=2) + '\n', encoding='utf-8')
command = [sys.executable, '-B', str(OUT / 'restore.py'), '--bindings', str(PRIVATE / 'bindings.json')]
verified = subprocess.run(command + ['--verify-only'], capture_output=True, check=True)
restored = PRIVATE / 'restored'
subprocess.run(command + ['--out', str(restored)], capture_output=True, check=True)
assert all(digest((restored / row['path']).read_bytes()) == row['original_sha256'] for row in rows)
wrong = dict(bindings); wrong[next(key for row in rows for key in row['bindings'])] += '/wrong'
(PRIVATE / 'wrong_bindings.json').write_text(json.dumps(wrong), encoding='utf-8')
negative = subprocess.run([sys.executable, '-B', str(OUT / 'restore.py'), '--bindings',
                           str(PRIVATE / 'wrong_bindings.json'), '--verify-only'], capture_output=True)
assert negative.returncode != 0
checks = {'status': 'PASS EXACT ORIGINAL BYTE RESTORE; WRONG BINDING REFUSED',
          'files': len(rows), 'verify_exit': 0, 'fresh_restore_exit': 0,
          'every_restored_original_sha256_matches': True, 'wrong_binding_exit': negative.returncode,
          'restorer_origin_sha256': manifest['restorer_original_sha256'], 'native_launches': 0,
          'original_local_launchables_edits': 0, 'raw_images_or_scenes_in_checkpoint': 0}
(OUT / 'RECOVERY_TEST.json').write_text(json.dumps(checks, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'checkpoint': str(OUT), 'files': len(rows), 'total_source_bytes': sum(r['original_bytes'] for r in rows),
                  'recovery': checks}, indent=2))

"""Preserve completed review plus raw native passes, exact harness and failure logs."""
from pathlib import Path
import hashlib, json, shutil, zipfile, sys

H = Path(__file__).resolve().parent
R = H.parents[3]
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert read(H / 'verification.json')['status'] == 'STATIC REVIEW VERIFIED; AUTHOR VERDICT PENDING'
out = Path('C:/CodexArtBackups/cataphract/variant_palette_r113/f9f31c051c2bbdcd')
out.mkdir(parents=True, exist_ok=True)
label = sys.argv[1] if len(sys.argv) > 1 else ''
assert not label or (label.isascii() and label.isalnum())
dest = out / ('review_and_raw_evidence' + ('_' + label if label else '') + '.zip')
assert not dest.exists(), 'Keep existing backup unchanged'
files = [p for p in H.rglob('*') if p.is_file() and
         not any(x in ['bin', 'obj', '__pycache__', 'board_snapshot'] for x in p.relative_to(H).parts)
         and p.name != 'backup_manifest.json']
size = sum(p.stat().st_size for p in files)
free = shutil.disk_usage(out).free
assert free > size * 2 + 100_000_000
rows = [{'path': p.relative_to(R).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in files]
with zipfile.ZipFile(dest, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=4) as z:
    for p, row in zip(files, rows):
        z.write(p, row['path'])
with zipfile.ZipFile(dest) as z:
    assert len(z.namelist()) == len(rows)
    for row in rows:
        data = z.read(row['path'])
        assert len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256']
manifest = {'date': '2026-10-14', 'zip': dest.as_posix(), 'zip_bytes': dest.stat().st_size,
            'zip_sha256': sha(dest), 'payload_bytes': size, 'free_before_bytes': free,
            'all_entries_read_back': True, 'entries': rows,
            'scope': 'Review/scripts/raw beauty+mask+palette PNGs/exact-source harness/logs. '
                     'No duplicate native scene; approved R111 actor and all native libraries remain '
                     'unchanged at verification.json paths/hashes and existing native backups.'}
(H / 'backup_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
print(f'R113 backup read back: {len(rows)} entries, {size:,} payload bytes; {dest}')

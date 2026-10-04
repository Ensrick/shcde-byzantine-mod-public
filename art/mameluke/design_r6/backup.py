from pathlib import Path
import json, hashlib, zipfile

HERE = Path(__file__).resolve().parent
m = json.loads((HERE / 'manifest.json').read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
candidate, source = Path(m['candidate']), Path(m['source'])
assert sha(candidate) == m['candidate_sha256']
assert sha(source) == m['source_sha256']
dest = Path.home() / 'Downloads/Mameluke_Helmet_R6_2026-10-03.zip'
assert not dest.exists(), 'Do not overwrite an existing backup.'
with zipfile.ZipFile(dest, 'w', compression=zipfile.ZIP_STORED) as z:
    z.write(candidate, 'Mameluke_Snug_Helmet_R6.blend')
    z.write(source, 'source/R5_no_belt_baseline.blend')
    for p in HERE.iterdir():
        if p.is_file() and p.suffix in ('.py', '.md', '.json'):
            z.write(p, 'recipe/' + p.name)
    for p in (HERE / 'review').iterdir():
        if p.is_file():
            z.write(p, 'review/' + p.name)
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
(HERE / 'backup_receipt.json').write_text(json.dumps({
    'path': str(dest), 'sha256': sha(dest),
    'candidate_sha256': m['candidate_sha256'], 'zip_crc_verified': True
}, indent=2))
print(str(dest))

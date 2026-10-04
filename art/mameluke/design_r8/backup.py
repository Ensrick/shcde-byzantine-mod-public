from pathlib import Path
import json, hashlib, zipfile

HERE = Path(__file__).resolve().parent
m = json.loads((HERE / 'manifest.json').read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
candidate, source = Path(m['candidate']), Path(m['source'])
assert sha(candidate) == m['candidate_sha256']
assert sha(source) == m['source_sha256']
dest = Path.home() / 'Downloads/Mameluke_Dark_Metal_R8_2026-10-03.zip'
assert not dest.exists(), 'Do not overwrite an existing backup.'
with zipfile.ZipFile(dest, 'w', compression=zipfile.ZIP_STORED) as z:
    z.write(candidate, 'Mameluke_Centered_Helmet_Dark_Metal_R8.blend')
    z.write(source, 'source/R7_uniform_helmet_baseline.blend')
    z.write(HERE.parent / 'design_r6/measurements.json', 'source/head_measurements.json')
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

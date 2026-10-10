"""Fresh immutable-source fingerprints alongside the current private test."""
from pathlib import Path
import sys,json,hashlib
from datetime import datetime,timezone
root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14');out=Path(sys.argv[1])
assert out.is_dir() and not (out/'protected_sources_recheck.json').exists()
prior=json.loads((root/'resumed_protected_sources.json').read_text());assert prior['all_original_hashes_unchanged']
rows=[]
for source in prior['sources']:
    actual=hashlib.sha256(Path(source['path']).read_bytes()).hexdigest();assert actual==source['sha256']
    rows.append(dict(filename=Path(source['path']).name,sha256=actual,unchanged=True))
(out/'protected_sources_recheck.json').write_text(json.dumps(dict(recorded_at_utc=datetime.now(timezone.utc).isoformat(),
 sources=rows,all_unchanged=True,scope='Current disk hashes of approved death,R13 rest and prior diagonal sources. Not physical cloth, review or game acceptance.'),indent=2))
print('All three approved source scenes remain byte-for-byte unchanged.')

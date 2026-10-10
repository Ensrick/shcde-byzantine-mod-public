"""Freeze the completed, failed spring test; no proposal or source promotion."""
from pathlib import Path
import json, hashlib
here = Path(__file__).parent
folder = Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/refined_spring_v1')
failure = json.loads((folder/'rejection.json').read_text())
assert failure['frame'] == 130
assert failure['crossings'] == {'Lord_Helmet_Cylinder.001': 22}
assert not (folder/'Lord_Death_Unified_R14.blend').exists()
files = [p for p in folder.iterdir() if p.is_file() and
         (p.suffix in ['.json', '.npz'] or p.name.endswith('.blend') or p.name == 'effective_recipe.py')]
record = dict(state='REJECTED', case='refined_spring_v1', failure=failure,
              authorApproved=False, fullCandidateSaved=False,
              artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
              finding='Stronger elastic goals reduce clasp drift but do not prevent actual shell/helmet contact at frame130.',
              next_investigation='Independent convex core of the helmet proxy; full target/initial-shell gates before any native test.',
              scope='Private cloak study only. Approved body/action/materials and other approved clips preserved. No sprites, game export or install.')
(here/'REJECTED_REFINED_SPRING_V1.json').write_text(json.dumps(record, indent=2)+'\n')
print('Preserved spring failure at frame130,22 actual helmet intersections.')

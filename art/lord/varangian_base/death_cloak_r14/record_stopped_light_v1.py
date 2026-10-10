"""Freeze stopped incomplete mass experiment and expanded real-target gate."""
from pathlib import Path
import json,hashlib
here=Path(__file__).parent;folder=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/refined_light_v1')
stop=json.loads((folder/'stopped_owned_process.json').read_text());progress=json.loads((folder/'progress.json').read_text())
assert stop['state']=='STOPPED_INCOMPLETE' and progress[-1]['frame']==90 and sum(progress[-1]['crossings'].values())==712
assert not (folder/'Lord_Death_Unified_R14.blend').exists()
files=[p for p in folder.iterdir() if p.is_file() and (p.suffix=='.json' or p.name in ['effective_recipe.py','Lord_Death_Unified_NATIVE_SETUP.blend','refined_physical_input.npz'])]
record=dict(state='STOPPED_INCOMPLETE',case='refined_light_v1',authorApproved=False,fullCandidateSaved=False,
 stop=stop,last_warmup=progress[-1],artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
 findings='Lighter mass does not reduce warmup attachment drift; raw warmup90 has712 source body/gear crossings, clasp drift109mm. No complete fall, saved native raw or displayed thickness verdict.',
 next_candidate='refined_spring_v1',scope='Stable .05 mass retained for a separate controlled spring-stiffness test. Original approved models/actions unchanged; no sprites/export/install.')
(here/'STOPPED_REFINED_LIGHT_V1.json').write_text(json.dumps(record,indent=2)+'\n')
print('Frozen stopped incomplete low-mass experiment.')

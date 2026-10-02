import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pattern_common as c
key=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.open_mainfile(filepath=str(c.r10.CANDIDATE))
folder=c.HERE/key;folder.mkdir(exist_ok=True)
c.apply(key)
bpy.ops.wm.save_as_mainfile(filepath=str(c.candidate(key)))
manifest={'key':key,'baseline':str(c.r10.CANDIDATE),'baseline_sha256':c.h.base.sha(c.r10.CANDIDATE),'candidate_sha256':c.h.base.sha(c.candidate(key)),'pattern_material':c.MAT,'pattern_uv':c.UV,'painted_faces':178,'status':'All six round pattern adaptations shown for author exclusions; no pattern approved/excluded yet. Static material variants only; no motion, sprite or runtime integration.'}
(folder/'manifest.json').write_text(json.dumps(manifest,indent=2));print('Saved pattern',key,flush=True)

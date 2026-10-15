from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
rows={}
for key,z in SOURCES.items():
    assert sha(z['scene'])==z['sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene']);r=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    setup=json.loads(r['cataphract_arm_guard_setup']);a.controls.validate(r,setup)
    rows[key]={'scene':z['scene'],'sha256':z['sha256'],'profile':setup,'profile_sha256':a.g.digest(setup),'original_source_right_rest':{n:a.g.rest(r)[n] for n in list(setup['parents'])},'decision':'Use exact action-specific original source profile on a separately copied current-appearance action rig. Original R108 actor/profile remains present and untouched. Never widen bounds beyond the selected source or reinitialize over a trial pose.'}
write('source_profiles.json',rows)
print('## exact combat source profiles captured',[(k,v['profile']['limits_deg']) for k,v in rows.items()],flush=True)

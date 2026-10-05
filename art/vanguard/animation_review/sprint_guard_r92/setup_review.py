"""Initialize scoped review helpers before first build; never rerun over refined files."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
source=HERE.parent/'sprint_r91'
for name in ('verify.py','finish_checks.py','ground_clearance.py','render.py','compose.py','record_media.py','finish_all.py'):
 dest=HERE/name;assert not dest.exists(),dest
 dest.write_text((source/name).read_text().replace('R91','R92').replace('r91','r92'))
case=REPO/'art/reference_workflow/cases/vanguard-sprint-guard-r92/case.json'
d=json.loads(case.read_text());old=json.loads((REPO/'art/reference_workflow/cases/vanguard-sprint-r91/case.json').read_text())
d['reference']=old['reference'];d['reference']['visual_audition']+=' Original source audition inherited from R91; this round is a scoped correction, not a new donor transfer.'
d['reference']['evidence']=['../vanguard-sprint-r91/'+p if not p.startswith('D:') else p for p in d['reference']['evidence']]
d['allowed_changes']=['Only spine_01 counterpitch and left upperarm/lowerarm/hand whole-chain guarded carry, with chest-yaw damping. New complete R92 action; no timing changes.']
d['protected_details']=['Exact R91 right/sword arm local keys, pelvis/leg gait, timing and full-body secondary motion except declared torso/left-arm correction','Original hand meshes and all finger local poses; mounted sword/shield basis','All authored meshes, UVs, weights, materials/textures and guarded native rig','Accepted R90 walk and all source scene files']
d['required_views']=['front_quarter','side','rear_quarter','sword_side'];d['required_phases']=old['required_phases']
case.write_text(json.dumps(d,indent=2)+'\n')
print('R92 scope and helper initialization recorded.')

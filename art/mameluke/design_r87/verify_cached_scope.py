"""Complete the physical-anchor gate from hash-pinned actual native measurements.

diagnose_scope.py has opened and measured both saved natives, and the build has
verified the source rig (including rest bones) after reopening. Avoid repeating
three expensive scene loads just to subtract the preserved ankle origin. The
full Blender audit_anchored.py remains available to regenerate the same gate.
"""
from pathlib import Path
import json,hashlib,subprocess
H=Path(__file__).resolve().parent;R=H.parents[2]
def sha(p):
 q=hashlib.sha256()
 with Path(p).open('rb') as f:
  while b:=f.read(1048576):q.update(b)
 return q.hexdigest()
I=json.loads((H/'intake.json').read_text(encoding='utf-8'));S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
rows=json.loads((H/'scope_diagnostic.json').read_text(encoding='utf-8'))
assert sha(I['failed_scene'])==I['failed_sha256']==rows[0]['scene_sha256']
assert sha(S['scene'])==S['scene_sha256']
assert S.get('first_neck_sha256',S['scene_sha256'])==rows[1]['scene_sha256']
assert S['source_sha256']==I['source_sha256'] and S.get('inherited_outfit_checks',S['reopened_checks'])['original_rig_and_equipment_phases']==5
ref='art/mameluke/design_r86/body_inventory.json'
committed=json.loads(subprocess.check_output(['git','show','1af4f1b5:'+ref],cwd=R).decode('utf-8'))
local=json.loads((R/ref).read_text(encoding='utf-8'));assert local==committed
source_intake=json.loads((H.parent/'design_r86/intake.json').read_text(encoding='utf-8'));assert source_intake['source_sha256']==I['source_sha256']
ankles=[local['bones']['foot_'+side]['head'][1] for side in ['l','r']]
for row in rows:row['actual_preserved_ankle_y_range']=[min(ankles),max(ankles)];row['toe_relative_to_min_ankle_y']=row['source_boot_toe_mean_bind_y']-min(ankles);row['toe_relative_to_max_ankle_y']=row['source_boot_toe_mean_bind_y']-max(ankles)
assert rows[0]['visible_torso_vertices']<5994 and rows[0]['toe_relative_to_max_ankle_y']>0 and rows[0]['original_neck_continuation_faces']==0
assert rows[1]['visible_torso_vertices']==rows[1]['source_torso_vertices']==5994 and rows[1]['toe_relative_to_min_ankle_y']<0 and rows[1]['original_neck_continuation_faces']>0
neck=S.get('neck_correction_checks');assert neck and neck['wrong_tunic_collar_hidden'] and neck['new_neck_faces']==62 and neck['authentic_head_boundary_vertices']==31
result=dict(current_scene_sha256=S['scene_sha256'],current_neck_checks=neck,rows=rows,rejected_RED=True,candidate_GREEN=True,diagnostic_sha256=sha(H/'scope_diagnostic.json'),preserved_bone_inventory_sha256=sha(R/ref),coverage='Actual saved-native measurements from diagnose_scope.py; physical boot facing measured relative to original rest ankle, whose source rig is unchanged after save/reopen. All original torso components retained; current saved native hides the mistaken tunic collar and uses62 faces lofted from31 actual head-neck boundary points, original head unchanged. Cached measurement arithmetic only; not a new all-action/collision or independent visual audit.')
(H/'regression.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
(H/'verified_scope.log').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('Actual saved-native full outfit/neck/ankle-anchor RED GREEN',rows)

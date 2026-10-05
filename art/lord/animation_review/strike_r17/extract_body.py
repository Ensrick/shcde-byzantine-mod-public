"""Read isolated prior trunk/backstep poses; never copy its rejected arm motion."""
from pathlib import Path
import bpy, json, hashlib
ROOT=Path(__file__).resolve().parent;ROOT.mkdir(exist_ok=True)
OLD=ROOT.parent/'strike_r15'
data=json.loads((OLD/'targets_early_shoulder.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)==data['body_sha256']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
names=[n for n in data['allowed_body_joints'] if not n.startswith('clavicle_')]
rows=[]
for f in range(45):
 scene.frame_set(f);bpy.context.view_layer.update()
 rows.append({'frame':f,'body':{n:[list(r) for r in rig.pose.bones[n].matrix_basis] for n in names}})
(ROOT/'body_prior.json').write_text(json.dumps({'source_sha256':data['body_sha256'],'scope':'Trunk/leg/backstep prior only, no inherited arm solution; not independent human motion proof','human_reference':'KayKit original 2H_Melee_Attack_Chop, limited torso coordination; see R15 provenance','names':names,'rows':rows},indent=2))
print('## Trunk/backstep prior extracted; rejected arm motion excluded',flush=True)

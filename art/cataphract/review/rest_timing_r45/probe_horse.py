"""Inspect the installed native horse Idle before editing its head timing."""
import bpy,json,sys,math
from pathlib import Path
R=Path(__file__).resolve().parents[4]; H=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
ref=json.loads((R/'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
source=R/ref['scene']; assert c.sha(source)==ref['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source))
horse=bpy.data.objects['AnimalArmature'];action=horse.animation_data.action
names=[b.name for b in horse.data.bones if any(s in b.name.lower() for s in ['head','neck'])]
frames={}
for f in range(0,101,5):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update()
 frames[f]={n:{'basis':c.matrix(horse.pose.bones[n].matrix_basis),'quat':list(horse.pose.bones[n].matrix_basis.to_quaternion()),'head':list(horse.matrix_world@horse.pose.bones[n].head),'tail':list(horse.matrix_world@horse.pose.bones[n].tail)} for n in names}
out={'source':ref,'action':action.name,'range':list(action.frame_range),'head_chain':{n:{'parent':horse.data.bones[n].parent.name,'rest':c.matrix(horse.data.bones[n].matrix_local)} for n in names},'samples':frames}
(H/'_work').mkdir(exist_ok=True);(H/'_work/horse_native_probe.json').write_text(json.dumps(out,indent=2))
print('## horse head chain',json.dumps(out['head_chain']),flush=True)
for n in names:
 q0=horse.pose.bones[n].matrix_basis.to_quaternion()
 print('## source rotation samples',n,[(f,[round(v,4) for v in frames[f][n]['quat']]) for f in frames],flush=True)

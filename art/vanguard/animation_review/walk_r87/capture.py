"""Read-only guard pose and full-body CC0 walking arm motion capture."""
import bpy,json,sys,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pose(rig):
 return {n:[list(r) for r in p.matrix] for n,p in rig.pose.bones.items()}
m=json.loads((HERE.parent/'longer_accelerating_cut_r69/manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ac.play(rig,bpy.data.actions[m['action']]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
guard={'scene':m['scene'],'sha256':sha(m['scene']),'action':m['action'],'frame':1,'matrices':pose(rig),'rest_matrices':{n:[list(r) for r in b.matrix_local] for n,b in rig.data.bones.items()},'parents':{n:b.parent.name if b.parent else None for n,b in rig.data.bones.items()}}
bpy.ops.wm.read_factory_settings(use_empty=True)
walk=REPO/'art/vanguard/Vanguard_Actions.blend';bpy.ops.wm.open_mainfile(filepath=str(walk));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];a=bpy.data.actions['Walk_Loop_Shared_Upright'];ac.play(rig,a);rows=[]
for i in range(129):
 f=i*.25;bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();rows.append({'time':f,'matrices':pose(rig)})
record={'guard':guard,'arms':{'scene':str(walk),'sha256':sha(walk),'action':a.name,'frames':[0,32],'rows':rows,'provenance':'Quaternius UAL1 Walk_Loop CC0, retargeted to shared humanoid with upright offsets; full clip used for shoulder and elbow swing timing.'}}
(HERE/'upper_capture.json').write_text(json.dumps(record,indent=2)+'\n')
print('## Captured guard and 129 original CC0 walk samples',flush=True)
print('## Guard joints', {n:list(rig.pose.bones[n].head) for n in ('upperarm_l','lowerarm_l','hand_l')},flush=True)

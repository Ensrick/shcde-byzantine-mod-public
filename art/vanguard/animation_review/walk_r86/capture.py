"""Read-only capture: approved relaxed carry and existing complete CC0 gait."""
import bpy,json,sys,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pose(rig):
 return {n:[list(row) for row in p.matrix] for n,p in rig.pose.bones.items()}
idle=HERE.parent/'rest_idle_r37/vanguard_rest_idle_r37.blend'
im=json.loads((idle.parent/'manifest.json').read_text());assert sha(idle)==im['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(idle));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ac.play(rig,bpy.data.actions[im['action']]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
rest={'scene':str(idle),'sha256':sha(idle),'action':im['action'],'frame':1,'matrices':pose(rig),'prop_matrices':{n:[list(r) for r in bpy.data.objects[n].matrix_world] for n in ('Vanguard_Sword','Vanguard_Kite_Shield')}}
bpy.ops.wm.read_factory_settings(use_empty=True)
walk=REPO/'art/vanguard/Vanguard_Actions.blend';bpy.ops.wm.open_mainfile(filepath=str(walk));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];assert len(rig.data.bones)==65
action=bpy.data.actions['Byzantine_Walk_Carry'];ac.play(rig,action);rows=[]
for i in range(129):
 f=i*.25;bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 rows.append({'time':f,'matrices':pose(rig)})
record={'relaxed':rest,'walk':{'scene':str(walk),'sha256':sha(walk),'action':action.name,'frames':[0,32],'rows':rows,'provenance':'Byzantine_Walk_Carry, derived from Quaternius UAL1 Walk_Loop_Shared_Upright; CC0. Full pelvis/leg cycle; equipped upper-body carry adaptation.'}}
(HERE/'source_capture.json').write_text(json.dumps(record,indent=2)+'\n');print('## R86 captured relaxed carry and complete 129-pose gait; sources unchanged',flush=True)

"""Read-only waist/posture/arm diagnosis on frozen rejected R26."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,compare_preservation as cp
source=Path(bpy.data.filepath);assert cp.sha_file(source)=='9bd055efbb5cd8a95fe2385a18448a763bb57b1cf90ea504046f8a0050fcb3c6';s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];report={'source':str(source),'source_sha256':cp.sha_file(source),'objects':{},'body_bones':{},'arms':{}}
for n in ['Lord_R14_Waist_Cushion','Lord_R14_Belt','Lord_R14_Lamellar_Torso','Male_Peasant_Body']:
 o=bpy.data.objects[n];weights={}
 for v in o.data.vertices:
  for g in v.groups:weights[o.vertex_groups[g.group].name]=weights.get(o.vertex_groups[g.group].name,0)+g.weight
 report['objects'][n]=dict(parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,world=[list(r) for r in o.matrix_world],modifiers=[dict(name=m.name,type=m.type,active=m.show_viewport) for m in o.modifiers],vertices=len(o.data.vertices),bounds_raw=[np.min([v.co for v in o.data.vertices],axis=0).tolist(),np.max([v.co for v in o.data.vertices],axis=0).tolist()],weights=weights)
for n in ['pelvis','spine_01','spine_02','spine_03','Head','clavicle_l','clavicle_r']:
 if n in rig.pose.bones:
  p=rig.pose.bones[n];report['body_bones'][n]=dict(basis=[list(r) for r in p.matrix_basis],pose=[list(r) for r in p.matrix],rest=[list(r) for r in p.bone.matrix_local])
for side in ['l','r']:
 report['arms'][side]={n:list(arms.matrix_world@arms.pose.bones[n+'_'+side].head) for n in ['upperarm','lowerarm','hand']}
report['body_action']=rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None
(out/'diagnosis.json').write_text(json.dumps(report,indent=2));print('## R27 diagnosis',json.dumps({k:report[k] for k in ['body_action','arms','objects']}),flush=True)

import bpy,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
paths=[R/'art/outfits/outfit_varangian.blend',R/'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend',R/'art/varangian/review/left_fist_fit_r1/candidate_b.blend']
reports=[]
for p in paths:
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];s.frame_set(s.frame_current);bpy.context.view_layer.update();names=[b.name for b in rig.pose.bones if b.name.endswith(('_l','_r')) and b.name.startswith(('hand','thumb','index','middle','ring','pinky'))]
 data={'path':p.relative_to(R).as_posix(),'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'frame':s.frame_current,'action':rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None,'bones':{n:{'basis':[list(x) for x in rig.pose.bones[n].matrix_basis],'rest':[list(x) for x in rig.data.bones[n].matrix_local],'head':list(rig.pose.bones[n].head),'tail':list(rig.pose.bones[n].tail),'angle_degrees':rig.pose.bones[n].matrix_basis.to_quaternion().angle*57.2957795} for n in names}}
 reports.append(data);print('SOURCE',data['path'],data['frame'],data['action'],flush=True);print('LEFT',[(n,round(data['bones'][n]['angle_degrees'],1)) for n in names if n.endswith('_l')],flush=True)
(H/'NATIVE_PROBE.json').write_text(json.dumps(reports,indent=2)+'\n',encoding='utf-8')

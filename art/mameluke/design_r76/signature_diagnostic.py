from pathlib import Path
import json,sys
import bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import motion as a
bpy.ops.wm.open_mainfile(filepath=a.I['source_scene']);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.context.scene.frame_set(1);bpy.context.view_layer.update();before=a.rotation_signature(rig);bind={b.name:float(b.bone.length) for b in rig.pose.bones}
p=a.O/'Mameluke_R76_Absorbed_Lance_Gallop_Review.blend';bpy.ops.wm.open_mainfile(filepath=str(p));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.context.scene.frame_set(33);bpy.context.view_layer.update();after=a.rotation_signature(rig)
differences=[]
for n in before:
 for k in before[n]:
  if before[n][k]!=after[n][k]:differences.append({'bone':n,'field':k,'source':before[n][k],'candidate':after[n][k]})
bind_error=max(abs(float(b.bone.length)-bind[b.name]) for b in rig.pose.bones)
result={'source_scene_sha256':a.I['source_scene_sha256'],'candidate_scene_sha256':a.sha(p),'exact_signature_differences':differences,'maximum_bind_length_error':bind_error,'all_differences_are_posed_length_roundoff':all(r['field']=='length' and abs(r['source']-r['candidate'])<2e-6 for r in differences)}
(H/'signature_diagnostic.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('## signature diagnostic',result,flush=True)

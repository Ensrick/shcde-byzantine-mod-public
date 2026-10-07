"""Diagnose resampling errors without weakening protection gates."""
import bpy,json,sys,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import dense_protected as d
m=json.loads((HERE/'manifest.json').read_text());ac=d.ac;rig=bpy.data.objects[m['rig']];candidate=rig.animation_data.action
with bpy.data.libraries.load(m['source_scene'],link=False) as (available,loaded):loaded.actions=[m['source_action']]
source=loaded.actions[0];cb={(c.data_path,c.array_index):c for c in ac.channelbag(candidate).fcurves};changed={f'pose.bones["{n}"].rotation_quaternion' for n in m['changed_rotations']};worst=[]
for a in (source,candidate):
 c=ac.channelbag(a).fcurves.find('pose.bones["upperarm_l"].rotation_quaternion',index=1)
 print('## direct key probe',a.name,[tuple(p.co) for p in c.keyframe_points if 56.4<=p.co.x<=56.6],[(mo.type) for mo in c.modifiers],c.evaluate(56.5),flush=True)
for f in [1+i*.125 for i in range(801)]:
 s=d.mapped(f)
 for c in ac.channelbag(source).fcurves:
  if c.data_path in changed:continue
  a=c.evaluate(s);b=cb[c.data_path,c.array_index].evaluate(f);e=abs(a-b)
  if e>.00001:worst.append((e,f,s,c.data_path,c.array_index,a,b))
worst=sorted(worst,reverse=True)[:20];print('## worst direct channel deltas',worst,flush=True)
poses=[]
for f in sorted(set([r[1] for r in worst])):
 s=d.mapped(f);ac.play(rig,source);bpy.context.scene.frame_set(int(s),subframe=s%1);bpy.context.view_layer.update();before={p.name:(np.array(p.matrix_basis),list(p.location),list(p.scale),list(p.rotation_quaternion)) for p in rig.pose.bones}
 ac.play(rig,candidate);bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 for p in rig.pose.bones:
  if p.name in m['changed_rotations']:continue
  error=float(np.max(np.abs(np.array(p.matrix_basis)-before[p.name][0])))
  if error>.0001:poses.append({'frame':f,'bone':p.name,'basis_error':error,'source_q':before[p.name][3],'candidate_q':list(p.rotation_quaternion),'source_loc':before[p.name][1],'candidate_loc':list(p.location)})
(HERE/'protected_channel_probe.json').write_text(json.dumps({'candidate_sha256':m['sha256'],'source_sha256':m['source_sha256'],'channel_errors':worst,'pose_errors':poses,'status':'Channel diagnosis of the specified saved scene, not author approval'},indent=2)+'\n');print('## pose errors',poses[:6],flush=True)

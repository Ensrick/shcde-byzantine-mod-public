"""Calibrate from the saved body action, not transient pose-assignment matrices."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;data=json.loads((ROOT/'targets.json').read_text());assert sha(bpy.data.filepath)==data['body_sha256']
vis={o.name:o.hide_viewport for o in bpy.data.objects if o.type=='MESH'}
for n in vis:bpy.data.objects[n].hide_viewport=True
errors=[]
for row in data['frames']:
 scene.frame_set(row['frame']);bpy.context.view_layer.update()
 left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized();up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized();forward=left.cross(up).normalized()
 for s,c in row['arms'].items():
  errors.append(max(max(abs(Matrix(old)[i][j]-rig.pose.bones[n].matrix[i][j]) for i in range(4) for j in range(4)) for n,old in c['fixed_parent_pose'].items()))
  c['fixed_parent_pose']={n:[list(r) for r in rig.pose.bones[n].matrix] for n in c['fixed_parent_pose']}
  c['body_frame']={'out':list(left if s=='l' else -left),'up':list(up),'forward':list(forward)}
for n,v in vis.items():bpy.data.objects[n].hide_viewport=v
data['body_calibration']='Fresh saved-body-action playback; no transient matrix authority';data['body_calibration_max_prior_matrix_delta']=max(errors)
(ROOT/'targets.json').write_text(json.dumps(data,indent=2));print('## Saved body calibration',max(errors),flush=True)

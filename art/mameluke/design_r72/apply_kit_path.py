"""Apply the independently measured whole-kit path to the original no-slide scene."""
from pathlib import Path
import bpy,json,hashlib,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent
S=json.loads((H/'scene_receipt_glove_contact_rejected.json').read_text())
P=json.loads((H/'joint_kit_path.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['sha256']==P['source_sha256']
assert P['max_planar_offset_m']<=.06 and P['max_half_phase_step_m']<=.015
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
parts=[bpy.data.objects[n] for n in S['floor_fit']['objects']]
tracks={o.name:[] for o in parts};rows=[]
pts=P['planned_phases'];fs=[p['frame'] for p in pts]
for k in range(465):
 f=1+k/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 delta=np.array([np.interp(f,fs,[p['offset'][a] for p in pts]) for a in range(3)])
 for o in parts:
  assert o.parent is None
  tracks[o.name].append(o.location.copy()+Vector(delta))
 rows.append({'frame':f,'offset':delta.tolist()})
for o in parts:
 for k,p in enumerate(tracks[o.name]):
  o.location=p;o.keyframe_insert('location',frame=1+k/2)
 for fc in o.animation_data.action.fcurves:
  if fc.data_path=='location':
   for key in fc.keyframe_points:key.interpolation='LINEAR'
s.frame_set(1);bpy.context.view_layer.update()
out=Path(S['scene']).parent/'Mameluke_R72_Ordinary_Lance_Death_Joint_Kit_Clear_Review.blend'
assert not out.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
S.update(scene=str(out),sha256=sha(out))
S['floor_fit']['planned_planar_slide']={'maximum_m':P['max_planar_offset_m'],'max_half_phase_step_m':P['max_half_phase_step_m'],'ramp_frames':[45,73],'samples':rows,'planning_receipt':'joint_kit_path.json','scope':'Rigid intact saber/case/rings/strap translation; original body, horse, fists, released shield and lance preserved.'}
S['allowed_changes']+=' Intact hip kit follows a measured planar path, maximum50mm, after phase52; native joint obstacle checks, no hand/body or relative equipment edits.'
(H/'scene_receipt.json').write_text(json.dumps(S,indent=2),encoding='utf-8')
print('## planned intact hip kit saved',S['sha256'],flush=True)

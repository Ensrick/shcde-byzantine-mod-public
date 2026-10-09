"""Keep the intact corpse scabbard assembly beside, rather than through, the fist."""
from pathlib import Path
import bpy,json,hashlib,numpy as np
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
parts=[bpy.data.objects[n] for n in S['floor_fit']['objects']];tracks={o.name:[] for o in parts};rows=[]
for k in range(465):
 f=1+k/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();t=np.clip((f-31)/18,0,1);delta=float(.05*t*t*(3-2*t))
 for o in parts:
  assert o.parent is None
  p=o.location.copy();p.y+=delta;tracks[o.name].append(p)
 rows.append({'frame':f,'whole_kit_y_slide_m':delta})
for o in parts:
 for k,p in enumerate(tracks[o.name]):o.location=p;o.keyframe_insert('location',frame=1+k/2)
 for fc in o.animation_data.action.fcurves:
  if fc.data_path=='location':
   for key in fc.keyframe_points:key.interpolation='LINEAR'
s.frame_set(1);bpy.context.view_layer.update();out=Path(S['scene']).parent/'Mameluke_R72_Ordinary_Lance_Death_Hip_Kit_Clear_Review.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
(H/'scene_receipt_before_hilt_clearance.json').write_text(json.dumps(S,indent=2),encoding='utf-8')
S.update(scene=str(out),sha256=sha(out));S['floor_fit']['whole_kit_y_slide']={'maximum_m':.05,'ramp_frames':[31,49],'samples':rows,
 'scope':'Intact kit translates beside the falling hip, after unchanged standing/initial fall; original sword/sheath/ring/strap relative mount, rotations/scales/raw geometry/materials remain exact. Body/horse/hand/source shield/lance untouched.'}
S['allowed_changes']+=' Whole intact scabbard assembly smoothly slides50mm in worldY31..49 to clear the actual fallen mitten; no hand or body edit.'
(H/'scene_receipt.json').write_text(json.dumps(S,indent=2),encoding='utf-8');print('## bounded intact hip kit clearance50mm; body and fist untouched',flush=True)

"""Match small fittings to the existing frozen display's final-phase hold."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/lance_length_r134'))
from lengthen import world
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rec=json.loads((O/'fit_receipt_rejected_a.json').read_text());p=R/rec['candidate'];assert sha(p)==rec['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene;root=bpy.data.objects['R133_Complete_Case_Details'];action=root.animation_data.action
allow=['R133_Extra_Bow_Case_Rolled_Lip','R133_Extra_BR_Braced_Bowstring','R133_Extra_Saddle_Suspension_1','R133_Extra_Saddle_Suspension_2']
frames=[sc.frame_start+i/2 for i in range(49)];before=[]
for f in frames:
 sc.frame_set(int(f),subframe=f-int(f));before.append({o.name:hashlib.sha256(world(o).astype('<f4').tobytes()).hexdigest() for o in sc.objects if o.type=='MESH' and not o.hide_render and o.name not in allow})
curves=sorted([c for c in action.fcurves if c.data_path=='rotation_quaternion'],key=lambda c:c.array_index);assert len(curves)==4
original={}
for a in bpy.data.actions:
 for c in a.fcurves:
  if a==action and c in curves:continue
  original[(a.name,c.data_path,c.array_index)]=[[*k.co,*k.handle_left,*k.handle_right,k.interpolation] for k in c.keyframe_points]
vectors=[np.array([c.keyframe_points[i].co.y for c in curves]) for i in range(len(curves[0].keyframe_points))]
dots=[float(a@b) for a,b in zip(vectors,vectors[1:])]
# Quaternion sign reversal was explicitly tested and disproved. The captured
# case/tack have24 absolute samples; they hold sample23 until frame235 wraps.
case=bpy.data.objects['BR_R89_Display_R133_BR_R122_Curved_Leather_Bow_Case'];keys=case.data.shape_keys
captured_samples=len(keys.key_blocks);assert captured_samples==24 and min(dots)>.9
changed=[];old_root_curves={}
for c in action.fcurves:
 old_root_curves[(c.data_path,c.array_index)]=[[*k.co,k.interpolation] for k in c.keyframe_points]
 knot=next(k for k in c.keyframe_points if abs(k.co.x-(sc.frame_end-1))<.00001)
 assert knot.interpolation=='LINEAR';knot.interpolation='CONSTANT';changed.append([c.data_path,c.array_index,float(knot.co.x)]);c.update()
for c in action.fcurves:
 for original_key,k in zip(old_root_curves[(c.data_path,c.array_index)],c.keyframe_points):
  assert original_key[:2]==list(k.co)
  assert k.interpolation==('CONSTANT' if k.co.x==sc.frame_end-1 else original_key[2])
for a in bpy.data.actions:
 for c in a.fcurves:
  if a==action:continue
  assert original[(a.name,c.data_path,c.array_index)]==[[*k.co,*k.handle_left,*k.handle_right,k.interpolation] for k in c.keyframe_points]
dest=O/'_work/Border_Rider_Saddle_Bow_Fit_R135B.blend';sc.frame_set(sc.frame_start);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));sc=bpy.context.scene
for j,f in enumerate(frames):
 sc.frame_set(int(f),subframe=f-int(f))
 for n,h in before[j].items():assert hashlib.sha256(world(bpy.data.objects[n]).astype('<f4').tobytes()).hexdigest()==h,(f,n)
root=bpy.data.objects['R133_Complete_Case_Details'];sc.frame_set(sc.frame_end-1);last=np.array(root.matrix_world)
sc.frame_set(sc.frame_end-1,subframe=.5);half=np.array(root.matrix_world);assert np.max(np.abs(last-half))<1e-6
audit={'source':rec['candidate'],'source_sha256':rec['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':sha(dest),'disproved_hemisphere_hypothesis_min_adjacent_dot':min(dots),'captured_case_samples':captured_samples,'changed_equipment_interpolation_knots':changed,'last_half_frame_hold_error':float(np.max(np.abs(last-half))),'protected_visible_geometry_frames':len(frames),'other_motion_curves_exact':True,'allowed_changes':allow,'author_review':'pending','installed':False}
(O/'display_clock_audit.json').write_text(json.dumps(audit,indent=2)+'\n')
rec.update(candidate=audit['candidate'],candidate_sha256=audit['candidate_sha256'],original_motion_curves_exact=False,original_rider_horse_lance_motion_curves_exact=True,equipment_motion_correction='Four small case fittings match the captured24-sample final-phase hold before wrap; original root locations/rotations/scales at all whole frames, complete rider/horse/lance/other surfaces and all other curves preserved across49 whole/half poses.')
(O/'fit_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
print('## R135B small equipment matches frozen display clock; other49 body/horse/lance/cloth surfaces exact')

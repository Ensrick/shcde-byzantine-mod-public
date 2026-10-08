"""Reopened native preservation, exact source gait and equipment-mount regression."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/border_rider/candidates/shared_mount')]
from build import co
import verify_rear_draw_r124 as keep
rec=json.loads((O/'build_receipt.json').read_text());N=24
native=R/rec['native_source'];equipped=R/rec['equipment_source']
bpy.ops.wm.open_mainfile(filepath=str(native));sc=bpy.context.scene;sc.frame_set(1)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
reference=keep.inventory()
fingers={b.name:np.array(b.matrix_basis) for b in rig.pose.bones if b.name.startswith(('index_','middle_','pinky_','ring_','thumb_'))}
horse_anchor=horse.matrix_world@horse.pose.bones['Torso2'].matrix
shield_anchor=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
spear_socket=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@bpy.data.objects['BR_Spear'].matrix_world
limits={b.name:[(c.name,c.type,c.influence,getattr(c,'use_limit_x',None),getattr(c,'min_x',None),getattr(c,'max_x',None),getattr(c,'min_y',None),getattr(c,'max_y',None),getattr(c,'min_z',None),getattr(c,'max_z',None)) for c in b.constraints] for b in rig.pose.bones}
bpy.ops.wm.open_mainfile(filepath=str(equipped));sc=bpy.context.scene;sc.frame_set(sc.frame_start)
gear={o.name:co(o) for o in sc.objects if o.type=='MESH' and o.name.startswith('BR_R122_')}
bpy.ops.wm.open_mainfile(filepath=str(R/'art/border_rider/review/cape_gallop_r109/_work/segmented/riding_loop_fit.blend'))
sc=bpy.context.scene;start=sc.frame_start
gait=[]
for i in range(N+1):sc.frame_set(start+i);gait.append(co(bpy.data.objects['BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF']))
results={}
for label,p in [('failed',O/'_work/Border_Rider_Lance_Ready_Gallop_R133_Native.blend'),('candidate',R/rec['candidate'])]:
 bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
 current=keep.inventory()
 assert all(current[0][n]==v for n,v in reference[0].items())
 assert {b.name:[(c.name,c.type,c.influence,getattr(c,'use_limit_x',None),getattr(c,'min_x',None),getattr(c,'max_x',None),getattr(c,'min_y',None),getattr(c,'max_y',None),getattr(c,'min_z',None),getattr(c,'max_z',None)) for c in b.constraints] for b in rig.pose.bones}==limits
 samples=[]
 for i in range(49):
  f=1+i/2;sc.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
  transform=(horse.matrix_world@horse.pose.bones['Torso2'].matrix)@horse_anchor.inverted();m=np.array(transform)
  error=0.
  for n,a in gear.items():
   expected=a@m[:3,:3].T+m[:3,3];actual=co(bpy.data.objects['R133_'+n])
   error=max(error,float(np.linalg.norm(actual-expected,axis=1).max()))
  finger_error=max(float(np.abs(np.array(rig.pose.bones[n].matrix_basis)-v).max()) for n,v in fingers.items())
  grip_error=float(np.abs(np.array(bpy.data.objects['BR_Spear'].matrix_world)-np.array((rig.matrix_world@rig.pose.bones['hand_r'].matrix)@spear_socket)).max())
  shield_error=float(np.abs(np.array(bpy.data.objects['R133_Shield_Forearm_Mount'].matrix_world)-np.array((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@shield_anchor.inverted())).max())
  gait_error=None
  if i%2==0:gait_error=float(np.linalg.norm(co(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])-gait[i//2],axis=1).max())
  assert finger_error<5e-6 and grip_error<5e-6,(label,f,finger_error,grip_error)
  if label=='candidate':assert shield_error<5e-6,('Live bone mount must agree at subframes',f,shield_error)
  if gait_error is not None:assert gait_error<.0001,('Approved horse gait changed',f,gait_error)
  samples.append({'frame':f,'bow_case_transport_error_m':error,'finger_local_error':finger_error,'spear_attachment_error':grip_error,'shield_attachment_error':shield_error,'horse_source_surface_error_m':gait_error})
 results[label]={'scene':p.relative_to(R).as_posix(),'samples':samples,'original_meshes_preserved':len(reference[0]),'finger_bones':len(fingers),'native_constraints_exact':True,'bow_mount_pass':max(x['bow_case_transport_error_m'] for x in samples)<.0001}
assert not results['failed']['bow_mount_pass'] and results['candidate']['bow_mount_pass'],'Mount regression must fail original and pass corrected scene'
(O/'saved_audit.json').write_text(json.dumps({'results':results,'author_review':'pending','coverage':'49 whole/half native poses; 25 complete source-horse surfaces. This does not certify cloth contacts or visual anatomy.','installed':False},indent=2)+'\n')
print('## R133 source preservation and mounted-case RED/GREEN pass')

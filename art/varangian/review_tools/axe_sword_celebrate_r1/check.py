"""Reopened exact source replay, protected asset and actual equipped surface audit."""
import bpy,json,hashlib,sys,math,struct
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_sword_celebrate_r1';sys.path[:0]=[str(H),str(R/'art/varangian/review_tools/axe_overhead_r1'),str(R/'art/tools')]
from grip_proxy import displayed_hand
from rigid_grip_b import RigidGrasp
import geometry
from review_gate import require_ready
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt.json').read_text());C=O/b['candidate'];assert sha(C)==b['candidate_sha256']
def err(a,b):return max(abs(x-y) for ar,br in zip(a,b) for x,y in zip(ar,br))
def meshes():
 out={}
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  h=hashlib.sha256()
  for v in o.data.vertices:
   h.update(struct.pack('fff',*v.co))
   for w in v.groups:h.update(struct.pack('if',w.group,w.weight))
  for p in o.data.polygons:h.update(str((tuple(p.vertices),p.material_index)).encode())
  for uv in o.data.uv_layers:
   for p in uv.data:h.update(struct.pack('ff',*p.uv))
  if o.data.shape_keys:
   for k in o.data.shape_keys.key_blocks:
    h.update(k.name.encode())
    for v in k.data:h.update(struct.pack('fff',*v.co))
  out[o.name]={'sha256':h.hexdigest(),'vertices':len(o.data.vertices),'materials':[m.name if m else None for m in o.data.materials],'hide_render':o.hide_render}
 return out
bpy.ops.wm.open_mainfile(filepath=str(R/b['appearance']),load_ui=False);source_meshes=meshes();source_board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];hardware={o.name:source_board.matrix_world.inverted()@o.matrix_world for o in bpy.data.objects if o.name.startswith('Left shield |')};assert len(hardware)>=8;bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);candidate_meshes=meshes();asset_differences={n:(v,candidate_meshes.get(n)) for n,v in source_meshes.items() if v!=candidate_meshes.get(n)};assert not asset_differences,asset_differences
sc=bpy.context.scene;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];axe=bpy.data.objects['Varangian_Core_one_hand_axe_Weapon'];source=json.loads((O/'sword_native.json').read_text());protected=b['protected_local_hand_bones'];rows=[];previous=None;body_error=0;hand_error=0;grip_errors=[]
coverage={}
def tree(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();coverage[o.name]={'vertices':len(v),'triangles':len(t)};return BVHTree.FromPolygons(v,t,all_triangles=True) if t else None
sc.frame_set(25);bpy.context.view_layer.update()
with displayed_hand(bpy.data.objects['Male_Peasant_Arms']) as (proxy,proof):
 try:grasp=RigidGrasp(rig,proxy,axe);grip_initial=grasp.reference
 except AssertionError as e:grasp=None;grip_initial={'status':'FAILED','reason':str(e)};grip_errors.append({'frame':25,'reason':str(e)})
 for reference in source['samples']:
  t=reference['frame'];sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();be=max(err(rig.pose.bones[n].matrix,Matrix(m)) for n,m in reference['pose'].items() if n not in protected);he=max(err(rig.pose.bones[n].matrix_basis,Matrix(m)) for n,m in protected.items());body_error=max(body_error,be);hand_error=max(hand_error,he)
  mount_errors={n:err((rig.matrix_world@rig.pose.bones['hand_r' if n==axe.name else 'lowerarm_l' if n=='Varangian_Core_sword_shield_Shield' else 'spine_03'].matrix).inverted()@bpy.data.objects[n].matrix_world,Matrix(m)) for n,m in b['mounts'].items()}
  if grasp:
   try:grasp.check()
   except AssertionError as e:grip_errors.append({'frame':t,'reason':str(e)})
  current={p.name:p.matrix.to_quaternion() for p in rig.pose.bones};step=max(math.degrees(min(q.rotation_difference(previous[n]).angle,math.tau-q.rotation_difference(previous[n]).angle)) for n,q in current.items()) if previous else 0.;previous=current
  board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];hardware_error=max(err(board.matrix_world.inverted()@bpy.data.objects[n].matrix_world,m) for n,m in hardware.items());assert hardware_error<4e-6
  row={'frame':t,'body_source_matrix_error':be,'normal_hand_basis_error':he,'mount_matrix_error':max(mount_errors.values()),'shield_hardware_mount_error':hardware_error,'half_frame_rotation_max_deg':step}
  if t.is_integer():
   at=tree(axe);assert at is not None;visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o!=axe and not o.name.startswith('Left shield |') and o.name!='Varangian_Core_sword_shield_Shield__ReviewPaint'];surfaces={o.name:tree(o) for o in visible};row['actual_axe_surface_crossings']={n:len(at.overlap(tr)) for n,tr in surfaces.items() if tr is not None};st=tree(board);row['shield_surface_crossings']={n:len(st.overlap(tr)) for n,tr in surfaces.items() if tr is not None and n not in [board.name,'Male_Peasant_Arms']};row['empty_legacy_display_meshes']=[n for n,tr in surfaces.items() if tr is None];assert all(coverage[n]['triangles']>100 for n in ['Varangian_Armour_BG','Varangian_Armour_Torso','Male_Peasant_Arms','CC0_Head_Only','Varangian_Core_sword_shield_Shield']);row['elbow_chest']=geometry.elbow_report(rig)
   soles=json.loads((R/'art/varangian/review/danish_straight_legs_r5/sole_regions.json').read_text());bv,_,_=geometry.surface('Varangian_Armour_BG');assert all(soles[s]['all_ids'] for s in 'lr');row['actual_sole_min_z_m']={s:min(bv[i].z for i in soles[s]['all_ids']) for s in 'lr'}
  rows.append(row)
  if len(rows)%10==0:print('NATIVE_REPLAY_AUDIT',len(rows),'/261',flush=True)
assert body_error<3e-6 and hand_error<3e-6;assert max(r['mount_matrix_error'] for r in rows)<4e-6
out={'state':'SOURCE_REPLAY_PASS_CONTACTS_RECORDED','candidate_sha256':sha(C),'source_sha256':b['source_sha256'],'saved_samples':len(rows),'source_body_pose_error_max':body_error,'normal_hand_basis_error_max':hand_error,'protected_mesh_count':len(source_meshes),'protected_mesh_differences':asset_differences,'grip_initial':grip_initial,'grip_errors':grip_errors,'grip_proxy':proof,'samples':rows,'limits':['Exact body matrices on native65-bone source rig; hands/fingers explicitly retain current approved local pose.','Source clip has no authored native joint guard constraints. Its unchanged motion is verified by immutable source equality, not new anatomical certification.','Actual integer-frame triangle intersections are observations, not continuous containment/collision proof. Hand/haft contacts are expected; clothing-layer contacts remain for visual review.','Cloak is current fitted kinematic attachment, no fresh Cloth solve. No game/export/install acceptance.'],'author_approved':False}
out['actual_surface_coverage']=coverage;out['shield_hardware_count']=len(hardware)
(O/'native_checks.json').write_text(json.dumps(out,indent=2));require_ready(out,sha(C));print('SAVED_REPLAY_PASS',body_error,hand_error,'grip errors',len(grip_errors),flush=True)

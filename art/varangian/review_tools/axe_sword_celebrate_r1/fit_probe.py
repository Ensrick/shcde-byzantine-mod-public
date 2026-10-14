"""Reproduce the starting gate and compare an already author-approved axe mount."""
import bpy,json,sys,hashlib
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_sword_celebrate_r1';F=O/'failures/initial_idle_mount';sys.path[:0]=[str(R/'art/varangian/review_tools/axe_overhead_r1'),str(R/'art/tools')]
from grip_proxy import displayed_hand
from rigid_grip_b import RigidGrasp
import grip_enclosure as ge
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((F/'build_receipt.json').read_text());assert sha(F/'candidate.blend')==b['candidate_sha256'];a=json.loads((R/'art/varangian/review_tools/axe_sword_horizontal_r1/AUTHOR_APPROVAL_2026-10-14.json').read_text());approved=json.loads((R/'art/varangian/review/axe_sword_horizontal_r1/build_receipt.json').read_text());assert a['candidate_sha256']==approved['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(F/'candidate.blend'),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];axe=bpy.data.objects['Varangian_Core_one_hand_axe_Weapon'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;sc.frame_set(25);bpy.context.view_layer.update();base={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
def md(a,b):return max(abs(x-y) for ar,br in zip(a,b) for x,y in zip(ar,br))
def place(m):
 axe.matrix_basis=Matrix.Identity(4);bpy.context.view_layer.update();parent=axe.matrix_world.copy();axe.matrix_basis=parent.inverted()@rig.matrix_world@rig.pose.bones['hand_r'].matrix@m;bpy.context.view_layer.update()
def radial(proxy):
 shaft=ge.Shaft(axe,(0,0,0),(0,0,1),.07);co,_=ge.world_mesh(proxy);reg=ge.region_indices(ge.dominant_groups(proxy),'r');hand=ge.hand_world_frame(rig);near=reg['palm'][np.linalg.norm(co[reg['palm']]-np.array(hand['wrist']),axis=1)<ge.DEFAULT_LIMITS['wrist_region_radius_m']];ids=np.concatenate([reg['forearm'],near]);ids=ids[shaft.in_span(co[ids])];gaps=[]
 for i in ids:
  p=Vector(co[i]);origin=shaft.center+shaft.axis*float(shaft.axial([p])[0]);d=p-origin;r=d.length;d.normalize();hit=shaft.tree.ray_cast(origin,d,.25);assert hit[0] is not None;gaps.append(r-hit[3])
 return {'sample_count':len(gaps),'actual_wrist_radial_min_m':min(gaps),'inside_shaft_samples':sum(v<0 for v in gaps)}
rows={}
with displayed_hand(bpy.data.objects['Male_Peasant_Arms']) as (proxy,proof):
 for label,mount in [('initial_idle',Matrix(b['mounts'][axe.name])),('approved_horizontal',Matrix(approved['mounts'][axe.name]))]:
  sc.frame_set(25);place(mount);result=ge.check_enclosure(rig,proxy,axe,grip_center_local_m=(0,0,0),shaft_axis_local=(0,0,1),grip_half_span_m=.07);rows[label]={'native_enclosure':result,'independent_radial':radial(proxy),'mount':[list(r) for r in mount]}
  if result['passes_enclosure_gate']:
   grasp=RigidGrasp(rig,proxy,axe);tests=[]
   for f in [25,57,69,93,125,155]:sc.frame_set(f);bpy.context.view_layer.update();tests.append({'frame':f,'grasp':grasp.check()})
   rows[label]['saved_pose_grasp_tests']=tests
assert max(md(rig.pose.bones[n].matrix_basis,m) for n,m in base.items() if n.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_')))<3e-6
result={'failed_candidate_sha256':b['candidate_sha256'],'approved_mount_candidate_sha256':approved['candidate_sha256'],'approved_mount_author_quote':a['author_quote'],'comparisons':rows,'scope':'Native starting-grasp RED/approved-mount comparison plus independent actual radial shaft clearance; no hand/body edits, no thresholds changed.'};(O/'fit_probe.json').write_text(json.dumps(result,indent=2));print('FIT_COMPARISON',[(k,v['native_enclosure']['criteria'],v['independent_radial']) for k,v in rows.items()],flush=True)

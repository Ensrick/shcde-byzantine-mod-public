"""Actual contact samples and native clear/inside/equipped connection views."""
import bpy,json,hashlib,importlib.util
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_arm_connection_r1';C=O/'candidate_d.blend';manifest=json.loads((O/'manifest_d.json').read_text())
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];weights=[{g.group:g.weight for g in x.groups} for x in m.vertices];e.to_mesh_clear();return v,t,weights
def tree(o):v,t,w=surface(o);return BVHTree.FromPolygons(v,t,all_triangles=True)

files=[C,O/'manifest_d.json',O/'contact_samples_d.json',O/'additional_contacts_d.json',O/'preservation_d.json',O/'render_d_receipt.json',H/'repair_d.py',H/'inspect_render_d.py',H/'extra_contacts.py',H/'VISUAL_REVIEW.json',O/'repair_d.log',O/'inspect_d.log',O/'additional_d.log']+list((O/'native_d').glob('*.png'))
(H/'FAILED_D.json').write_text(json.dumps({'state':'STRAP_BRACER_CONTACT_REPAIR_REQUIRED','cause':'All hand/hardware0, but full armor check found band16 and anchor1 5 bracer pairs. Band radial support fit did not capture raised neighboring bracer edges between sampled rays. Preserve exact D before bounded gear-only outward adjustment.','evidence':{p.relative_to(R).as_posix():sha(p) for p in files}},indent=2)+chr(10))
assert sha(C)==manifest['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];band=bpy.data.objects['Left shield | fitted forearm band'];raw=[band.matrix_world@p.co for p in band.data.vertices];count=len(raw)//2;centers=[sum(raw[k*count:(k+1)*count],Vector())/count for k in range(2)];inv=band.matrix_world.inverted();board_inv=board.matrix_world.inverted();normal=board.matrix_world.to_3x3().col[1].normalized();fore=(rig.matrix_world@rig.pose.bones['lowerarm_l'].tail-rig.matrix_world@rig.pose.bones['lowerarm_l'].head).normalized();back_y=min(p.co.y for p in board.data.vertices);body=tree(bpy.data.objects['Varangian_Armour_BG']);attempts=[]
for increase in np.linspace(.001,.016,16):
 updated=[p+(p-centers[i//count]).normalized()*float(increase) for i,p in enumerate(raw)]
 for p,co in zip(band.data.vertices,updated):p.co=inv@co
 for sign in [-1,1]:
  angle=sign*np.pi/3;k=int(round((angle%(2*np.pi))/(2*np.pi)*count))%count;start=(updated[k]+updated[count+k])/2;q=board_inv@start;end=board.matrix_world@Vector((q.x,back_y-.003,q.z));width=fore*.016;obj=bpy.data.objects['Left shield | forearm anchor '+str(sign)]
  for p,co in zip(obj.data.vertices,[start-width,start+width,end+width,end-width]):p.co=obj.matrix_world.inverted()@co
 bpy.context.view_layer.update();counts={name:len(body.overlap(tree(bpy.data.objects[name]))) for name in ['Left shield | fitted forearm band','Left shield | forearm anchor -1','Left shield | forearm anchor 1']};attempts.append({'outward_increase_m':float(increase),'actual_bracer_pairs':counts})
 if all(n==0 for n in counts.values()):break
assert all(n==0 for n in counts.values()),attempts;E=O/'candidate_e.blend';assert not E.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(E),compress=False);report=dict(manifest);report.update({'state':'CONNECTED_FIST_SHIELD_E_STATIC_REVIEW_PENDING','candidate_sha256':sha(E),'previous_candidate_sha256':sha(C),'strap_repair':{'scope':'Only original new band radial clearance and strap lead starts; original body/hand/wrist, grip and board/mounts unchanged','bounded_attempts':attempts,'selected_outward_increase_m':float(increase)}});(O/'manifest_e.json').write_text(json.dumps(report,indent=2)+chr(10));print('FITTED_STRAP_E_SAVED',json.dumps(report['strap_repair']),flush=True)

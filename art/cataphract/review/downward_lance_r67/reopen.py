"""Fresh saved-scene checks on integer and fractional poses; no source mutation."""
import bpy,json,sys,hashlib,math
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/downward_lance_r67')
path=W/'Cataphract_Downward_Lance_R67_Preview.blend';receipt=json.loads(path.with_suffix('.json').read_text());assert hashlib.sha256(path.read_bytes()).hexdigest()==receipt['sha256']
bpy.ops.wm.open_mainfile(filepath=str(path));scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];lance=bpy.data.objects['Cataphract_Lance'];socket=bpy.data.objects['Cataphract_Right_Palm_Socket_R1']
sys.path[:0]=[str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import controls,guard,common as c
sys.path.insert(0,str(H));import plume_equivalence
setup=json.loads(rig['cataphract_arm_guard_setup']);pres=json.loads((H/'preservation.json').read_text())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in pres['protected_materials'].items())
targets=['Cataphract_Varangian_Torso_R1','Cataphract_Shield','Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor']
targets += [o.name for o in scene.objects if o.type=='MESH' and (('helmet' in o.name.lower()) or 'Curved_' in o.name) and not o.hide_render]
targets += ['Cataphract_Native_Cloth_Cloak_R1','Cataphract_Plume']
assert all(n in bpy.data.objects for n in targets)
cape=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1']
def geometry(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();q=[e.matrix_world@v.co for v in me.vertices];t=[tuple(p.vertices) for p in me.loop_triangles];e.to_mesh_clear();return q,t

def tree(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();q=[e.matrix_world@v.co for v in me.vertices];t=[tuple(p.vertices) for p in me.loop_triangles];e.to_mesh_clear();return BVHTree.FromPolygons(q,t,all_triangles=True)
rows=[]
for f in np.arange(0,100.5,.5):
 scene.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update();controls.validate(rig,setup)
 assert lance.parent==socket
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
 socket_error=max(abs(a-b) for x,y in zip(hand,socket.matrix_world) for a,b in zip(x,y))
 mount_error=max(abs(a-b) for x,y in zip(lance.matrix_basis,pres['lance_fixed_mount']) for a,b in zip(x,y))
 assert socket_error<3e-6 and mount_error<1e-6
 finger_scale_error=max(abs(v-1) for n in pres['finger_bones'] for v in rig.pose.bones[n].scale)
 assert finger_scale_error<1e-6
 finger_basis_error=max(abs(a-b) for n,expected in pres['original_finger_basis'].items() for x,y in zip(rig.pose.bones[n].matrix_basis,expected) for a,b in zip(x,y))
 assert finger_basis_error<1e-6
 faults=[v for v in guard.inspect(rig)['failures'] if v!='rest elbow too high'];lt=tree(lance);ct=tree(cape)
 contacts={n:len(lt.overlap(tree(bpy.data.objects[n]))) for n in targets}
 cape_contacts={n:len(ct.overlap(tree(bpy.data.objects[n]))) for n in targets if 'Quarter_Armor' in n}
 pq,pf=geometry(bpy.data.objects['Cataphract_Plume']);root=np.array([list(v) for v in pq[:10]]).mean(0);pt=BVHTree.FromPolygons(pq,pf,all_triangles=True)
 plume_pairs=pt.overlap(tree(bpy.data.objects['Cataphract_Helmet']))
 plume_beyond=[pair for pair in plume_pairs if np.linalg.norm(np.array([list(pq[v]) for v in pf[pair[0]]]).mean(0)-root)>.04]
 plume_proof=plume_equivalence.verify(f,root) if f%1==0 else None
 rows.append({'plume_helmet_beyond_root_triangle_pairs':len(plume_beyond),'integer_plume_proof':plume_proof,'frame':float(f),'native_guard_failures':faults,'lance_triangle_pairs':contacts,'cape_lamellar_triangle_pairs':cape_contacts,'socket_error':socket_error,'mount_error':mount_error})
 if int(f)%18==0 and f%1==0:print('## R67 saved phase',f,flush=True)
report={'scene_sha256':receipt['sha256'],'samples':rows,'integer_samples':101,'half_samples':100,'fault_frames':[r['frame'] for r in rows if r['native_guard_failures'] or any(r['lance_triangle_pairs'].values()) or any(r['cape_lamellar_triangle_pairs'].values())],'plume_fractional_status':'Actual contacts recorded at all half phases; inherited source-equivalence proves integer samples only. Original-sample review is not a subframe plume clearance certification.', 'plume_flagged_frames':[r['frame'] for r in rows if r['plume_helmet_beyond_root_triangle_pairs']], 'coverage':'Saved render geometry contacts, native arm guard/constraints, actual palm socket and fixed mount; triangle crossings do not detect containment or certify every anatomy/cloth contact.'}
(H/'reopened_checks.json').write_text(json.dumps(report,indent=2));print('## reopened fault frames',report['fault_frames'],flush=True)
assert not report['fault_frames'],report['fault_frames']

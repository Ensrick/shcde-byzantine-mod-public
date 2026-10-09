"""Reopen both frozen actions and verify native motion plus lance clearance."""
from pathlib import Path
import bpy,numpy as np,json,hashlib,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,controls,guard,common as c
case=json.loads((H/'case.json').read_text(encoding='utf-8'));receipt=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tree(o):
 v,t=gk.world_mesh(o);return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def fingerprints():
 actions={}
 for a in bpy.data.actions:
  actions[a.name]=hashlib.sha256(json.dumps([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in f.keyframe_points]) for f in a.fcurves],sort_keys=True).encode()).hexdigest()
 shapes={}
 for o in bpy.context.scene.objects:
  if o.type=='MESH' and o.data.shape_keys:
   key=o.data.shape_keys;h=hashlib.sha256()
   for k in key.key_blocks:
    v=np.empty(len(k.data)*3,dtype=np.float32);k.data.foreach_get('co',v);h.update(k.name.encode());h.update(v.tobytes())
   shapes[o.name]=h.hexdigest()
 return {'actions':actions,'shapes':shapes,'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
def state():
 result={}
 for n in ['Shared_Humanoid_CC0_Rig','AnimalArmature']:
  ob=bpy.data.objects[n];result[n]=np.array([np.array(ob.matrix_world@b.matrix) for b in ob.pose.bones])
 for n in ['Cataphract_Shield','Cataphract_Right_Palm_Socket_R1','Cataphract_Native_Cloth_Cloak_R1','Cataphract_Plume']:
  result[n]=np.array(bpy.data.objects[n].matrix_world)
 for n in ['Cataphract_Native_Cloth_Cloak_R1','Cataphract_Plume']:
  result[n+'_vertices']=gk.world_mesh(bpy.data.objects[n])[0]
 return result
assert sha(R/case['source'])==case['sha256'];assert sha(R/receipt['scene'])==receipt['sha256']
bpy.ops.wm.open_mainfile(filepath=str(R/case['source']));scene=bpy.context.scene
protected=fingerprints();expected=[]
for half in range(361):
 f=half/2;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();expected.append(state())
 if half%60==0:print('## protected source phase',f,flush=True)
bpy.ops.wm.open_mainfile(filepath=str(R/receipt['scene']));scene=bpy.context.scene
assert fingerprints()==protected,'Changed source geometry/materials/keyed animation/cloth samples'
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup'])
socket=bpy.data.objects['Cataphract_Right_Palm_Socket_R1'];lance=bpy.data.objects['Cataphract_Lance'];glove=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
constraint=[x for x in socket.constraints if x.type=='COPY_TRANSFORMS'];assert len(constraint)==1 and constraint[0].target==rig and constraint[0].subtarget=='hand_r' and constraint[0].influence==1
assert lance.parent==socket and not lance.hide_render and bpy.data.objects['Cataphract_Mace'].hide_render
scene.frame_set(0);bpy.context.view_layer.update();source_grip=set(tree(lance).overlap(tree(glove)));assert source_grip
grip_local=lance.matrix_basis@Vector((0,0,1.375))
fingers={b.name:np.array(b.matrix_basis) for b in rig.pose.bones if any(s in b.name.lower() for s in ['thumb','index','middle','ring','pinky'])}
# Every rendered mesh, including actual selected shield instead of its hidden legacy proxy.
body=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o!=lance and o!=glove and o.name!='Ground']
assert len(body)>15
maximum=0.;finger_error=0.;grip_error=0.;failures=[];rows=[]
for half in range(361):
 f=half/2;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();actual=state()
 for n,v in actual.items():maximum=max(maximum,float(np.abs(v-expected[half][n]).max()))
 controls.validate(rig,setup);errors=[v for v in guard.inspect(rig)['failures'] if v!='rest elbow too high']
 if errors:failures.append({'frame':f,'errors':errors})
 for n,v in fingers.items():finger_error=max(finger_error,float(np.abs(np.array(rig.pose.bones[n].matrix_basis)-v).max()))
 grip_error=max(grip_error,(lance.matrix_world@Vector((0,0,1.375))-socket.matrix_world@grip_local).length)
 pole=tree(lance);contacts={o.name:len(pole.overlap(tree(o))) for o in body}
 rows.append({'frame':f,'contacts':{n:v for n,v in contacts.items() if v},'grip_ids_changed':set(pole.overlap(tree(glove)))!=source_grip})
 if half%60==0:print('## reopened lance cheer phase',f,rows[-1]['contacts'],flush=True)
endpoint=max(float(np.abs(expected[0][n]-expected[-1][n]).max()) for n in expected[0])
result={'scene_sha256':receipt['sha256'],'source_sha256':case['sha256'],'integer_and_half_samples':361,'protected_motion_and_cloth_vertex_max_error':maximum,'finger_basis_max_error':finger_error,'grip_station_m':1.375,'grip_max_error_m':grip_error,'source_grip_triangle_pairs':len(source_grip),'native_guard_failures':failures,'endpoint_max_error':endpoint,'fingerprints_identical':True,'checked_body_meshes':[o.name for o in body],'samples':rows,'scope':'All 361 integer/half phases: original motion and cape/plume surfaces, native controls, fixed palm/fingers and lance intersections against all visible mesh surfaces. Original intentional closed-glove overlap IDs retained. Not continuous collision or all-loadout/game certification.'}
(H/'reopen_check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
assert maximum<2e-6 and finger_error<2e-6 and grip_error<2e-6 and endpoint<2e-6
assert not failures
assert not any(v['contacts'] or v['grip_ids_changed'] for v in rows),[v for v in rows if v['contacts'] or v['grip_ids_changed']][:8]
print('## complete lance cheer preservation and clearance passed',flush=True)

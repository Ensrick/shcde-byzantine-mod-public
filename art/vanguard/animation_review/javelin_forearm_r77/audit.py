"""Independent original appearance, real pose motion and equipment audit."""
import bpy,json,sys,hashlib,math,numpy as np
from pathlib import Path
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools'),str(HERE.parent/'arm_guard_r55')]
import common as h,gear_kit as gk,controls
m=json.loads((HERE/'manifest.json').read_text());scene=bpy.context.scene;rig=bpy.data.objects[m['rig']]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)==m['sha256'];h.c.ac.play(rig,bpy.data.actions[m['action']])
controls.validate(bpy.data.objects['Shared_Humanoid_CC0_Rig'],json.loads((HERE.parent/'longer_accelerating_cut_r69/manifest.json').read_text())['setup'])
rows=[];previous=None;start=None;aim=Vector(m['trajectory']);jav=bpy.data.objects['Vanguard_Javelin_Throw'];straight=h.b2.arm_rest(rig,'r')['C']
def tree(n):
 v,t=gk.world_mesh(bpy.data.objects[n]);assert len(v) and len(t);return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
for f in range(1,98):
 scene.frame_set(f);bpy.context.view_layer.update();pose={n:b.matrix.to_quaternion() for n,b in rig.pose.bones.items()};step={} if previous is None else {n:min(math.degrees(q.rotation_difference(previous[n]).angle),360-math.degrees(q.rotation_difference(previous[n]).angle)) for n,q in pose.items()}
 if start is None:start=pose
 feet=gk.world_mesh(bpy.data.objects['Male_Peasant_Feet'])[0]
 body={n:tree(n) for n in ['Male_Peasant_Feet','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17']};hits={}
 for prop in ['Vanguard_Kite_Shield','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C']:
  p=tree(prop);hit={n:len(p.overlap(t)) for n,t in body.items()};hit={n:c for n,c in hit.items() if c}
  if hit:hits[prop]=hit
 lo=h.b2._np(rig.pose.bones['lowerarm_r'].matrix.to_3x3().normalized());hand=h.b2._np(rig.pose.bones['hand_r'].matrix.to_3x3().normalized());q=lo.T@hand@straight.T;wrist=math.degrees(math.acos(float(np.clip((np.trace(q)-1)/2,-1,1))))
 rows.append({'frame':f,'right_wrist_deviation_deg':wrist,'max_joint_step_deg':max(step.values(),default=0),'max_joint_step_bone':max(step,key=step.get) if step else None,'foot_min_z':float(feet[:,2].min()),'right_ankle':list(rig.matrix_world@rig.pose.bones['foot_r'].head),'left_ankle':list(rig.matrix_world@rig.pose.bones['foot_l'].head),'palm':list(h.palm(rig).translation),'equipment_surface_hits':hits,'shaft_aim_error_deg':math.degrees(jav.matrix_world.to_3x3().col[2].normalized().angle(aim)) if 18<=f<58 else None})
 previous=pose
loop={n:min(math.degrees(start[n].rotation_difference(previous[n]).angle),360-math.degrees(start[n].rotation_difference(previous[n]).angle)) for n in start}
def materials():
 def val(x):
  if isinstance(x,(str,int,float,bool)):return x
  if isinstance(x,bpy.types.ID):return x.name
  try:return list(x)
  except TypeError:return str(x)
 return {a.name:hashlib.sha256(json.dumps({'diffuse':list(a.diffuse_color),'nodes':[(n.name,n.bl_idname,[(s.name,val(s.default_value)) for s in n.inputs if hasattr(s,'default_value')],getattr(getattr(n,'image',None),'name',None)) for n in a.node_tree.nodes] if a.node_tree else [],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in a.node_tree.links] if a.node_tree else []},sort_keys=True).encode()).hexdigest() for a in bpy.data.materials}
saved=materials();protected={n:h.geometry_signature(bpy.data.objects[n]) for n in m['geometry']};old=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rest={b.name:[list(r) for r in b.matrix_local] for b in old.data.bones}
bpy.ops.wm.open_mainfile(filepath=m['appearance_source_scene']);source=materials();assert all(saved[n]==sig for n,sig in source.items());assert protected=={n:h.geometry_signature(bpy.data.objects[n]) for n in protected};assert max(abs(a-b) for n,bone in bpy.data.objects['Shared_Humanoid_CC0_Rig'].data.bones.items() for r1,r2 in zip(rest[n],bone.matrix_local) for a,b in zip(r1,r2))<3e-6
assert sha(m['appearance_source_scene'])==m['appearance_source_sha256'];assert sha(m['source_scene'])==m['source_sha256']
report={'sha256':m['sha256'],'rows':rows,'loop_joint_error_deg':loop,'preserved_meshes':len(protected),'preserved_materials':len(source),'preserved_native_bind_bones':len(rest),'native_guard_validated':True,'sources_unchanged':True,'scope':'Fresh saved-file original appearance/native-guard preservation, actual integer-pose motion and named gear/body triangle checks. Numerical reports require visual review; not anatomical or continuous-collision certification.'};(HERE/'audit.json').write_text(json.dumps(report,indent=2));print('## R75 audit',len(protected),'meshes',len(source),'materials; max joint update',max(x['max_joint_step_deg'] for x in rows),'loop',max(loop.values()),'gear-hit rows',sum(bool(x['equipment_surface_hits']) for x in rows),flush=True)



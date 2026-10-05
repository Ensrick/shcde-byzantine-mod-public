"""Reopened equipped climb checks; real weighted coverage, source keys and seams."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Quaternion,Matrix
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools'),str(HERE.parent/'arm_guard_r55')]
import common as h,gear_kit as gk,controls
m=json.loads((HERE/'manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256'];rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;scene=bpy.context.scene;h.c.ac.play(rig,bpy.data.actions[m['action']])
controls.validate(bpy.data.objects['Shared_Humanoid_CC0_Rig'],json.loads((HERE.parent/'longer_accelerating_cut_r69/manifest.json').read_text())['setup'])
assert all(h.geometry_signature(bpy.data.objects[n])==v for n,v in m['geometry'].items())
assert h.geometry_signature(bpy.data.objects[m['stowed_shield']])==m['stowed_shield_geometry']
a=json.loads(Path(m['motion_scene']).read_text())['actions'][m['motion_action']];source_error=0
for i in range(25):
 phase=i%12;scene.frame_set(1+12*i);bpy.context.view_layer.update()
 for n,qs in a['rotation_quaternion'].items():
  if n in m['fingers'] or n in ('upperarm_l','lowerarm_l','hand_l'):continue
  if n=='Head':
   p=ps[n];q=Quaternion(qs[phase]);q.normalize();basis=Matrix.LocRotScale(p.location,q,p.scale);expected=p.parent.matrix@p.parent.bone.matrix_local.inverted()@p.bone.matrix_local@basis
   expected=Matrix.Rotation(math.radians(m['head_gaze_counterpitch_degrees']),3,'X')@expected.to_3x3().normalized()
   source_error=max(source_error,max(abs(x-y) for ra,rb in zip(expected,p.matrix.to_3x3().normalized()) for x,y in zip(ra,rb)));continue
  q=Quaternion(qs[phase]);q.normalize();actual=ps[n].rotation_quaternion.normalized()
  if q.dot(actual)<0:actual.negate()
  source_error=max(source_error,max(abs(x-y) for x,y in zip(q,actual)))
assert source_error<3e-5,source_error
def tree(n):
 v,t=gk.world_mesh(bpy.data.objects[n]);assert len(v) and len(t);return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def weighted(n,bone):
 o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh();mesh.calc_loop_triangles();group=o.vertex_groups.get(bone)
 if group is None:e.to_mesh_clear();return None,0
 ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group==group.index)>.7};tris=[list(t.vertices) for t in mesh.loop_triangles if all(i in ids for i in t.vertices)];verts=[e.matrix_world@v.co for v in mesh.vertices];e.to_mesh_clear();return (BVHTree.FromPolygons(verts,tris,all_triangles=True) if tris else None),len(tris)
rows=[];coverage={};start=None;previous=None;maxstep=0
for i in range(97):
 f=1+3*i;scene.frame_set(f);bpy.context.view_layer.update();pose={n:p.matrix.to_quaternion() for n,p in ps.items()}
 if start is None:start=pose;start_root=rig.matrix_world@ps['root'].head
 if previous:maxstep=max(maxstep,max(min(math.degrees(q.rotation_difference(previous[n]).angle),360-math.degrees(q.rotation_difference(previous[n]).angle)) for n,q in pose.items()))
 previous=pose
 finger_error=max(min((ps[n].rotation_quaternion-Quaternion(q)).magnitude,(ps[n].rotation_quaternion+Quaternion(q)).magnitude) for n,q in m['fingers'].items());assert finger_error<1e-5
 targets={n:tree(n) for n in ('Male_Peasant_Feet','Male_Peasant_Legs','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17')};shield=tree(m['stowed_shield']);hits={}
 pairs={n:len(shield.overlap(t)) for n,t in targets.items()};pairs={n:v for n,v in pairs.items() if v}
 if pairs:hits['back_shield']=pairs
 for name in ('Vanguard_Sword_Sheathed','Vanguard_Belt_Scabbard'):
  prop=tree(name);pair_count=len(prop.overlap(shield))
  if pair_count:hits[name+'/back_shield']=pair_count
 for bone in ('hand_r','lowerarm_r','hand_l','lowerarm_l'):
  names=['Male_Peasant_Arms'];side=bone[-1].upper()
  if bone.startswith('lowerarm'):names += [f'Byzantine_Padded_Sleeve_{side}',f'Vanguard_Leather_Scale_Arms_R24_{side}']
  total=0
  for name in names:
   if bpy.data.objects[name].hide_render:continue
   tr,count=weighted(name,bone);coverage[name+'/'+bone]=count;total+=count
   if tr is None:continue
   contacts={n:len(tr.overlap(t)) for n,t in targets.items()};contacts={n:v for n,v in contacts.items() if v}
   if contacts:hits[name+'/'+bone]=contacts
  assert total,('Missing visible weighted region',bone,coverage)
 rows.append(dict(frame=f,finger_error=finger_error,hits=hits,hand_world={s:list(rig.matrix_world@ps['hand_'+s].head) for s in 'lr'},ankles_world={s:list(rig.matrix_world@ps['foot_'+s].head) for s in 'lr'}))
loop=max(min(math.degrees(start[n].rotation_difference(previous[n]).angle),360-math.degrees(start[n].rotation_difference(previous[n]).angle)) for n in start)
report=dict(sha256=m['sha256'],samples=97,source_rotation_max_error=source_error,weighted_triangle_coverage=coverage,loop_rotation_deg=loop,root_two_rung_world_displacement=list(rig.matrix_world@ps['root'].head-start_root),max_joint_50ms_step_deg=maxstep,contact_hit_frames=[(r['frame'],r['hits']) for r in rows if r['hits']],rows=rows,scope='Original current fingers, native guard, unchanged mesh signatures, source body rotation keys outside edited left arm, loop seam and actual visible hand/forearm/shield versus named torso/helmet/legs/feet surfaces. Rungs/grips and upper shoulder seams require visual review; no universal ROM or continuous collision certification.')
(HERE/'saved_checks.json').write_text(json.dumps(report,indent=2)+'\n')
assert loop<.1;assert not report['contact_hit_frames'],report['contact_hit_frames'][:5]
print('## R94 equipped checks passed',report['samples'],'samples; source q error',source_error,'loop',loop,flush=True)

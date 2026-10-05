"""Reopen checks: actual equipped geometry, grasp, loop and donor lower body."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools'),str(HERE.parent/'arm_guard_r55')]
import common as h,gear_kit as gk,controls
m=json.loads((HERE/'manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256'];rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;scene=bpy.context.scene;h.c.ac.play(rig,bpy.data.actions[m['action']])
controls.validate(bpy.data.objects['Shared_Humanoid_CC0_Rig'],json.loads((HERE.parent/'longer_accelerating_cut_r69/manifest.json').read_text())['setup'])
assert all(h.geometry_signature(bpy.data.objects[n])==v for n,v in m['geometry'].items())
src=json.loads((HERE.parent/'walk_r86/source_capture.json').read_text());assert h.sha(src['walk']['scene'])==src['walk']['sha256'];assert h.sha(src['relaxed']['scene'])==src['relaxed']['sha256']
def tree(n):
 v,t=gk.world_mesh(bpy.data.objects[n]);assert len(v) and len(t);return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def weighted(n,bone):
 o=bpy.data.objects[n];dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);mesh=e.to_mesh();mesh.calc_loop_triangles();group=o.vertex_groups.get(bone)
 if group is None:e.to_mesh_clear();return None,0
 # Subdivision changes vertex indices. Read weights from the evaluated mesh,
 # not the original low-poly indices against the subdivided triangle bank.
 ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group==group.index)>.7};tris=[list(t.vertices) for t in mesh.loop_triangles if all(i in ids for i in t.vertices)];verts=[e.matrix_world@v.co for v in mesh.vertices];e.to_mesh_clear()
 return (BVHTree.FromPolygons(verts,tris,all_triangles=True) if tris else None),len(tris)
rows=[];previous=None;start=None;coverage={};source_error=0
quick='quick' in sys.argv;sample_count=17 if quick else 161
for i in range(sample_count):
 f=1+i*(5 if quick else .5);scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();pose={n:p.matrix.to_quaternion() for n,p in ps.items()}
 if start is None:start=pose
 step=max((min(math.degrees(q.rotation_difference(previous[n]).angle),360-math.degrees(q.rotation_difference(previous[n]).angle)) for n,q in pose.items()),default=0) if previous else 0;previous=pose
 wrist=math.degrees((ps['hand_l'].head-ps['lowerarm_l'].head).angle(ps['middle_01_l'].head-ps['hand_l'].head))
 finger_error=max(min(math.degrees(ps[n].rotation_quaternion.rotation_difference(Quaternion(q)).angle),360-math.degrees(ps[n].rotation_quaternion.rotation_difference(Quaternion(q)).angle)) for n,q in m['fingers'].items());assert finger_error<.01
 targets={n:tree(n) for n in ('Male_Peasant_Feet','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17')};props={n:tree(n) for n in ('Vanguard_Sword','Vanguard_Kite_Shield')};hits={}
 for n,p in props.items():
  contact={k:len(p.overlap(t)) for k,t in targets.items()};contact={k:v for k,v in contact.items() if v}
  if contact:hits[n]=contact
 # Actual hand/forearm skin selections; grips excluded from prop tests.
 for bone in ('hand_r','lowerarm_r','hand_l','lowerarm_l'):
  # The visible forearms are clothing; Male_Peasant_Arms supplies the hands.
  # Require actual coverage for each region across its visible equipped meshes.
  side=bone[-1].upper();names=['Male_Peasant_Arms']
  if bone.startswith('lowerarm'):
   names += [n for n in m['geometry'] if n in (f'Byzantine_Padded_Sleeve_{side}',f'Vanguard_Leather_Scale_Arms_R24_{side}')]
  total=0
  for name in names:
   if bpy.data.objects[name].hide_render:continue
   tr,count=weighted(name,bone);coverage[name+'/'+bone]=count;total+=count
   if tr is None:continue
   pairs={k:len(tr.overlap(t)) for k,t in targets.items()};pairs={k:v for k,v in pairs.items() if v}
   if pairs:hits[name+'/'+bone]=pairs
  assert total,('No evaluated visible coverage for region',bone,coverage)
 foot=gk.world_mesh(bpy.data.objects['Male_Peasant_Feet'])[0]
 mounts={n:max(abs(a-b) for ra,rb in zip(bpy.data.objects[n].matrix_basis,Matrix(m[key])) for a,b in zip(ra,rb)) for n,key in [('Vanguard_Kite_Shield','shield_mount'),('Vanguard_Sword','sword_mount')]}
 rows.append({'frame':f,'shield_wrist_deg':wrist,'finger_error_deg':finger_error,'max_joint_step_deg':step,'foot_min_z':float(foot[:,2].min()),'left_ankle':list(rig.matrix_world@ps['foot_l'].head),'right_ankle':list(rig.matrix_world@ps['foot_r'].head),'mount_error':mounts,'surface_hits':hits})
loop=max(min(math.degrees(start[n].rotation_difference(previous[n]).angle),360-math.degrees(start[n].rotation_difference(previous[n]).angle)) for n in start)
for sample in src['walk']['rows']:
 f=1+sample['time']*2.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 for n in ('root','pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r','ball_leaf_l','ball_leaf_r'):
  wanted=Matrix(sample['matrices'][n]);source_error=max(source_error,max(abs(a-b) for ra,rb in zip(ps[n].matrix,wanted) for a,b in zip(ra,rb)))
assert source_error<3e-5,('Lower-body source matrix mismatch',source_error)
original=json.loads((HERE.parent/'shield_wrist_r85/manifest.json').read_text())['fingers'];assert set(original)==set(m['fingers']);assert max(abs(a-b) for n,q in original.items() for a,b in zip(q,m['fingers'][n]))<1e-5
result={'sha256':m['sha256'],'samples':len(rows),'donor_lower_body_comparison_samples':len(src['walk']['rows']),'donor_lower_body_max_matrix_error':source_error,'mesh_preservation_count':len(m['geometry']),'original_native_guard_unchanged':True,'weighted_triangle_coverage':coverage,'loop_rotation_deg':loop,'max_shield_wrist_deg':max(r['shield_wrist_deg'] for r in rows),'max_joint_half_frame_step_deg':max(r['max_joint_step_deg'] for r in rows),'max_mount_error':max(v for r in rows for v in r['mount_error'].values()),'contact_hit_frames':[(r['frame'],r['surface_hits']) for r in rows if r['surface_hits']],'rows':rows,'scope':'Actual visible evaluated-weighted hand/forearm triangles plus sword/shield against named feet/helmet/torso surfaces. Original meshes/fists and native guard preserved. 129 source lower-body matrices compared. No continuous collision or universal anatomy certification; foot grounding measured, not planted-foot no-slip proof.'}
(HERE/('quick_checks.json' if quick else 'saved_checks.json')).write_text(json.dumps(result,indent=2)+'\n')
assert loop<.1 and result['max_shield_wrist_deg']<.1 and result['max_mount_error']<1e-5
assert not result['contact_hit_frames'],result['contact_hit_frames'][:5]
print('## R90 saved checks',len(rows),'poses; equipped contacts clear; original geometry/fists/native guard preserved',flush=True)


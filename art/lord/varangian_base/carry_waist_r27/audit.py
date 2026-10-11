"""Reopen equipped R27; test source arms, waist binding and actual contacts."""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent;out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/lord/varangian_base/arm_reset_r26')]
import gear_kit as gk,compare_preservation as cp
from guard import source_guard
import anim_cookbook as ac
path=Path(bpy.data.filepath);receipt=json.loads((path.parent/'candidate.json').read_text());assert cp.sha_file(path)==receipt['candidate_sha256']
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mace=bpy.data.objects['Lord_Mace']
reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());report=dict(candidate=str(path),candidate_sha256=cp.sha_file(path),source_guard=source_guard(rig,arm,reset),contacts={},waist={},elbows={},samples=[])
V,T=gk.world_mesh(arm);names={g.index:g.name for g in arm.vertex_groups};weights=[{names[g.group]:g.weight for g in v.groups} for v in arm.data.vertices]
targets=['Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R17_Neck_and_Upper_Chest_Guard']
for side in ['l','r']:
 ids={i for i,w in enumerate(weights) if sum(v for n,v in w.items() if n=='lowerarm_'+side or n=='hand_'+side or n.endswith('_'+side) and n.startswith(('thumb_','index_','middle_','ring_','pinky_')))>.6};tri=[t for t in T if all(i in ids for i in t)];assert len(tri)>300
 for label,verts,triangles in [('forearm',V,tri),('bracer',*gk.world_mesh(bpy.data.objects['Lord_R26_Rigid_Bracer_'+side]))]:
  tree=BVHTree.FromPolygons(verts,triangles,all_triangles=True)
  report['contacts'][side+'/'+label]={n:len(tree.overlap(BVHTree.FromPolygons(*gk.world_mesh(bpy.data.objects[n]),all_triangles=True))) for n in targets}
 report['elbows'][side]={n:list(rig.matrix_world@rig.pose.bones[n+'_'+side].head) for n in ['upperarm','lowerarm','hand']}
for n,d in receipt['waist_baseline'].items():
 ob=bpy.data.objects[n];assert cp.digest([list(v.co) for v in ob.data.vertices])==d['raw'];assert cp.digest([[list(x.uv) for x in u.data] for u in ob.data.uv_layers])==d['uv']
 assert len(ob.vertex_groups)==1 and ob.vertex_groups[0].name=='spine_01'
 assert all(len(v.groups)==1 and v.groups[0].weight==1 for v in ob.data.vertices)
 report['waist'][n]=dict(raw_mesh_and_uv_unchanged=True,weights='spine_01=1, no thigh/arm influence',vertices=len(ob.data.vertices))
baseline=mace.matrix_world.inverted()@rig.matrix_world@rig.pose.bones['hand_l'].matrix
waist_rest={n:np.array([v.co for v in bpy.data.objects[n].data.vertices]) for n in report['waist']}
for f in [240,241,260,280,300,320,340,360,240]:
 s.frame_set(f);bpy.context.view_layer.update();source_guard(rig,arm,reset)
 relative=mace.matrix_world.inverted()@rig.matrix_world@rig.pose.bones['hand_l'].matrix
 err=float(np.max(np.abs(np.array(relative)-np.array(baseline))));assert err<2e-5
 rigid={}
 for n,raw in waist_rest.items():
  ob=bpy.data.objects[n];skin=body.matrix_world@body.pose.bones['spine_01'].matrix@body.data.bones['spine_01'].matrix_local.inverted()@body.matrix_world.inverted()@ob.matrix_world;q=np.array([skin@Vector(v) for v in raw]);actual=gk.world_mesh(ob)[0];e=float(np.max(abs(q-actual)));assert e<2e-5,(n,f,e);rigid[n]=e
 report['samples'].append(dict(frame=f,pair_error=err,waist_rigid_error_m=rigid))
report['static_contact_pass']=all(v==0 for d in report['contacts'].values() for v in d.values())
(out/'equipped_checks.json').write_text(json.dumps(report,indent=2))
print('## R27 initial saved surface checks',json.dumps(dict(contacts=report['contacts'],passed=report['static_contact_pass'])),flush=True)
def waist_guard(ob):
 assert len(ob.vertex_groups)==1 and ob.vertex_groups[0].name=='spine_01','Waist must not inherit limb weights'
 assert all(len(v.groups)==1 and v.groups[0].weight==1 for v in ob.data.vertices),'Waist must retain complete lumbar binding'
report['rejection_tests']=[]
ob=bpy.data.objects['Lord_R14_Waist_Cushion'];g=ob.vertex_groups.new(name='thigh_r');g.add([0],.3,'REPLACE')
try:
 try:waist_guard(ob)
 except AssertionError as e:report['rejection_tests'].append(dict(case='reintroduced thigh weight',rejected=True,reason=str(e)))
 else:raise AssertionError('Waist guard accepted leg coupling')
finally:ob.vertex_groups.remove(g)
waist_guard(ob)
for name,change in [('hand_l',(math.radians(5),0,0)),('Lord_R26_L_Elbow',(rig.pose.bones['Lord_R26_L_Elbow'].rotation_euler.x,.1,0))]:
 p=rig.pose.bones[name];old=p.rotation_euler.copy();p.rotation_euler=change
 try:
  try:source_guard(rig,arm,reset)
  except ValueError as e:report['rejection_tests'].append(dict(case=name+' unsafe rotation',rejected=True,reason=str(e)))
  else:raise AssertionError('Guard accepted unsafe rotation')
 finally:p.rotation_euler=old;bpy.context.view_layer.update()
source_guard(rig,arm,reset)
def preserved():
 r=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 return dict(body_pose={p.name:cp.digest([list(x) for x in p.matrix_basis]) for p in r.pose.bones},
  actions={a.name:cp.digest([(c.data_path,c.array_index,[(list(k.co),k.interpolation) for k in c.keyframe_points]) for c in ac.channelbag(a).fcurves]) for a in bpy.data.actions},
  meshes={o.name:cp.digest(dict(vertices=[list(v.co) for v in o.data.vertices],faces=[list(p.vertices) for p in o.data.polygons],uv=[[list(x.uv) for x in u.data] for u in o.data.uv_layers],materials=[m.name if m else None for m in o.data.materials],weights=None if o.name in report['waist'] else [{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices])) for o in bpy.data.objects if o.type=='MESH'})
current=preserved();bpy.ops.wm.open_mainfile(filepath=receipt['source']);bpy.context.scene.frame_set(240);bpy.context.view_layer.update();original=preserved()
differences={k:[n for n in sorted(set(current[k])|set(original[k])) if current[k].get(n)!=original[k].get(n)] for k in current}
(out/'preservation.json').write_text(json.dumps(dict(differences=differences,current=current,original=original),indent=2))
assert not any(differences.values()),('Unrelated body/actions/raw meshes/UV/material assignment/weights changed',differences)
report['preserved']=dict(body_pose=True,all_actions=True,all_raw_meshes_uv_material_assignments=True,other_skin_weights=True)
baseline={}
body=bpy.data.objects['Shared_Humanoid_CC0_Rig']
for n in report['waist']:
 ob=bpy.data.objects[n];skin=body.matrix_world@body.pose.bones['spine_01'].matrix@body.data.bones['spine_01'].matrix_local.inverted()@body.matrix_world.inverted()@ob.matrix_world;q=np.array([skin@v.co for v in ob.data.vertices]);baseline[n]=float(np.max(abs(q-gk.world_mesh(ob)[0])))*1000
report['rejected_baseline_waist_nonrigid_displacement_mm']=baseline
report['scope']='Static carry review. Contact means surface crossing only, not containment or complete animation. Binding sampled on retained old body walk. Cape hidden; new arm motion and cloth not approved.'
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R27 actual equipped checks',json.dumps(report),flush=True)

"""Fresh static fit, original anatomy, attachment and actual visible skin checks."""
import bpy,sys,json,hashlib,numpy as np,math
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/varangian_limbs_r2'
sys.path[:0]=[str(HERE),str(R/'art/tools')]
import fit,guard,controls,safe_pose,gear_kit as gk
record=json.loads((OUT/'manifest.json').read_text());file=R/record['scene'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(file)==record['sha256']
for role in ('source','donor'):assert sha(R/record['contract'][role])==record['contract'][role+'_sha256']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=record['setup'];scene=bpy.context.scene
error=lambda a,b:max(abs(x-y) for aa,bb in zip(a,b) for x,y in zip(aa,bb))
def geometry(o):
 return hashlib.sha256(json.dumps({'co':[list(v.co) for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],
  'uv':[[list(v.uv) for v in layer.data] for layer in o.data.uv_layers],'mi':[p.material_index for p in o.data.polygons]},sort_keys=True).encode()).hexdigest()
for name,g in record['protected_geometry'].items():assert geometry(bpy.data.objects[name])==g,name
for ob,bones in record['protected_pose_bases'].items():
 for name,m in bones.items():assert error(m,bpy.data.objects[ob].pose.bones[name].matrix_basis)<3e-6,(ob,name)
for name,m in record['protected_rest_matrices'].items():assert error(m,rig.data.bones[name].matrix_local)<2e-6,name
for name in fit.HIDE:assert bpy.data.objects[name].hide_render,name
for name in (fit.BG,fit.HANDS):
 ob=bpy.data.objects[name];assert not ob.hide_render
 assert any(m.type=='ARMATURE' and m.object==rig and m.show_render and m.show_viewport for m in ob.modifiers),name
clearance=safe_pose.require_safe(rig,setup)
assert set(clearance['visible_forearm'])=={fit.BG,'Cataphract_Varangian_Torso_R1'},'Invisible old skin used for guard'
report={'scene_sha256':record['sha256'],'source_and_donor_unchanged':True,'protected_meshes':len(record['protected_geometry']),
 'all_original_rig_poses_binds_digits_and_stirrups_preserved':True,'visible_forearm_guard':clearance,'tests':[]}
old=bpy.data.objects['Male_Peasant_Arms'];new=bpy.data.objects[fit.HANDS]
def unmasked(ob):
 flags=[(m,m.show_viewport) for m in ob.modifiers if m.type=='MASK']
 try:
  for m,state in flags:m.show_viewport=False
  bpy.context.view_layer.update();return gk.world_mesh(ob)[0]
 finally:
  for m,state in flags:m.show_viewport=state
  bpy.context.view_layer.update()
names={g.index:g.name for g in old.vertex_groups}
ids=[v.index for v in old.data.vertices if sum(g.weight for g in v.groups if names[g.group].startswith(('hand_','index_','middle_','ring_','pinky_','thumb_')))>.9995]
a=unmasked(old);b=unmasked(new);assert len(ids)>300;diff=float(abs(a[ids]-b[ids]).max());assert diff<3e-6,diff
report['fist_preservation']={'vertices':len(ids),'maximum_world_coordinate_error_m':diff}
mace=bpy.data.objects['Cataphract_Mace'];mount=Matrix(record['mace_hand_mount'])
assert error((rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@mace.matrix_world,mount)<5e-6
# Actual nonempty VISIBLE bracer travel. Moving only hidden source skin fails.
twist=rig.pose.bones[setup['controls']['Twist']];basis=twist.matrix_basis.copy()
weighted=lambda:[np.array(co) for co,w in guard.evaluated(bpy.data.objects[fit.BG]) if w.get(twist.name,0)>.25]
a=np.array(weighted());assert len(a)>100
twist.rotation_euler.y=math.radians(-20);bpy.context.view_layer.update();b=np.array(weighted())
travel=np.linalg.norm(b-a,axis=1);assert len(b)==len(a) and max(travel)>.01
assert error((rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@mace.matrix_world,mount)<5e-6
twist.matrix_basis=basis;bpy.context.view_layer.update();safe_pose.require_safe(rig,setup)
report['visible_bracer_motion']={'vertices':len(a),'moving_vertices':int(sum(travel>1e-4)),'maximum_travel_m':float(max(travel))}
# Native constraints and geometry-aware authoring remain active after gear swap.
for request in ({'flex':160},{'twist':80},{'end':(0,90,0)},{'proximal':(0,0,0),'flex':75,'twist':20}):
 before={n:rig.pose.bones[n].matrix_basis.copy() for n in setup['controls'].values()}
 try:safe_pose.set_rest(rig,setup,**request)
 except ValueError:pass
 else:raise AssertionError('Unsafe authoring edit accepted '+str(request))
 for n,m in before.items():assert error(m,rig.pose.bones[n].matrix_basis)<3e-6,n
 report['tests'].append({'request':request,'rejected_without_pose_change':True})
# Hidden actual render mesh is a failed selection, never a pass.
ob=bpy.data.objects[fit.BG];ob.hide_render=True
try:
 try:safe_pose.require_safe(rig,setup)
 except ValueError:report['hidden_forearm_selection_rejected']=True
 else:raise AssertionError('Hidden forearm passed guard')
finally:ob.hide_render=False
# Verify retained gold shader against the immutable source material structure.
gold=bpy.data.materials[mace['cataphract_gilded_material']]
steel=bpy.data.materials[mace['cataphract_steel_material']]
assert gold!=steel and mace.material_slots[0].material==steel
assert not any(n.name.startswith('Dark cool steel') for n in gold.node_tree.nodes)
bs=next(n for n in steel.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
assert abs(bs.inputs['Metallic'].default_value-.9)<1e-6 and abs(bs.inputs['Roughness'].default_value-.29)<1e-6
assert next(n for n in gold.node_tree.nodes if n.type=='NORMAL_MAP').inputs['Strength'].default_value==next(n for n in steel.node_tree.nodes if n.type=='NORMAL_MAP').inputs['Strength'].default_value
fit.select_mace_finish(mace,True);assert mace.material_slots[0].material==gold
fit.select_mace_finish(mace,False);assert mace.material_slots[0].material==steel
report['mace_finishes']={'steel_selected':True,'original_gold_separate_and_retained':True,'normal_detail_preserved':True}
assert sha(file)==record['sha256'],'Verifier modified saved file'
report['coverage']='One static mounted rest and local bracer-drive probe; full actions and changed-outfit cloak interactions unvalidated.'
(OUT/'saved_checks.json').write_text(json.dumps(report,indent=2))
print('## new limbs fresh checks',json.dumps(report),flush=True)

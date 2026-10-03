"""Static matching limbs + dark steel mace candidate. Preserve rider pose."""
import bpy,sys,json,hashlib,numpy as np,os
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3]
OUT=R/'art/cataphract/review/varangian_limbs_r2';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(HERE),str(R/'art/tools')]
import fit,guard,controls,safe_pose,gear_kit as gk
contract=json.loads((HERE/'contract.json').read_text());source=R/contract['source'];donor=R/contract['donor']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==contract['source_sha256'];assert sha(donor)==contract['donor_sha256']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup'])
poses={o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
rest={b.name:list(map(list,b.matrix_local)) for b in rig.data.bones}
def geometry(o):
 return hashlib.sha256(json.dumps({'co':[list(v.co) for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],
  'uv':[[list(v.uv) for v in layer.data] for layer in o.data.uv_layers],'mi':[p.material_index for p in o.data.polygons]},sort_keys=True).encode()).hexdigest()
geo={o.name:geometry(o) for o in bpy.context.scene.objects if o.type=='MESH'}
def unmasked_world(ob):
 masks=[(m,m.show_viewport) for m in ob.modifiers if m.type=='MASK']
 try:
  for m,state in masks:m.show_viewport=False
  bpy.context.view_layer.update();return gk.world_mesh(ob)[0]
 finally:
  for m,state in masks:m.show_viewport=state
  bpy.context.view_layer.update()
arms=bpy.data.objects['Male_Peasant_Arms'];old=unmasked_world(arms)
names={g.index:g.name for g in arms.vertex_groups}
fist_ids=[v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if names[g.group].startswith(('hand_','index_','middle_','ring_','pinky_','thumb_')))>.9995]
assert len(fist_ids)>300
limbs,hidden=fit.append_limbs(rig,donor)
new=unmasked_world(bpy.data.objects[fit.HANDS]);fist_error=float(np.max(np.abs(new[fist_ids]-old[fist_ids])))
assert fist_error<3e-6,fist_error
mace=bpy.data.objects['Cataphract_Mace'];hand_mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@mace.matrix_world
finish=fit.steel_mace(mace)
report=guard.inspect(rig);controls.validate(rig,setup)
print('## fitting',json.dumps(limbs),flush=True)
print('## guard',json.dumps(report),flush=True)
safe_pose.require_safe(rig,setup)
for n,v in geo.items():assert geometry(bpy.data.objects[n])==v,n
for oname,bones in poses.items():
 for name,m in bones.items():assert max(abs(a-b) for x,y in zip(m,bpy.data.objects[oname].pose.bones[name].matrix_basis) for a,b in zip(x,y))<3e-6,(oname,name)
FILE=OUT/'_work/cataphract_varangian_limbs_dark_steel_r2.blend';FILE.parent.mkdir(exist_ok=True)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
record={'contract':contract,'scene':str(FILE.relative_to(R)),'sha256':sha(FILE),'limbs':limbs,'hidden_covered_layers':hidden,
 'mace':finish,'fist_vertices_checked':len(fist_ids),'fist_world_error_m':fist_error,'static_guard':report,'setup':setup,
 'protected_geometry':geo,'protected_pose_bases':poses,'protected_rest_matrices':rest,'mace_hand_mount':list(map(list,hand_mount)),
 'coverage':'Static mace rest only; original cloak cache preserved, new outfit motion/cloth interactions unvalidated.',
 'author_review':'pending','installed':False}
(OUT/'manifest.json').write_text(json.dumps(record,indent=2))
print('## saved limbs candidate',FILE,os.getpid(),flush=True)

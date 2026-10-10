"""Reopen both frozen scenes and compare the complete protected motion."""
import bpy,json,hashlib,math,sys
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
sys.path.insert(0,str(ROOT/'art/shared_motions'))
from apply_dense_human_dig import err
case=json.loads((H/'case.json').read_text());report=json.loads((OUT/'fit_checks.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=ROOT/case['source'];candidate=ROOT/report['candidate']['path']
assert sha(source)==case['source_sha256'] and sha(candidate)==report['candidate']['sha256']
shield=set(report['shield_parts']);hidden=set(report['hidden']);props=['B3_Shovel']+[f'R47_Dirt_Grain_{i:02}' for i in range(14)]
def meshes():
 return {o.name:hashlib.sha256(json.dumps({'v':[list(v.co) for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],'uv':[[list(v.uv) for v in l.data] for l in o.data.uv_layers],'weights':[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in o.data.vertices],'materials':[m.name if m else None for m in o.data.materials]},sort_keys=True).encode()).hexdigest() for o in bpy.data.objects if o.type=='MESH'}
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;rig=bpy.data.objects[report['rig']]
baseline_meshes=meshes();baseline_actions={o.name:o.animation_data.action.name if o.animation_data and o.animation_data.action else None for o in bpy.data.objects if o.name not in shield}
baseline_visibility={o.name:o.hide_render for o in bpy.data.objects if o.name not in hidden}
expected=[]
for q in range(769):
 f=1+q/2;scene.frame_set(math.floor(f),subframe=f%1)
 expected.append(({b.name:(rig.matrix_world@b.matrix).copy() for b in rig.pose.bones},{n:bpy.data.objects[n].matrix_world.copy() for n in props}))
bpy.ops.wm.open_mainfile(filepath=str(candidate));scene=bpy.context.scene;rig=bpy.data.objects[report['rig']]
assert meshes()==baseline_meshes,'Mesh/UV/material slots/weights changed'
assert baseline_actions=={o.name:o.animation_data.action.name if o.animation_data and o.animation_data.action else None for o in bpy.data.objects if o.name not in shield}
assert baseline_visibility=={o.name:o.hide_render for o in bpy.data.objects if o.name not in hidden}
assert all(bpy.data.objects[n].hide_render for n in hidden)
assert scene.frame_start==1 and scene.frame_end==385 and scene.render.fps/scene.render.fps_base==120
pose_error=prop_error=mount_error=0
for q,(bones,props_ref) in enumerate(expected):
 f=1+q/2;scene.frame_set(math.floor(f),subframe=f%1)
 pose_error=max(pose_error,max(err(rig.matrix_world@rig.pose.bones[n].matrix,m) for n,m in bones.items()))
 prop_error=max(prop_error,max(err(bpy.data.objects[n].matrix_world,m) for n,m in props_ref.items()))
 spine=rig.matrix_world@rig.pose.bones['spine_02'].matrix
 mount_error=max(mount_error,max(err(bpy.data.objects[n].matrix_world,spine@Matrix(m)) for n,m in report['spine_mounts'].items()))
assert max(pose_error,prop_error,mount_error)<2e-5
result={'passed':True,'source_sha256':sha(source),'candidate_sha256':sha(candidate),'reopened_samples':769,'bone_count':len(rig.pose.bones),'body_error_max':pose_error,'shovel_dirt_error_max':prop_error,'shield_mount_error_max':mount_error,'all_mesh_uv_material_slot_weight_hashes_equal':True,'protected_actions_equal':True,'only_bow_string_visibility_changed':True,'author_approved':False,'installed':False}
(OUT/'saved_checks.json').write_text(json.dumps(result,indent=2)+'\n');print('R79_REOPEN_PASS',result,flush=True)

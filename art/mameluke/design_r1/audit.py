"""Saved-scene static preservation/attachment checks, not motion acceptance."""
import bpy,json,hashlib,numpy as np,sys
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2];sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
def hash_geometry(o):
 return hashlib.sha256(json.dumps({'vertices':[v.co[:] for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],'uvs':{l.name:[x.uv[:] for x in l.data] for l in o.data.uv_layers},'weights':[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices],'groups':[g.name for g in o.vertex_groups]},sort_keys=True).encode()).hexdigest()
source=HERE/'_source/cataphract_frozen.blend';sourcehash=hashlib.sha256(source.read_bytes()).hexdigest();bpy.ops.wm.open_mainfile(filepath=str(source));geometry={o.name:hash_geometry(o) for o in bpy.context.scene.objects if o.type=='MESH'};rigs={o.name:{'rest':{b.name:list(map(list,b.matrix_local)) for b in o.data.bones},'pose':{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones}} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
manifest=json.loads((HERE/'manifest.json').read_text());candidate=Path(manifest['candidate']);assert hashlib.sha256(candidate.read_bytes()).hexdigest()==manifest['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update()
for n,h in geometry.items():assert hash_geometry(bpy.data.objects[n])==h,n
for n,h in rigs.items():
 o=bpy.data.objects[n];assert h=={'rest':{b.name:list(map(list,b.matrix_local)) for b in o.data.bones},'pose':{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones}},n
missing=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).exists()];assert not missing,missing
plates=bpy.data.objects['Mameluke_Overlapping_Scale_Plates'];back=bpy.data.objects['Mameluke_Scale_Armor_Backing'];co,tr=gk.world_mesh(plates);bvh=gk.world_bvh(back);dist=[bvh.find_nearest(Vector(p))[3] for p in co[9::10]]
assert len(dist)==sum(manifest['scale_counts_by_donor_component'].values());assert max(dist)<.02,max(dist)
helmet=bpy.data.objects['Mameluke_Seljuk_Eagle_Helmet'];assert helmet.parent_bone=='Head' and helmet.parent_type=='BONE'
assert hashlib.sha256(source.read_bytes()).hexdigest()==sourcehash
rec={'candidate_sha256':manifest['candidate_sha256'],'original_mesh_geometry_uv_weights_preserved':len(geometry),'original_rig_rest_and_pose_preserved':len(rigs),'unresolved_images':missing,'sampled_scale_centers':len(dist),'max_scale_center_distance_to_backing_mm':max(dist)*1000,'helmet_native_head_parent':True,'coverage':'Saved static scene; no complete-action contacts, cloth physics, native team mask export, sprite or runtime acceptance.','author_review':'pending'}
(HERE/'saved_checks.json').write_text(json.dumps(rec,indent=2));print('## saved static audit',json.dumps(rec),flush=True)

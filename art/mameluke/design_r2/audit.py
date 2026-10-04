"""Saved static appearance checks, not animation or runtime acceptance."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def geo(o):
 d={'co':[v.co[:] for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],
    'uvs':{l.name:[x.uv[:] for x in l.data] for l in o.data.uv_layers},
    'weights':[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices],
    'groups':[g.name for g in o.vertex_groups]}
 return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def rigstate(o):
 return {'rest':{b.name:list(map(list,b.matrix_local)) for b in o.data.bones},
         'pose':{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones}}
source=HERE/'_source/baseline.blend';before=sha(source)
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.view_layer.update()
meshes={o.name:geo(o) for o in bpy.context.scene.objects if o.type=='MESH'}
rigs={o.name:rigstate(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
transforms={o.name:list(map(list,o.matrix_world)) for o in bpy.context.scene.objects if o.type in ('MESH','ARMATURE')}
m=json.loads((HERE/'manifest.json').read_text());assert before==m['source_sha256']
p=Path(m['candidate']);assert sha(p)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update()
for name,h in meshes.items():assert geo(bpy.data.objects[name])==h,name
for name,h in rigs.items():assert rigstate(bpy.data.objects[name])==h,name
for name,t in transforms.items():assert list(map(list,bpy.data.objects[name].matrix_world))==t,name
missing=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).exists()]
assert not missing,missing
s=bpy.data.objects['Mameluke_Sabre'];assert s.parent_type=='BONE' and s.parent_bone=='hand_r'
grip=s.matrix_world@Vector(m['sabre_grip_local']);error=(grip-Vector(m['sabre_world_grip'])).length
assert error<1e-5,error
assert bpy.data.objects['Cataphract_Mace'].hide_render
assert not s.hide_render
wrap=bpy.data.objects['Mameluke_Broad_Folded_Cloth_Wrap_R2'];assert not wrap.hide_render
assert len(wrap.data.vertices)==4752
assert sha(source)==before
rec={'candidate_sha256':m['candidate_sha256'],'original_mesh_geometry_uv_weights_preserved':len(meshes),
     'original_rig_rest_and_pose_preserved':len(rigs),'original_object_world_transforms_preserved':len(transforms),
     'unresolved_images':missing,'sabre_native_hand_parent':True,'grip_alignment_mm':error*1000,
     'mace_hidden':True,'sash_visible_and_pelvis_weighted':all(len(v.groups)==1 and abs(v.groups[0].weight-1)<1e-6 for v in wrap.data.vertices),
     'coverage':'Saved static design. Visual grip review required; numeric alignment is not anatomical certification. Helmet/shield unresolved. No animation, physics, sprites, runtime or team mask acceptance.',
     'author_review':'pending'}
(HERE/'saved_checks.json').write_text(json.dumps(rec,indent=2));print('## static audit',json.dumps(rec),flush=True)

"""Reopen candidate; verify original armor restoration and R2 preservation."""
import bpy,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def geometry(o):
 d={'co':[v.co[:] for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],
    'uvs':{l.name:[x.uv[:] for x in l.data] for l in o.data.uv_layers},
    'weights':[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices],
    'groups':[g.name for g in o.vertex_groups]}
 return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def rigstate(o):return {'rest':{b.name:list(map(list,b.matrix_local)) for b in o.data.bones},'pose':{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones}}
def nodesig(mat):
 n=mat.node_tree.nodes;return {'nodes':[(x.name,x.type) for x in n],
 'images':[(x.name,x.image.name if x.image else None) for x in n if x.type=='TEX_IMAGE'],
 'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links]}
m=json.loads((HERE/'manifest.json').read_text());src=Path(m['source_scene']);assert sha(src)==m['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
geo={o.name:geometry(o) for o in bpy.context.scene.objects if o.type=='MESH'}
rigs={o.name:rigstate(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
transforms={o.name:list(map(list,o.matrix_world)) for o in bpy.context.scene.objects if o.type in ('MESH','ARMATURE')}
prior=bpy.data.objects['Mameluke_Scale_Armor_Backing'];expectedarmor=geometry(prior)
donor=bpy.data.objects[m['original_cataphract_donor']];donormat=nodesig(donor.data.materials[0])
normal=next(n for n in donor.data.materials[0].node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Normal'].links[0]
normal_socket=(normal.from_node.name,normal.from_socket.name)
p=Path(m['candidate']);assert sha(p)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update()
for name,h in geo.items():assert geometry(bpy.data.objects[name])==h,name
for name,h in rigs.items():assert rigstate(bpy.data.objects[name])==h,name
for name,t in transforms.items():assert list(map(list,bpy.data.objects[name].matrix_world))==t,name
a=bpy.data.objects[m['active_armor']];assert geometry(a)==expectedarmor
assert not a.hide_render and bpy.data.objects['Mameluke_Scale_Armor_Backing'].hide_render
assert nodesig(bpy.data.objects[m['original_cataphract_donor']].data.materials[0])==donormat
mat=a.data.materials[0];bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');link=bs.inputs['Normal'].links[0]
assert (link.from_node.name,link.from_socket.name)==normal_socket
assert all(n.name in mat.node_tree.nodes for n in bpy.data.objects[m['original_cataphract_donor']].data.materials[0].node_tree.nodes)
assert not any(n.type=='BUMP' for n in mat.node_tree.nodes),'No replacement scale/extra grain bump allowed'
missing=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).exists()];assert not missing
rec={'candidate_sha256':m['candidate_sha256'],'baseline_mesh_geometry_uv_weights_preserved':len(geo),
 'baseline_rigs_rest_pose_preserved':len(rigs),'baseline_object_transforms_preserved':len(transforms),
 'active_armor_geometry_equals_preserved_original_copy':True,'original_donor_material_unchanged':True,
 'original_plate_normal_connection_restored':True,'replacement_scale_shader_absent':True,
 'selected_plate_field_faces':m['selected_plate_field_faces'],'unresolved_images':missing,
 'coverage':'Saved static material correction. No new pose, animation, cloth, sprite or runtime checks; helmet/shield remain pending.','author_review':'pending'}
(HERE/'saved_checks.json').write_text(json.dumps(rec,indent=2));print('## saved R3 audit',json.dumps(rec),flush=True)

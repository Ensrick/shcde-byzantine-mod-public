"""Fresh-open geometry/pose preservation and unchanged print/tint networks."""
import hashlib
import itertools
import json
from pathlib import Path
import sys
import bpy
import numpy as np
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'));sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import selection
source,candidate,arrays,out=map(Path,sys.argv[sys.argv.index('--')+1:][:4])
assert not out.exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def value(v):
    return list(v) if hasattr(v,'__iter__') and not isinstance(v,str) else v


def network(socket,seen=None):
    seen=set() if seen is None else seen
    if not socket.is_linked:
        return value(getattr(socket,'default_value',None))
    link=socket.links[0];node=link.from_node
    if node.name in seen:
        return node.name
    seen=seen|{node.name}
    props={p:value(getattr(node,p)) for p in ('operation','blend_type','use_clamp','uv_map','attribute_name') if hasattr(node,p)}
    if node.type=='TEX_IMAGE':
        props['image']=node.image.name
    return [node.name,node.type,link.from_socket.name,props,[network(s,seen) for s in node.inputs]]


def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path));scene=bpy.context.scene
    meshes={}
    transforms={o.name:[list(row) for row in o.matrix_basis] for o in scene.objects}
    rigs={o.name:{b.name:[list(r) for r in b.matrix_basis] for b in o.pose.bones} for o in scene.objects if o.type=='ARMATURE'}
    rests={o.name:{b.name:[list(r) for r in b.matrix_local] for b in o.data.bones} for o in scene.objects if o.type=='ARMATURE'}
    for obj in scene.objects:
        if obj.type!='MESH':
            continue
        mesh=obj.data
        data=dict(co=[list(v.co) for v in mesh.vertices],groups=[g.name for g in obj.vertex_groups],
            weights=[[(g.group,g.weight) for g in v.groups] for v in mesh.vertices],
            faces=[(list(p.vertices),p.material_index,p.use_smooth) for p in mesh.polygons],
            uv={l.name:[list(v.uv) for v in l.data] for l in mesh.uv_layers},
            colors={l.name:[list(v.color) for v in l.data] for l in mesh.color_attributes})
        meshes[obj.name]=hashlib.sha256(json.dumps(data).encode()).hexdigest()
    bank=json.loads(scene['r12_bank']);signals={}
    rider={bank['copies'][k] for k in ('Hospitaller R11 | rider body','Hospitaller R11 | shoulder mantle','Hospitaller R11 | back cape')}
    for key,slots in bank['patterns'].items():
        for obj,materials in slots.items():
            if obj not in rider:
                continue
            for index,name in materials.items():
                mat=bpy.data.materials[name];nodes=mat.node_tree.nodes
                shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
                signals[key+'|'+obj+'|'+index]=dict(team=network(nodes[mat['r11_team_mask_node']].inputs[0]),
                    roughness=network(shader.inputs['Roughness']),metallic=network(shader.inputs['Metallic']))
    images=[]
    for entry in json.loads((arrays/'images.json').read_text())['images']:
        image=bpy.data.images[entry['name']];pixels=np.empty(image.size[0]*image.size[1]*4,np.float32);image.pixels.foreach_get(pixels)
        digest=hashlib.sha256(pixels.tobytes()).hexdigest();assert digest==entry['pixel_sha256'],image.name
        images.append(dict(name=image.name,pixel_sha256=digest))
    return meshes,transforms,rigs,rests,signals,images


before=capture(source);after=capture(candidate)
assert before==after
scene=bpy.context.scene;bank=json.loads(scene['r12_bank']);rollback=json.loads(scene['r16_rollback_bank'])
derived=json.loads(scene['r16_cleanup'])['materials']
assert len(derived)==27
for old,entry in derived.items():
    assert old in bpy.data.materials and bpy.data.materials[old].use_fake_user
    mat=bpy.data.materials[entry['material']];assert mat.use_fake_user and mat['r16_original_material']==old
    for role in ('diffuse','normal'):
        assert mat.node_tree.nodes['R16 reversible '+role].inputs[0].is_linked
        assert mat.node_tree.nodes['R16 clean '+role].image.packed_file
    if old.startswith('R14 guarded gloves'):
        assert mat.node_tree.nodes['R16 cloth-only diffuse'].inputs[0].links[0].from_node.name=='R14 exclude actual glove regions'
count=0
for args in itertools.product(('hospitaller','templar','jerusalem'),('white_on_team','team_on_white','quartered'),bank['shields'],('steel','gold'),(False,True)):
    selection.select(scene,*args);count+=1
    for obj,slots in bank['patterns'][args[0]+'/'+args[1]].items():
        for index,name in slots.items():
            assert bpy.data.objects[obj].data.materials[int(index)].name==name
selection.select(scene,'hospitaller','white_on_team','heater','gold',True)
report=dict(state='PROPOSED',source_sha256=sha(source),candidate_sha256=sha(candidate),raw_meshes_exact=len(before[0]),
    all_object_local_matrices_pose_bases_rest_matrices_exact=True,uv_weights_colors_faces_exact=True,
    team_roughness_metallic_networks_exact=len(before[4]),original_packed_images_exact=before[5],
    derived_cloth_materials=27,appearance_combinations=count,original_material_rollback_available=True,
    scope='Material-only static preservation, not new motion, joint, contact or in-game acceptance.')
out.write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)

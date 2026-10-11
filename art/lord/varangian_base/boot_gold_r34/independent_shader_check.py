"""Independent exact saved boot-gold shader review; no native writes."""
import bpy,json,sys,hashlib
import numpy as np
from pathlib import Path
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
root=Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34')
plan=json.loads(Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/boot_gold_r34/PLAN.json').read_text())
build=json.loads((root/'candidate/build.json').read_text());native=Path(bpy.data.filepath)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(native)==build['candidate_sha256'];assert build['source_sha256']=='2602e2088f25c5c585d3ddd71059f4e7004cc5d5b757a3c8af5076e3ddbe1d5f'
def val(x):
 if isinstance(x,(bool,str,int,float)) or x is None:return x
 try:return list(x)
 except:return str(x)
def node(n):
 fields={p:val(getattr(n,p)) for p in ['operation','blend_type','data_type','factor_mode','clamp_factor','clamp_result','layer_name','attribute_name','noise_dimensions','normalize','space','uv_map','interpolation','projection','extension','is_active_output'] if hasattr(n,p)}
 return dict(type=n.bl_idname,fields=fields,image=getattr(getattr(n,'image',None),'name',None),inputs=[dict(name=s.name,identifier=s.identifier,value=val(s.default_value)) for s in n.inputs if hasattr(s,'default_value')])
def links(m):return set((l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links)
source=bpy.data.materials['varangian_armour_bg'];copy=bpy.data.materials['Lord_R34_Gold_Boot_Splints'];nt=copy.node_tree
assert {k:val(source[k]) for k in source.keys()}=={k:val(copy[k]) for k in copy.keys()}
assert tuple(source.diffuse_color)==tuple(copy.diffuse_color)
assert not copy.animation_data and not nt.animation_data and not copy.get('team_colour') and not copy.get('lord_team_colour')
for n in source.node_tree.nodes:
 assert node(n)==node(nt.nodes[n.name]),('Protected inherited node changed',n.name)
 if getattr(n,'image',None):assert nt.nodes[n.name].image==n.image
assert len(nt.nodes)==len(source.node_tree.nodes)+6
expected={
 ('R34 native splint atlas','UV','R34 original atlas Y','Vector'),
 ('R34 original atlas Y','Y','R34 splint region only','Value'),
 ('R34 splint region only','Value','R34 original metal within splints','Value'),
 ('Image Texture.001','Color','R34 original metal within splints','Value'),
 ('Image Texture','Color','R34 matching forearm worn gold','Color1'),
 ('R34 original metal within splints','Value','R34 preserve leather and upper fittings','Fac'),
 ('Image Texture','Color','R34 preserve leather and upper fittings','Color1'),
 ('R34 matching forearm worn gold','Color','R34 preserve leather and upper fittings','Color2'),
 ('R34 preserve leather and upper fittings','Color','Principled BSDF','Base Color')}
assert links(copy)==(links(source)-{('Image Texture','Color','Principled BSDF','Base Color')})|expected
uv=nt.nodes['R34 native splint atlas'];assert uv.bl_idname=='ShaderNodeUVMap' and uv.uv_map=='meshId1-tex0'
sep=nt.nodes['R34 original atlas Y'];assert sep.bl_idname=='ShaderNodeSeparateXYZ'
gate=nt.nodes['R34 splint region only'];assert gate.operation=='LESS_THAN' and gate.inputs[1].default_value==bpy.data.materials['Lord_R38_Gold_07'].node_tree.nodes['Math.001'].inputs[1].default_value
assert gate.inputs[0].links[0].from_socket==sep.outputs['Y']
mask=nt.nodes['R34 original metal within splints'];assert mask.operation=='MULTIPLY'
assert mask.inputs[0].links[0].from_socket==gate.outputs[0] and mask.inputs[1].links[0].from_socket==nt.nodes['Image Texture.001'].outputs['Color']
tint=nt.nodes['R34 matching forearm worn gold'];assert tint.blend_type=='MULTIPLY' and tint.inputs[0].default_value==1
assert tuple(tint.inputs[2].default_value)==tuple(bpy.data.materials['Lord_R38_Gold_07'].node_tree.nodes['Warm gold, original worn detail'].inputs[2].default_value)
assert tint.inputs[1].links[0].from_socket==nt.nodes['Image Texture'].outputs['Color']
mix=nt.nodes['R34 preserve leather and upper fittings'];assert mix.blend_type=='MIX'
assert mix.inputs[0].links[0].from_socket==mask.outputs[0]
assert mix.inputs[1].links[0].from_socket==nt.nodes['Image Texture'].outputs['Color']
assert mix.inputs[2].links[0].from_socket==tint.outputs[0]
b=nt.nodes['Principled BSDF'];assert not b.inputs['Alpha'].is_linked and b.inputs['Alpha'].default_value==1
ob=bpy.data.objects['Varangian_Armour_BG'];assert len(ob.material_slots)==2
assert ob.material_slots[0].link=='OBJECT' and ob.material_slots[0].material==copy
assert ob.material_slots[1].link=='DATA' and ob.material_slots[1].material.name=='Lord_R38_Gold_07'
assert [m.name for m in ob.data.materials]==['varangian_armour_bg','Lord_R38_Gold_07']
assert len(ob.data.vertices)==5455 and len(ob.data.polygons)==6235
for name,material in [('Male_Peasant_Legs','Lord_R33_Purple_Trousers'),('Lord_R30_Proximal_Shoulder_Underlay_l','Lord_R33_Purple_Arm_Cloth'),('Lord_R30_Proximal_Shoulder_Underlay_r','Lord_R33_Purple_Arm_Cloth'),('Lord_R32_Elbow_Underlay_l','Lord_R33_Purple_Arm_Cloth'),('Lord_R32_Elbow_Underlay_r','Lord_R33_Purple_Arm_Cloth')]:assert bpy.data.objects[name].material_slots[0].material.name==material
for name in ['Lord_R26_Rigid_Bracer_l','Lord_R26_Rigid_Bracer_r']:assert bpy.data.objects[name].material_slots[0].material.name=='Lord_R38_Gold_07'
bpy.context.scene.frame_set(240);bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();layer=mesh.uv_layers['meshId1-tex0'];im=nt.nodes['Image Texture.001'].image;pix=np.array(im.pixels[:],dtype=float).reshape(im.size[1],im.size[0],4)
centers=np.array([np.array([layer.data[i].uv[:] for i in p.loop_indices]).mean(0) for p in mesh.polygons]);m=pix[np.clip((centers[:,1]*im.size[1]).astype(int),0,im.size[1]-1),np.clip((centers[:,0]*im.size[0]).astype(int),0,im.size[0]-1),0]
g=centers[:,1]<gate.inputs[1].default_value;factor=m*g
assert int(((m>=.5)&g).sum())==1006 and int(((m>=.5)&~g).sum())==280
assert (factor[~g]==0).all() and (factor[m==0]==0).all()
assert len(mesh.vertices)==2876 and len(mesh.polygons)==3832 and all(p.material_index==0 for p in mesh.polygons)
ev.to_mesh_clear()
report=dict(status='PASS independent saved native boot gold shader review',candidate=str(native),candidate_sha256=sha(native),source_sha256=build['source_sha256'],original_copy_nodes='EXACT every original source node/default/image and every link except private-copy albedo connection to Base Color',private_mask_tint='EXACT six added nodes; correct UV layer, strict Y threshold, raw metallic multiplier, gold multiplier and leather-source branch',forearm_reference='EXACT tint RGBA and source atlas-Y threshold',pbr='ORIGINAL Metallic/Roughness/Normal/Alpha preserved with original packed image pointers',object_scope='ONLY Varangian_Armour_BG effective slot0 OBJECT; DATA slots and effective slot1 remain original',purple_assignments='ALL FIVE R33 private purple assignments present; parent state check protects full shaders',source_atlas_samples=dict(lower_atlas_high_metal_faces=1006,upper_atlas_high_metal_faces_preserved=280,upper_atlas_mask_zero=True,zero_metal_mask_zero=True),native_saves=0,limits='Shader/slot and nonempty sampled UV mask verification only; parent original-state/full-motion protection and visual/video review remain separate. No in-game or whole-model acceptance.')
(out/'SAVED_SHADER_REVIEW.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## R34 independent saved exact shader PASS',flush=True)

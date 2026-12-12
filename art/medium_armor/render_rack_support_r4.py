"""Calibrated peg-through-armhole visibility, approved armor read-only."""
from pathlib import Path
import bpy,math,json,hashlib
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'local_blends/medium_rack_r2.blend'
OUT=HERE/'review/rack_r4';OUT.mkdir(parents=True,exist_ok=True)
sha=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene;root=bpy.data.objects['Medium_Armour_Carry_Root']
scene.render.resolution_x=scene.render.resolution_y=64;scene.render.resolution_percentage=100
scene.camera.data.ortho_scale=64/46;scene.cycles.samples=64
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
armors=[obj for obj in scene.objects if obj.type=='MESH' and not obj.hide_render]
original_materials={obj.name:list(obj.data.materials) for obj in armors}
holdout=bpy.data.materials.new('R4 diagnostic armor holdout');holdout.use_nodes=True
nodes=holdout.node_tree.nodes;nodes.clear();h=nodes.new('ShaderNodeHoldout');o=nodes.new('ShaderNodeOutputMaterial')
holdout.node_tree.links.new(h.outputs[0],o.inputs['Surface'])
for obj in armors:obj.data.materials.clear();obj.data.materials.append(holdout)
bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.065,depth=1.1)
rod=bpy.context.object;rod.name='Diagnostic native peg axis';rod.parent=root
rod.rotation_euler=(0,math.pi/2,0)
white=bpy.data.materials.new('R4 diagnostic white rod');white.use_nodes=True
nodes=white.node_tree.nodes;nodes.clear();e=nodes.new('ShaderNodeEmission');o=nodes.new('ShaderNodeOutputMaterial')
e.inputs['Color'].default_value=(1,1,1,1)
white.node_tree.links.new(e.outputs[0],o.inputs['Surface']);rod.data.materials.append(white)
receipts=[]
for name,z in [('calibrated',.050),('original_height',.025),('raised_2px',-.025),('raised_4px',-.075)]:
    rod.location=(0,0,z)
    for obj in armors:obj.hide_render=False
    scene.render.filepath=str(OUT/f'{name}_visible.png');bpy.ops.render.render(write_still=True)
    for obj in armors:obj.hide_render=True
    scene.render.filepath=str(OUT/f'{name}_full.png');bpy.ops.render.render(write_still=True)
    bpy.context.view_layer.update()
    p=world_to_camera_view(scene,scene.camera,root.matrix_world@Vector((0,0,z)))
    receipts.append({'name':name,'peg_local_z':z,'peg_projected_center':[p.x*64,(1-p.y)*64]})
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==sha
(HERE/'rack_r4_support_receipt.json').write_text(json.dumps({'source_sha256_unchanged':sha,'rod_radius':.065,
    'rod_direction':'garment shoulder axis','probes':receipts,
    'purpose':'Occlusion diagnostic, native wood remains final artwork; no saved mesh/material edits'},indent=2))
print('R4 peg visibility probes rendered; approved armor scene unchanged.')

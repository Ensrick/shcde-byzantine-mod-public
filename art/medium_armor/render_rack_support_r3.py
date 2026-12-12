"""Visibility-only support proxy; does not modify the approved armor scene.

The native wooden pegs remain the visible artwork. A white rod aligned with
the garment's shoulder axis identifies which native peg pixels may appear
in front of, or through, its openings.
"""
from pathlib import Path
import bpy,math,json,hashlib
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
HERE=Path(__file__).resolve().parent
SOURCE=HERE/'local_blends/medium_rack_r2.blend'
OUT=HERE/'review/rack_r3';OUT.mkdir(parents=True,exist_ok=True)
sha=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene;root=bpy.data.objects['Medium_Armour_Carry_Root']
scene.render.resolution_x=scene.render.resolution_y=64;scene.render.resolution_percentage=100
scene.camera.data.ortho_scale=64/46;scene.cycles.samples=64
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
holdout=bpy.data.materials.new('Diagnostic armor holdout');holdout.use_nodes=True
nodes=holdout.node_tree.nodes;nodes.clear();h=nodes.new('ShaderNodeHoldout');o=nodes.new('ShaderNodeOutputMaterial')
holdout.node_tree.links.new(h.outputs[0],o.inputs['Surface'])
armors=[obj for obj in scene.objects if obj.type=='MESH' and not obj.hide_render]
for obj in armors:
    obj.data.materials.clear();obj.data.materials.append(holdout)
bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.0275,depth=1.1)
rod=bpy.context.object;rod.name='Diagnostic_existing_peg';rod.parent=root
rod.location=(0,0,.13);rod.rotation_euler=(0,math.pi/2,0)
white=bpy.data.materials.new('Diagnostic white rod');white.use_nodes=True
nodes=white.node_tree.nodes;nodes.clear();e=nodes.new('ShaderNodeEmission');o=nodes.new('ShaderNodeOutputMaterial')
e.inputs['Color'].default_value=(1,1,1,1);e.inputs['Strength'].default_value=1
white.node_tree.links.new(e.outputs[0],o.inputs['Surface']);rod.data.materials.append(white)
scene.render.filepath=str(OUT/'peg_visible.png');bpy.ops.render.render(write_still=True)
for obj in armors:obj.hide_render=True
scene.render.filepath=str(OUT/'peg_unoccluded.png');bpy.ops.render.render(write_still=True)
bpy.context.view_layer.update()
support=root.matrix_world@Vector((0,0,.13))
p=world_to_camera_view(scene,scene.camera,support)
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==sha
(HERE/'rack_r3_support_receipt.json').write_text(json.dumps({
    'approved_scene_sha256_unchanged':sha,'support_axis':'Original garment X, parallel to the native crossbar',
    'support_above_prop_origin_m':.13,'support_point_in_64px_canvas':[p.x*64,(1-p.y)*64],
    'proxy_radius_m':.0275,'proxy_length_m':1.1,'purpose':'Visibility mask only; native wood pixels are retained',
    'scope':'Read-only scene, no material or mesh edits saved; 2D rack fitting remains a separate composite'},indent=2))
print('Support visibility masks ready; approved model unchanged.')

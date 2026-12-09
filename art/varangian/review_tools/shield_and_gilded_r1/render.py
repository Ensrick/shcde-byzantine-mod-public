"""Compare shield paint and a material-only fire-gilded finish on the current gear."""
import importlib.util
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *

assert sha(SOURCE)==SOURCE_HASH
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
renderer = VAR/'composite_review/render.py'
spec = importlib.util.spec_from_file_location('varangian_render',renderer)
production = importlib.util.module_from_spec(spec)
spec.loader.exec_module(production)

cataphract = ROOT/'art/cataphract/review/variant_fit_finish_r114'
sys.path.insert(0,str(cataphract))
from materials import calibrated_gold

scene = bpy.context.scene
scene.frame_set(0)
production.setup_camera(480,16)
production.rs.set_view(scene,production.CFG['render']['view_transform'],production.CFG['render']['look'])
scene.render.use_persistent_data = True
frames = MEDIA/'stills'
files = {}


def view(focus, direction, span, size):
    camera = scene.camera
    direction = Vector(direction).normalized()
    camera.location = Vector(focus)+8*direction
    camera.rotation_euler = (-direction).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale = span
    scene.render.resolution_x,scene.render.resolution_y = size
    bpy.context.view_layer.update()


def shot(name):
    path = frames/f'{name}.png'
    production.shot(path)
    files[name] = sha(path)


def finish_copy(source, role):
    if role == 'silver':
        material = source.copy()
        material.name = 'Varangian silver trim | '+source.name
        nodes = material.node_tree.nodes
        links = material.node_tree.links
        shader = next(node for node in nodes if node.type=='BSDF_PRINCIPLED')
        slot = shader.inputs['Base Color']
        mono = nodes.new('ShaderNodeRGBToBW')
        if slot.is_linked:
            links.new(slot.links[0].from_socket,mono.inputs[0])
        else:
            mono.inputs[0].default_value = slot.default_value
        tint = nodes.new('ShaderNodeMixRGB')
        tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1
        tint.inputs[2].default_value = (1.12,1.23,1.35,1)
        links.new(mono.outputs[0],tint.inputs[1])
        links.new(tint.outputs[0],slot)
    else:
        material = calibrated_gold(source,'lamellar' if role=='torso' else role)
        material.name = 'Varangian fire-gilded | '+source.name
        if role == 'torso':
            tree = material.node_tree
            shader = next(node for node in tree.nodes if node.type=='BSDF_PRINCIPLED')
            output = shader.inputs['Base Color']
            gilded = output.links[0].from_socket
            trim = tree.nodes.new('ShaderNodeTexImage')
            trim.image = bpy.data.images.load(str(VAR/'composite_review/gold_trim_candidate/trim_mask.png'),check_existing=True)
            trim.image.colorspace_settings.name = 'Non-Color'
            original = tree.nodes.new('ShaderNodeTexImage')
            original.image = bpy.data.images.load(
                str(VAR/'composite_review/rest_posture_round3/trim_diagnostic/armour_albedo.png'),check_existing=True)
            original.image.colorspace_settings.name = 'sRGB'
            mono = tree.nodes.new('ShaderNodeRGBToBW')
            tree.links.new(original.outputs['Color'],mono.inputs[0])
            silver = tree.nodes.new('ShaderNodeMixRGB')
            silver.blend_type = 'MULTIPLY'
            silver.inputs[0].default_value = 1
            silver.inputs[2].default_value = (1.04,1.13,1.24,1)
            tree.links.new(mono.outputs[0],silver.inputs[1])
            mask = tree.nodes.new('ShaderNodeMath')
            mask.operation = 'MULTIPLY'
            mask.inputs[1].default_value = 2
            mask.use_clamp = True
            tree.links.new(trim.outputs['Color'],mask.inputs[0])
            mix = tree.nodes.new('ShaderNodeMixRGB')
            tree.links.new(mask.outputs[0],mix.inputs[0])
            tree.links.new(gilded,mix.inputs[1])
            tree.links.new(silver.outputs[0],mix.inputs[2])
            tree.links.new(mix.outputs[0],output)
    return material


roles = {'Varangian_Armour_Torso':'torso','Varangian_Armour_BG':'lamellar',
         'Varangian_Helmet_Steel':'helmet','Varangian_Helmet_Gold':'silver'}
objects = [obj for obj in scene.objects if obj.type=='MESH' and not obj.hide_render]
swaps = [(obj,index,slot.material,roles[obj.name])
         for obj in objects if obj.name in roles for index,slot in enumerate(obj.material_slots)
         if slot.material and not slot.material.get('team_colour')
         and not slot.material.get('team_color_region') and 'padded' not in slot.material.name.lower()]
assert {obj.name for obj,_,_,_ in swaps} == set(roles), [(o.name,s.name) for o,_,s,_ in swaps]
assert len(swaps)==4, [(o.name,s.name) for o,_,s,_ in swaps]
swaps += [(obj,index,slot.material,'silver') for obj in objects for index,slot in enumerate(obj.material_slots)
          if slot.material and slot.material.name=='Antique bronze clasp']
assert not frames.exists() or not any(frames.iterdir())
frames.mkdir(parents=True,exist_ok=True)
shield = bpy.data.objects['Varangian_Core_danish_axe_Shield']
paint = bpy.data.objects['Composite_Only_Petal_Paint_danish_axe']
assert paint.parent == shield and not paint.hide_render and len(paint.data.materials)==1
current_paint = paint.data.materials[0]
view((-.16,0,.90),(.27,-1,.18),2.18,(440,600))
shot('steel')
for obj,index,source,role in swaps:
    slot = obj.material_slots[index]
    slot.link = 'OBJECT'
    slot.material = finish_copy(source,role)
shot('gilded')

# Render the exact board and annulus with their local geometry and UVs.
for obj in objects:
    obj.hide_render = True
board = bpy.data.objects.new('Varangian isolated shield board',shield.data)
scene.collection.objects.link(board)
board.matrix_world = Matrix.Translation((0,0,1)) @ Matrix.Rotation(radians(180),4,'Z')
face = bpy.data.objects.new('Varangian isolated paint',paint.data.copy())
scene.collection.objects.link(face)
face.parent = board
face.matrix_parent_inverse = Matrix.Identity(4)
face.matrix_basis = Matrix.Identity(4)
view((0,0,1),(0,-1,0),.945,(340,340))
shot('previous_red')


def board_paint(pattern, team):
    material = current_paint.copy()
    material.name = f'Varangian paint | {pattern} | {team}'
    tree = material.node_tree
    shader = next(node for node in tree.nodes if node.type=='BSDF_PRINCIPLED')
    for socket,filename,colorspace in [('Base Color',f'{pattern}_{team}.png','sRGB'),
                                      ('Roughness',f'{pattern}_roughness.png','Non-Color')]:
        image = bpy.data.images.load(str(WORK/'textures'/filename),check_existing=True)
        image.colorspace_settings.name = colorspace
        node = shader.inputs[socket].links[0].from_node
        assert node.type=='TEX_IMAGE'
        node.image = image
    mask = tree.nodes.new('ShaderNodeTexImage')
    mask.name = 'Sprite_Team_Mask_Varangian_Shield'
    mask.image = bpy.data.images.load(str(WORK/'textures'/f'{pattern}_team_mask.png'),check_existing=True)
    mask.image.colorspace_settings.name = 'Non-Color'
    material['team_colour'] = True
    return material


for pattern in PATTERNS:
    for team in ('red','blue'):
        face.data.materials[0] = board_paint(pattern,team)
        shot(f'{pattern}_{team}')

assert sha(SOURCE)==SOURCE_HASH
write('render_receipt.json',dict(source=str(SOURCE),source_sha256=SOURCE_HASH,files=files,
      finish=[dict(object=obj.name,source_material=source.name,role=role) for obj,_,source,role in swaps],
      cataphract_recipe_sha256=sha(cataphract/'materials.py'),
      status='Appearance preview. Per-design atlases and runtime selection pending.'))

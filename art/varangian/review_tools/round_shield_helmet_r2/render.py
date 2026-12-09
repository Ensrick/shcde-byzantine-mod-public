"""Review the isolated bossless parts, paint, and the matched gilded helmet."""
import importlib.util
from math import cos, pi, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *

audit = json.loads((WORK/'probe.json').read_text(encoding='utf-8'))
assert sha(SOURCE)==SOURCE_HASH==audit['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
renderer = VAR/'composite_review/render.py'
spec = importlib.util.spec_from_file_location('varangian_render',renderer)
production = importlib.util.module_from_spec(spec)
spec.loader.exec_module(production)
scene = bpy.context.scene
scene.frame_set(0)
production.setup_camera(450,16)
production.rs.set_view(scene,production.CFG['render']['view_transform'],production.CFG['render']['look'])
scene.render.use_persistent_data = True
stills = MEDIA/'stills'
stills.mkdir(parents=True,exist_ok=False)
files = {}

# Execute only the previous copy helper. Its material behavior is the exact
# reference for the approved torso and for the helmet comparison.
recipe = R1/'render.py'
assert sha(recipe)=='82ca43272b426c1f1ac489457fa5ad4871f5cebef9914113fd3a92c2c8da3ccc'
sys.path.insert(0,str(ROOT/'art/cataphract/review/variant_fit_finish_r114'))
from materials import calibrated_gold

code = recipe.read_text(encoding='utf-8').split('def finish_copy(',1)[1].split('\n\nroles = ',1)[0]
exec(compile('def finish_copy('+code,str(recipe),'exec'))


def camera(focus, direction, span, size):
    direction = Vector(direction).normalized()
    scene.camera.location = Vector(focus)+8*direction
    scene.camera.rotation_euler = (-direction).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.ortho_scale = span
    scene.render.resolution_x,scene.render.resolution_y = size
    bpy.context.view_layer.update()


def shot(name):
    path = stills/f'{name}.png'
    production.shot(path)
    files[name] = sha(path)


def assign(obj, index, material):
    slot = obj.material_slots[index]
    slot.link = 'OBJECT'
    slot.material = material


objects = [obj for obj in scene.objects if obj.type=='MESH' and not obj.hide_render]
roles = {'Varangian_Armour_Torso':'torso','Varangian_Armour_BG':'lamellar',
         'Varangian_Helmet_Steel':'helmet','Varangian_Helmet_Gold':'silver'}
for obj in objects:
    for index,slot in enumerate(obj.material_slots):
        material = slot.material
        if material is None or material.get('team_colour') or 'padded' in material.name.lower():
            continue
        role = 'silver' if material.name=='Antique bronze clasp' else roles.get(obj.name)
        if role:
            assign(obj,index,finish_copy(material,role))

helmet = bpy.data.objects['Varangian_Helmet_Steel']
camera((.01,0,1.24),(.26,-1,.16),1.18,(420,460))
shot('helmet_before')

# The helmet has a constant steel shader on its custom mesh. Give the shell
# the plates' warmer gold ratios and textured roughness using object space,
# without projecting a texture UV set from a different helmet.
previous = helmet.material_slots[0].material
matched = previous.copy()
matched.name = 'Varangian matching fire-gilded helmet shell'
tree = matched.node_tree
shader = next(node for node in tree.nodes if node.type=='BSDF_PRINCIPLED')
coord = tree.nodes.new('ShaderNodeTexCoord')
noise = tree.nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value = 48
noise.inputs['Detail'].default_value = 3
tree.links.new(coord.outputs['Generated'],noise.inputs['Vector'])
ramp = tree.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = .2
ramp.color_ramp.elements[0].color = (.178,.111,.036,1)
ramp.color_ramp.elements[1].position = .8
ramp.color_ramp.elements[1].color = (.278,.174,.058,1)
tree.links.new(noise.outputs['Fac'],ramp.inputs[0])
tree.links.new(ramp.outputs['Color'],shader.inputs['Base Color'])
rough = tree.nodes.new('ShaderNodeMapRange')
rough.inputs['To Min'].default_value = .34
rough.inputs['To Max'].default_value = .51
tree.links.new(noise.outputs['Fac'],rough.inputs['Value'])
tree.links.new(rough.outputs['Result'],shader.inputs['Roughness'])
shader.inputs['Metallic'].default_value = .86
assign(helmet,0,matched)
shot('helmet_after')
camera((.01,0,1.36),(-.57,-1,.10),.80,(380,380))
shot('helmet_quarter')

shield = bpy.data.objects[SHIELD]
paint = bpy.data.objects[PAINT]
paint_material = paint.data.materials[0]
source_mesh = shield.data
parts = audit['shield_components']
remove = {index for part in parts if part['radius_m']<.13 for index in part['ids']}
assert len(parts)==4 and len(remove)==467 and len(source_mesh.vertices)==851
bossless = source_mesh.copy()
mesh = bmesh.new()
mesh.from_mesh(bossless)
mesh.verts.ensure_lookup_table()
bmesh.ops.delete(mesh,geom=[mesh.verts[i] for i in sorted(remove)],context='VERTS')
mesh.to_mesh(bossless)
mesh.free()
assert len(bossless.vertices)==384 and len(source_mesh.vertices)==851
assert max(v.co.y for v in bossless.vertices)<.021
# Existing board and rim keep every original vertex, face and UV except the
# two detached boss components. A continuous paint disk covers the face.
radius = max(part['radius_m'] for part in parts if len(part['ids'])==128)
front_y = .0148


def paint_disk(inner):
    verts = []
    count = 128
    for i in range(count):
        angle = 2*pi*i/count
        for r in (inner,radius-.0007):
            verts.append((r*sin(angle),front_y,r*cos(angle)))
    faces = [(2*i,2*i+1,2*((i+1)%count)+1,2*((i+1)%count)) for i in range(count)]
    if inner==0:
        verts = [verts[i] for i in range(1,len(verts),2)]
        faces = [tuple(reversed(range(count)))]
    data = bpy.data.meshes.new('Varangian paint surface')
    data.from_pydata(verts,[],faces)
    data.update()
    uv = data.uv_layers.new()
    for face in data.polygons:
        for loop in face.loop_indices:
            v = data.vertices[data.loops[loop].vertex_index].co
            uv.data[loop].uv = (.5+v.x/(2*radius),.5+v.z/(2*radius))
    data.materials.append(paint_material)
    return data


def paint_variant(key, team):
    material = paint_material.copy()
    material.name = f'Varangian {key} | {team}'
    tree = material.node_tree
    shader = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    for socket,suffix,space in [('Base Color',team,'sRGB'),('Roughness','roughness','Non-Color')]:
        node = shader.inputs[socket].links[0].from_node
        node.image = bpy.data.images.load(str(WORK/'textures'/f'{key}_{suffix}.png'),check_existing=True)
        node.image.colorspace_settings.name = space
    mask = tree.nodes.new('ShaderNodeTexImage')
    mask.name = 'Sprite_Team_Mask_Varangian_R2'
    mask.image = bpy.data.images.load(str(WORK/'textures'/f'{key}_mask.png'),check_existing=True)
    mask.image.colorspace_settings.name = 'Non-Color'
    material['team_colour'] = True
    return material


for obj in objects:
    obj.hide_render = True
board = bpy.data.objects.new('Static Varangian board',source_mesh)
scene.collection.objects.link(board)
board.matrix_world = Matrix.Translation((0,0,1))@Matrix.Rotation(pi,4,'Z')
full_paint = paint_disk(0)
annulus = paint_disk(.117)
face = bpy.data.objects.new('Static Varangian paint',annulus)
scene.collection.objects.link(face)
face.parent = board
camera((0,0,1),(0,-1,0),.995,(340,340))
face.data.materials[0] = paint_variant('petals','before_red')
shot('petal_previous')
for key in PATTERNS:
    board.data = source_mesh if key=='petals' else bossless
    face.data = annulus if key=='petals' else full_paint
    for team in ('red','blue'):
        face.data.materials[0] = paint_variant(key,team)
        shot(f'{key}_{team}')
board.data = bossless
face.data = full_paint
face.data.materials[0] = paint_variant('chi_rho','red')
camera((0,0,1),(.75,-1,.38),1.02,(340,340))
shot('chi_rho_angle')

# Persist the two board meshes and paint surfaces independently of the review
# scene so later export can link the accepted variant without editing actions.
material_set = {paint_variant(key,'neutral') for key in PATTERNS}
for material in material_set | {matched}:
    material.use_fake_user = True
    for node in material.node_tree.nodes:
        if node.type=='TEX_IMAGE' and node.image and not node.image.packed_file:
            node.image.pack()
bossless.name = 'Varangian round shield | bossless'
annulus.name = 'Varangian shield paint | annulus'
full_paint.name = 'Varangian shield paint | full face'
library = WORK/'appearance_library.blend'
assert not library.exists()
bpy.data.libraries.write(str(library),material_set | {matched,bossless,annulus,full_paint},fake_user=True,compress=True)
assert sha(SOURCE)==SOURCE_HASH
save('render.json',dict(source_sha256=SOURCE_HASH,files=files,
     boss_removal={'source_vertices':851,'removed_vertices':len(remove),'retained_vertices':384,'retained_uv':True},
     library_sha256=sha(library),helmet_shell={'roughness_range':[.34,.51],'metallic':.86,
     'surface':'warm gold albedo and procedural roughness on the shell, original silver trim and mail'}))

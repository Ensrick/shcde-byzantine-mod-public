"""Bounded medium-armor candidate: unchanged R1 chest + donor shoulders.

Headless Blender 4.4. Produces review renders only, never installed sprites.
Native-pixel renders use the existing sprite camera and native-v7 lighting.
"""
from pathlib import Path
import bpy, bmesh, hashlib, json, math, struct
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'varangian/gear/_source/prepared/varangian_armour.blend'
R1 = HERE / 'local_blends/medium_chest_r1.blend'
OUT = HERE / 'review/carry_r2'
OUT.mkdir(parents=True, exist_ok=True)
CONFIG = HERE.parent / 'hoplite/sprites/sprite_config.json'
cfg = json.loads(CONFIG.read_text())
source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
assert source_hash == 'cd989efeaa02505c8d46a3909f7a2f85dfe4257814af3900a295b18d99b92c96'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def append(path, name):
    with bpy.data.libraries.load(str(path), link=False) as (_, dst):
        dst.objects = [name]
    obj = dst.objects[0]
    scene.collection.objects.link(obj)
    return obj

def mesh_hash(obj):
    h = hashlib.sha256()
    for v in obj.data.vertices:
        h.update(struct.pack('<3f', *v.co))
    for p in obj.data.polygons:
        h.update(struct.pack('<'+'I'*len(p.vertices), *p.vertices))
    for layer in obj.data.uv_layers:
        for uv in layer.data:
            h.update(struct.pack('<2f', *uv.uv))
    return h.hexdigest()

chest = append(R1, 'Medium_Armour_Nordwar_Chest_Only')
chest_before = mesh_hash(chest)
donor = append(SOURCE, 'Varangian_Armour_Torso')
adj = {v.index: set() for v in donor.data.vertices}
for edge in donor.data.edges:
    a, b = edge.vertices
    adj[a].add(b); adj[b].add(a)
remaining = set(adj); components = []
while remaining:
    start = min(remaining); remaining.remove(start)
    stack = [start]; seen = {start}
    while stack:
        for v in adj[stack.pop()]:
            if v not in seen:
                seen.add(v); remaining.discard(v); stack.append(v)
    components.append(seen)
assert len(components) == 40
parts = [chest]
for cid, side in [(3, 'Right'), (4, 'Left')]:
    obj = bpy.data.objects.new('Medium_Armour_Shoulder_'+side, donor.data.copy())
    scene.collection.objects.link(obj)
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in components[cid]], context='VERTS')
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    parts.append(obj)
bpy.data.objects.remove(donor, do_unlink=True)
assert [len(o.data.vertices) for o in parts] == [627, 181, 186]
root = bpy.data.objects.new('Medium_Armour_Carry_Root', None)
scene.collection.objects.link(root)
anchor = Vector((0, .02, 1.20))
for obj in parts:
    obj.parent = root
    obj.location = -anchor
assert mesh_hash(chest) == chest_before

scene.render.engine = 'CYCLES'
scene.cycles.samples = 64
scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = False
scene.cycles.seed = 0
scene.render.threads_mode = 'FIXED'; scene.render.threads = 4
scene.render.use_persistent_data = True
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.resolution_percentage = 100
scene.render.filter_size = .75
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
world = bpy.data.worlds.new('Carry native-v7 world'); scene.world = world; world.use_nodes = True
light_cfg = cfg['lighting']['presets']['native-v7']
world.node_tree.nodes['Background'].inputs['Color'].default_value = (*light_cfg['world']['color'], 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = light_cfg['world']['strength']
for name in ['key', 'fill']:
    spec = light_cfg[name]
    data = bpy.data.lights.new('Carry '+name, 'AREA')
    data.energy = spec['energy_w']; data.shape = 'DISK'; data.size = spec['size_m']
    obj = bpy.data.objects.new(data.name, data); scene.collection.objects.link(obj)
    obj.location = spec['offset_m']
    obj.rotation_euler = (-obj.location).to_track_quat('-Z','Y').to_euler()
data = bpy.data.cameras.new('Carry orthographic camera')
cam = bpy.data.objects.new(data.name, data); scene.collection.objects.link(cam); scene.camera = cam
data.type = 'ORTHO'

def camera(elevation):
    e = math.radians(elevation)
    cam.location = (0, -30*math.cos(e), 30*math.sin(e))
    cam.rotation_euler = (-cam.location).to_track_quat('-Z','Y').to_euler()

def render(name, pixels, scale):
    data.ortho_scale = scale
    scene.render.resolution_x = pixels; scene.render.resolution_y = pixels
    scene.render.filepath = str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)

# Upright fit review. Fixed camera/light; only the assembled prop rotates.
for name, azimuth in [('front',0), ('three_quarter',25), ('back',180)]:
    root.rotation_euler = (0, 0, math.radians(-azimuth))
    camera(18)
    render('upright_'+name, 400, .76)

# Garment X -> world Z; garment Y -> -world X; garment Z -> -world Y.
# Thus neck faces walking-forward and front plate faces outward on left arm.
carry = Matrix(((0,-1,0), (0,0,-1), (1,0,0)))
azimuths = [-135,-90,-45,0,45,90,135,180]
directions = ['right-back','right','right-front','front','left-front','left','left-back','back']
camera(30)
for facing, azimuth in enumerate(azimuths):
    root.rotation_euler = (Matrix.Rotation(math.radians(-azimuth),3,'Z') @ carry).to_euler()
    render(f'carry_f{facing}_detail', 400, .76)
    render(f'carry_f{facing}_native', 64, 64/cfg['px_per_m'])

root.rotation_euler = carry.to_euler()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'local_blends/medium_chest_shoulders_r2.blend'))
assert mesh_hash(chest) == chest_before
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source_hash
receipt = {
    'status':'Review candidate; no game or atlas changes',
    'source':str(SOURCE), 'source_sha256':source_hash,
    'r1_blend_sha256':hashlib.sha256(R1.read_bytes()).hexdigest(),
    'chest_mesh_uv_sha256_before_after':chest_before,
    'chest_unchanged':True, 'added_donor_components':[3,4],
    'parts':[{'name':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons)} for o in parts],
    'material_policy':'Original donor shaders and packed images, unchanged UVs; no recolor',
    'carry_orientation':'Neck forward; original front panel outward at left hip; shoulder width vertical',
    'carry_matrix': [list(row) for row in carry], 'anchor_source_xyz':list(anchor),
    'facings':directions, 'camera_azimuth_equivalents':azimuths,
    'camera_elevation_deg':30, 'px_per_m':cfg['px_per_m'],
    'lighting':'native-v7 from '+str(CONFIG), 'cycles_samples':64,
    'denoise':False,'ground_shadow':'None on isolated prop',
    'coverage':'3 upright fit views; 8 sideways detail views and 8 native-size views',
    'not_yet_verified':'Author acceptance, animated carry fit, runtime atlas replacement',
}
(HERE/'carry_r2_receipt.json').write_text(json.dumps(receipt,indent=2))
print('R2 complete:', OUT, flush=True)

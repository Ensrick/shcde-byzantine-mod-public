"""Separate shield-ready idle with original grips and current cloth appearance."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(ART / 'tools'))
import anim_cookbook as ac

args = sys.argv[sys.argv.index('--') + 1:]
OUT, SOURCE, GEAR = map(Path, args[:3])
OUT.mkdir(parents=True, exist_ok=False)
READ = OUT.parent / 'sources'
records = {k: json.loads((READ / (k + '.json')).read_text())
           for k in ('standing', 'grip', 'cosmetics')}
DONOR = ART / 'shared_humanoid/assets/UAL2_Standard.glb'
P = 'mixamorig:'
WARM, PERIOD, CYCLES = 120, 75, 3
END = WARM + PERIOD * CYCLES
START = WARM + PERIOD * (CYCLES - 1)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def update():
    bpy.context.view_layer.update()


def put(keys, path, value, frame):
    for i, v in enumerate(value):
        keys.setdefault((path, i), []).extend((frame, v))


def bone_world(name):
    return rig.matrix_world @ rig.pose.bones[P + name].matrix


def copy_object(old, name):
    obj = old.copy()
    obj.data = old.data.copy()
    obj.name = name
    for modifier in list(obj.modifiers):
        if modifier.type == 'COLLISION':
            obj.modifiers.remove(modifier)
        elif modifier.type == 'CLOTH':
            modifier.collision_settings.collection = isolated
            modifier.show_viewport = modifier.show_render = False
    scene.collection.objects.link(obj)
    obj.animation_data_clear()
    if obj.data.shape_keys:
        obj.data.shape_keys.animation_data_clear()
    obj.hide_viewport = obj.hide_render = False
    obj.hide_set(False)
    return obj


assert sha(SOURCE) == records['standing']['source_sha256']
assert sha(GEAR) == records['cosmetics']['source_sha256']
assert sha(DONOR) == '8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene = bpy.context.scene
isolated = bpy.data.collections.new('Foot R1 | isolated garment contacts')
scene.collection.children.link(isolated)
scene.frame_set(241)
rig = bpy.data.objects['Templar']
for obj in scene.objects:
    for mod in obj.modifiers:
        if mod.type in ('CLOTH', 'COLLISION'):
            mod.show_viewport = mod.show_render = False
update()
protected = {o.name: dict(vertices=len(o.data.vertices), loops=len(o.data.loops))
             for o in scene.objects if o.type == 'MESH'}
rest = {b.name: [list(row) for row in b.matrix_local] for b in rig.data.bones}
original_actions = [a.name for a in bpy.data.actions]
garments = []
for name in ('Hospitaller shoulder mantle', 'Hospitaller back cape'):
    old = bpy.data.objects[name]
    display = bpy.data.objects[name + ' | baked display']
    after = [m for m in display.modifiers if m.type in ('SMOOTH', 'SUBSURF', 'SOLIDIFY')]
    for mod in after:
        mod.show_viewport = False
    ev = display.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    coords = np.array([list(v.co) for v in mesh.vertices], dtype=np.float32)
    ev.to_mesh_clear()
    for mod in after:
        mod.show_viewport = True
    assert len(coords) == len(old.data.vertices)
    new = copy_object(old, 'Foot R1 | ' + ('mantle' if 'mantle' in name else 'cloak'))
    new.data.vertices.foreach_set('co', coords.ravel())
    new.data.update()
    garments.append(new)

body = copy_object(bpy.data.objects['Body'], 'Foot R1 | body')
body.parent = rig
short = copy_object(bpy.data.objects['Hospitaller sheath | one-handed short'], 'Foot R1 | short sheath')
short.matrix_parent_inverse = bpy.data.objects['Scabbard'].matrix_parent_inverse.copy()
short.matrix_basis = bpy.data.objects['Scabbard'].matrix_basis.copy()

for obj in scene.objects:
    if obj.type == 'MESH':
        obj.hide_render = obj not in [body, short, *garments,
                                    bpy.data.objects['Helmet'], bpy.data.objects['Belt_Buckle']]
    if obj.field and obj.field.type != 'NONE':
        obj.hide_render = True
rig.animation_data.action.use_fake_user = True
rig.animation_data_clear()
for pb in rig.pose.bones:
    for constraint in pb.constraints:
        constraint.mute = True
    pb.rotation_mode = 'QUATERNION'
    pb.location = (0, 0, 0)
    pb.scale = (1, 1, 1)
    pb.rotation_quaternion = Quaternion()

# Import only the selected shield assemblies and appearance materials.
bank = json.loads(records['cosmetics']['properties']['r12_bank'])
extra = json.loads(records['cosmetics']['properties']['r18_bank'])
key = 'hospitaller/white_on_team'
material_names = {n: bank['patterns'][key][n]['0'] for n in
                  ('R15 | close seated tabard and mail', 'R14 | fitted shoulder mantle', 'R14 | fitted back cape')}
all_names = [bank['shields']['heater'], *extra['straps']['heater']]
with bpy.data.libraries.load(str(GEAR), link=False) as (available, appended):
    appended.objects = list(all_names)
    appended.materials = list(material_names.values())
materials = dict(zip(material_names, appended.materials))
body.data.materials[0] = materials['R15 | close seated tabard and mail']
garments[0].data.materials[0] = materials['R14 | fitted shoulder mantle']
garments[1].data.materials[0] = materials['R14 | fitted back cape']
gear = []
source_hand = Matrix(records['cosmetics']['bones'][P + 'LeftHand']['world'])
for old_name, obj in zip(all_names, appended.objects):
    assert obj is not None
    scene.collection.objects.link(obj)
    obj.parent = None
    obj.animation_data_clear()
    for constraint in obj.constraints:
        constraint.mute = True
    obj.hide_viewport = obj.hide_render = False
    obj.hide_set(False)
    obj.name = 'Foot R1 | ' + old_name.split('|')[-1].strip()
    offset = source_hand.inverted() @ Matrix(records['cosmetics']['objects'][old_name]['world'])
    gear.append((obj, 'LeftHand', offset))

original_sword = bpy.data.objects['Sword']
sword = copy_object(original_sword, 'Foot R1 | one-handed sword')
sword.parent = None
sword_mount = Matrix(records['grip']['bones'][P + 'RightHand']['world']).inverted() @ Matrix(records['grip']['objects']['Sword']['world'])
gear.append((sword, 'RightHand', sword_mount))

mapping = {P + a: b for a, b in [('Hips', 'pelvis'), ('Spine', 'spine_01'),
                                ('Spine1', 'spine_02'), ('Spine2', 'spine_03'),
                                ('Neck', 'neck_01'), ('Head', 'Head')]}
for side, suffix in (('Left', 'l'), ('Right', 'r')):
    for a, b in [('Shoulder', 'clavicle'), ('Arm', 'upperarm'), ('ForeArm', 'lowerarm'),
                 ('Hand', 'hand'), ('UpLeg', 'thigh'), ('Leg', 'calf'),
                 ('Foot', 'foot'), ('ToeBase', 'ball'), ('Toe_End', 'ball_leaf')]:
        mapping[P + side + a] = b + '_' + suffix
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(DONOR))
imported = set(bpy.data.objects) - before
donor = next(o for o in imported if o.type == 'ARMATURE')
donor_action = bpy.data.actions['Idle_Shield_Loop']
ac.play(donor, donor_action)
adapter = rig.copy()
adapter.data = rig.data.copy()
adapter.name = 'Foot R1 | disposable semantic adapter'
scene.collection.objects.link(adapter)
adapter.animation_data_clear()
for target, source in mapping.items():
    adapter.data.bones[target].name = source
ac.retarget_action(donor, adapter, range(PERIOD + 1),
                   'Foot R1 | original rest-aware shield idle reference', move=('pelvis',))
samples = {}
for i in range(PERIOD * 2 + 1):
    f = i / 2
    scene.frame_set(int(f), subframe=f - int(f))
    samples[f] = {n: (adapter.pose.bones[s].rotation_quaternion.copy(),
                     adapter.pose.bones[s].location.copy()) for n, s in mapping.items()}
for obj in [adapter, *imported]:
    bpy.data.objects.remove(obj, do_unlink=True)

finger = {n: Quaternion(b['q']) for n, b in records['grip']['bones'].items()
          if 'Hand' in n and not n.endswith('Hand')}
hands = {P + side + 'Hand': Quaternion(records['grip']['bones'][P + side + 'Hand']['q'])
         for side in ('Left', 'Right')}
keys, object_keys, previous = {}, {o.name: {} for o, _, _ in gear}, {}
floor_shift = 0.0
for i in range(END * 2 + 1):
    frame = i / 2
    phase = 0 if frame <= WARM else (frame - WARM) % PERIOD
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
        q = samples[phase][pb.name][0].copy() if pb.name in mapping else finger.get(pb.name, Quaternion()).copy()
        if pb.name in hands:
            q = hands[pb.name].copy()
        if pb.name in mapping:
            pb.location = samples[phase][pb.name][1]
        pb.rotation_quaternion = q
    update()
    if i == 0:
        ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = ev.to_mesh()
        floor_shift = -min((ev.matrix_world @ v.co).z for v in mesh.vertices)
        ev.to_mesh_clear()
    hips = rig.pose.bones[P + 'Hips']
    base = rig.matrix_world @ hips.bone.matrix_local
    hips.location += base.to_3x3().inverted() @ Vector((0, 0, floor_shift))
    update()
    for pb in rig.pose.bones:
        q = pb.rotation_quaternion.copy()
        if pb.name in previous:
            q.make_compatible(previous[pb.name])
        previous[pb.name] = q.copy()
        path = f'pose.bones["{pb.name}"]'
        put(keys, path + '.rotation_quaternion', q, frame)
        put(keys, path + '.location', pb.location, frame)
        put(keys, path + '.scale', pb.scale, frame)
    for obj, bone, mount in gear:
        obj.matrix_world = bone_world(bone) @ mount
        obj.rotation_mode = 'QUATERNION'
        update()
        q = obj.rotation_quaternion.copy()
        if obj.name in previous:
            q.make_compatible(previous[obj.name])
        previous[obj.name] = q.copy()
        put(object_keys[obj.name], 'location', obj.location, frame)
        put(object_keys[obj.name], 'rotation_quaternion', q, frame)
        put(object_keys[obj.name], 'scale', obj.scale, frame)
action = ac.write_keys('Foot R1 | sword and shield ready idle', rig, keys)
for obj, _, _ in gear:
    ac.write_keys(obj.name + ' | rigid original grip', obj, object_keys[obj.name])

scene.render.fps = 30
scene.frame_start, scene.frame_end = START, END
scene.frame_set(START)
for obj in garments:
    for mod in obj.modifiers:
        if mod.type in ('CLOTH', 'COLLISION'):
            mod.show_viewport = mod.show_render = False
bpy.context.preferences.filepaths.save_version = 0
candidate = OUT / 'foot_shield_prepared.blend'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
record = dict(state='PARTIAL prepared body/equipment loop; native cloth bake pending',
              source_sha256=sha(SOURCE), cosmetics_sha256=sha(GEAR), donor_sha256=sha(DONOR),
              donor_action=donor_action.name, candidate_sha256=sha(candidate),
              frames=[START, END], simulation_frames=[0, END], fps=30,
              action=action.name, garments=[o.name for o in garments], body=body.name,
              short_sheath=short.name, gear=[dict(object=o.name, bone=bone,
                                               mount=[list(r) for r in mount]) for o, bone, mount in gear],
              fingers={n: list(q) for n, q in finger.items()}, hands={n: list(q) for n, q in hands.items()},
              floor_shift=floor_shift, rest=rest, original_mesh_counts=protected,
              original_actions=original_actions,
              appearance='hospitaller/white_on_team, heater, original steel helmet',
              scope='Complete ready idle body/equipment, not attacks, export or game integration')
(OUT / 'build.json').write_text(json.dumps(record, indent=2))
print('PREPARED', candidate, record['candidate_sha256'], flush=True)

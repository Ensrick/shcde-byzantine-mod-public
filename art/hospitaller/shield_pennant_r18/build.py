"""Derived shield boards, physical pennant UVs and shared horse material bank."""
import json
import math
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh
import bpy
from mathutils import Matrix, Vector
from common import DEFAULT, HERE, SOURCE_SHA, select, sha
import appearance
import fit
import gear

source, out = map(Path, sys.argv[sys.argv.index('--') + 1:][:2])
assert sha(source) == SOURCE_SHA
out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
for material in bpy.data.materials:
    material.use_fake_user = True
for obj in scene.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
fit.update()
bank = json.loads(scene['r12_bank'])
rig = bpy.data.objects['Templar']
fore = rig.pose.bones['mixamorig:LeftForeArm']
axis = (fit.position(rig, fore, True) - fit.position(rig, fore)).normalized()
source_heater = bpy.data.objects[bank['shields']['heater']]
width = source_heater.matrix_world.to_3x3().col[0].normalized()
up = Vector((0, 0, 1))
normal = width.cross(up).normalized()
tilt = Matrix.Rotation(math.radians(-10), 4, width)
new_up = tilt.to_3x3() @ up
new_normal = tilt.to_3x3() @ normal
rotation = Matrix((width, -new_normal, new_up)).transposed().to_quaternion()
source_center = sum((source_heater.matrix_world @ v.co for v in source_heater.data.vertices), Vector()) / len(source_heater.data.vertices)
center = source_center + axis * .04
extra = dict(straps={}, checkpoints=list(json.loads(scene['r14_straps'])), coats={}, black_materials={})
receipt = dict(state='PROPOSED', source_sha256=sha(source), shields={})
leather = bpy.data.materials['R14 | shield enarmes leather']
body = bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
body_points, body_faces, body_ids = fit.body_regions(body)
assert len(body_ids['Left_hand']) == 134
hand_points = [body_points[i] for i in body_ids['Left_hand']]
obstacles = [body, bpy.data.objects[bank['copies']['Hospitaller R11 | shoulder mantle']],
             bpy.data.objects[bank['copies']['Hospitaller R11 | back cape']],
             bpy.data.objects['Mounted lance shaft'], bpy.data.objects['Mounted lance steel leaf']]


def retain(obj, ids):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in ids], context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def straps(board, shape):
    tree = fit.tree(*fit.evaluated(board))
    tangent = axis.cross(new_normal).normalized()
    anchor = fit.position(rig, fore).lerp(fit.position(rig, fore, True), .30)
    path = [anchor + .086 * (tangent * math.cos(n * math.pi / 24) - new_normal * math.sin(n * math.pi / 24)) for n in range(25)]
    hits = [tree.ray_cast(path[i], new_normal, 1)[0] for i in (0, -1)]
    assert all(p is not None for p in hits), (shape, 'forearm strap misses')
    path = [hits[0]] + path + [hits[1]]
    points = [p + axis * delta for p in path for delta in (-.014, .014)]
    faces = [(i*2, i*2+1, i*2+3, i*2+2) for i in range(len(path)-1)]
    strap = fit.mesh_object('R18 | ' + shape + ' forearm enarme', points, faces, [leather])
    fit.parent_keep(strap, rig, fore.name)
    names = [strap.name]
    hand = rig.pose.bones['mixamorig:LeftHand']
    knuckles = [fit.position(rig, rig.pose.bones['mixamorig:LeftHand'+n+'1']) for n in ('Index', 'Middle', 'Pinky')]
    palm = fit.position(rig, hand).lerp(sum(knuckles, Vector()) / 3, .75)
    channel = (knuckles[-1] - knuckles[0]).normalized()
    ends = [palm - channel*.047, palm + channel*.047]
    mounts = [tree.ray_cast(p, new_normal, 1)[0] for p in ends]
    assert all(p is not None for p in mounts), (shape, 'palm grip misses')
    handle = fit.tube('R18 | ' + shape + ' fixed palm grip', ends, new_normal,
                      channel.cross(new_normal).normalized(), [.013, .013], leather, 24)
    fit.parent_keep(handle, rig, hand.name)
    names.append(handle.name)
    for i, (a, b) in enumerate(zip(ends, mounts)):
        direction = (b-a).normalized()
        x = direction.cross(Vector((0, 0, 1))).normalized()
        support = fit.tube('R18 | ' + shape + ' grip return ' + str(i), [a, b], x,
                          direction.cross(x).normalized(), [.009, .009], leather, 16)
        fit.parent_keep(support, rig, fore.name)
        names.append(support.name)
    return names, dict(palm_world=list(palm), board_mounts=[list(p) for p in (*hits, *mounts)],
                       mount_residual_m=max(tree.find_nearest(p)[3] for p in (*hits, *mounts)))


for shape, old_name in list(bank['shields'].items()):
    old = bpy.data.objects[old_name]
    parts = gear.components(old.data)
    board_ids = set(max(parts, key=len))
    expected = {'heater':60, 'kite':64, 'cataphract_kite_no_boss':360}[shape]
    assert len(board_ids) == expected
    new = gear.copy_object(old, 'R18 | clean mounted ' + shape)
    extra['checkpoints'].append(old_name)
    metal = set()
    if shape == 'cataphract_kite_no_boss':
        for part in parts:
            faces = [p for p in old.data.polygons if set(p.vertices) <= set(part)]
            if faces and all(p.material_index == 1 for p in faces):
                metal.update(part)
        assert len(metal) == 1414 and not (metal & board_ids)
        clean = gear.copy_object(old, 'R18 checkpoint | triangular board without edge metal')
        retain(clean, set(range(len(old.data.vertices))) - metal)
        assert len(clean.data.vertices) == 652
        clean.hide_render = True
        extra['checkpoints'].append(clean.name)
    retain(new, board_ids)
    coords = [v.co.copy() for v in new.data.vertices]
    midpoint = Vector([(min(p[j] for p in coords) + max(p[j] for p in coords))/2 for j in range(3)])
    factor = 1.10 if shape == 'heater' else 1.0
    for v in new.data.vertices:
        v.co = midpoint + (v.co-midpoint)*factor
    new.data.update()
    scale = .312
    coverage_shift = .08 if shape != 'heater' else 0
    new.matrix_world = Matrix.LocRotScale(center + axis*coverage_shift - rotation @ (midpoint*scale), rotation, Vector((scale,)*3))
    fit.parent_keep(new, rig, fore.name)
    fit.update()
    coverage_steps = 0
    while True:
        board_tree = fit.tree(*fit.evaluated(new))
        hits = [board_tree.ray_cast(p, new_normal, 1)[0] for p in hand_points]
        if all(p is not None for p in hits):
            break
        assert coverage_steps < 20, (shape, 'coverage exceeds bounded mount correction')
        new.matrix_world.translation += axis*.005
        fit.update()
        coverage_steps += 1
    # Retain the smallest outward correction that avoids actual equipped crossings.
    steps = 0
    while True:
        points, faces = fit.evaluated(new)
        counts = [len(fit.crossings(points, faces, *fit.evaluated(o))) for o in obstacles]
        if not any(counts):
            break
        assert steps < 35, (shape, 'excessive board clearance', counts)
        new.matrix_world.translation += new_normal*.002
        fit.update()
        steps += 1
    board_tree = fit.tree(*fit.evaluated(new))
    hits = [board_tree.ray_cast(p, new_normal, 1)[0] for p in hand_points]
    assert all(p is not None for p in hits), (shape, 'hand outside board silhouette', sum(p is None for p in hits))
    bad_hits = [board_tree.ray_cast(p + width*2, new_normal, 1)[0] for p in hand_points]
    assert all(p is None for p in bad_hits), 'Known-bad shifted hand was not rejected'
    names, grip = straps(new, shape)
    extra['straps'][shape] = names
    # Identify the front from its outward normals, not the donor's slot name.
    if shape == 'kite':
        new.data.materials[1] = bpy.data.materials[bank['kit']['hospitaller/white_on_team']]
        new.data.materials[0] = bpy.data.materials['R12 heater | plain wooden back and edge']
    bank['shield_paint_slots'][shape] = {'heater':1, 'kite':1, 'cataphract_kite_no_boss':0}[shape]
    bank['shields'][shape] = new.name
    bank['copies'] = {role:(new.name if name == old_name else name) for role,name in bank['copies'].items()}
    for slots in bank['patterns'].values():
        slots.pop(old_name, None)
        slots[new.name] = {str(bank['shield_paint_slots'][shape]):bank['kit'][next(k for k,v in bank['patterns'].items() if v is slots)]}
    receipt['shields'][shape] = dict(board_vertices=len(new.data.vertices), scale_factor=factor,
        metal_vertices_removed=len(metal), old_handle_vertices_replaced=len(old.data.vertices)-len(board_ids)-len(metal),
        along_forearm_m=.04, additional_hand_coverage_shift_m=coverage_shift+coverage_steps*.005,
        tilt_degrees=10, outward_clearance_m=steps*.002,
        upward_normal=list(new_normal), crossings=dict(zip([o.name for o in obstacles], counts)),
        projected_hand_vertices=len(hand_points), hand_rays_hit=sum(p is not None for p in hits),
        known_bad_shifted_hand_hits=sum(p is not None for p in bad_hits), grip=grip)

old_flag = bpy.data.objects[bank['copies']['Mounted lance R11 | swallowtail pennon']]
flag = gear.copy_object(old_flag, 'R18 | longer swallowtail with physical cross UV')
extra['checkpoints'].append(old_flag.name)
original = [v.co.copy() for v in flag.data.vertices]
assert len(original) == 5
for i, t in ((2, 1), (3, .5), (4, 0)):
    hoist = original[0].lerp(original[1], t)
    flag.data.vertices[i].co = hoist + (original[i]-hoist)*1.25
flag.data.update()
fly = (flag.data.vertices[4].co-original[0]).normalized()
height = original[1]-original[0]
vertical = (height - fly*height.dot(fly)).normalized()
print_center = original[0].lerp(original[1], .5) + (flag.data.vertices[4].co-original[0])*.32
print_size = .20
uv = flag.data.uv_layers['Emblem UV']
for loop in flag.data.loops:
    p = flag.data.vertices[loop.vertex_index].co-print_center
    uv.data[loop.index].uv = (.5+p.dot(fly)/print_size, .5+p.dot(vertical)/print_size)
bank['copies']['Mounted lance R11 | swallowtail pennon'] = flag.name
for slots in bank['patterns'].values():
    slots[flag.name] = slots.pop(old_flag.name)
receipt['pennant'] = dict(fly_length_factor=1.25, hoist_vertices_unchanged=True,
    physical_uv_axis_dot=fly.dot(vertical), physical_uv_metres_per_unit=[print_size, print_size],
    emblem_not_scaled_with_fly=True, source_vertices=[list(p) for p in original],
    candidate_vertices=[list(v.co) for v in flag.data.vertices])

# Shared UV coat recipes preserve horse topology, armature and tack geometry.
sys.path.insert(0, str(HERE.parents[1]/'horse/kenchoo_coats/six_coats_r49'))
import material_coats
horse = bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
baseline = horse.data.materials[0]
receipt['horse_coats'] = {}
for coat in material_coats.COATS:
    record = material_coats.apply_coat(horse, coat, baseline)
    mat = horse.data.materials[0]
    mat.use_fake_user = True
    extra['coats'][coat] = mat.name
    receipt['horse_coats'][coat] = dict(kind=record['kind'], material=mat.name)

# Black uses its previously approved cloth density, not a bright grey carrier.
used = set(bank['kit'].values())
for slots in bank['patterns'].values():
    for materials in slots.values():
        used.update(materials.values())
for name in sorted(used):
    old = bpy.data.materials[name]
    if not old.get('r11_team_mask_node'):
        continue
    mat = old.copy()
    mat.name = 'R18 black density | ' + name
    mat.use_fake_user = True
    shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    base = shader.inputs['Base Color']
    prior = base.links[0].from_socket if base.is_linked else tuple(base.default_value)
    coverage = mat.node_tree.nodes[mat['r11_team_mask_node']].outputs[0]
    gain = appearance.linear(.13)/appearance.linear(.32)
    color = appearance.mix(mat.node_tree.nodes, mat.node_tree.links, coverage, prior, (gain,)*3+(1,), 'MULTIPLY')
    mat.node_tree.links.new(color, base)
    extra['black_materials'][name] = mat.name
receipt['black_density'] = dict(colored_neutral_srgb=.32, black_neutral_srgb=.13,
    material_copies=len(extra['black_materials']), other_teams_unchanged=True)
scene['r12_bank'] = json.dumps(bank)
scene['r18_bank'] = json.dumps(extra)
select(scene, DEFAULT)
bpy.ops.file.pack_all()
candidate = out/'crusader_shield_pennant_r18.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
receipt['candidate_sha256'] = sha(candidate)
(out/'build_receipt.json').write_text(json.dumps(receipt, indent=2))
print(json.dumps(receipt), flush=True)

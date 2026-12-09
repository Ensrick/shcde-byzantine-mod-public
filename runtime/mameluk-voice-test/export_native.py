"""Export one private Mameluk action from the preserved, hash-pinned native banks.

Run inside headless Blender with --python-exit-code 1. Output is game asset
intermediate data, one action per invocation. No input file is written.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
import numpy as np

parser = argparse.ArgumentParser()
for key in ('repo', 'design', 'preserved', 'output'):
    parser.add_argument('--' + key, required=True, type=Path)
parser.add_argument('--armour', required=True, choices=('scale', 'lamellar'))
parser.add_argument('--weapon', required=True, choices=('saber', 'lance'))
parser.add_argument('--action', required=True)
parser.add_argument('--coat', choices=('white', 'chestnut', 'dark_brown', 'black', 'grey'), default='chestnut')
parser.add_argument('--pilot', action='store_true')
parser.add_argument('--pilot-phase', type=int, default=0)
parser.add_argument('--persistent-data', action='store_true')
parser.add_argument('--resume', action='store_true')
parser.add_argument('--team-aov', action='store_true', help='Use the experimental same-render team pass.')
parser.add_argument('--split', choices=('upper', 'lower'), help='Isolate the anatomical shooting layer.')
parser.add_argument('--gait-sample', type=int, help='Fixed lower clock for a controlled shot comparison.')
parser.add_argument('--steady-seat-probe', action='store_true', help='Test upper-body stabilization on a fixed riding pose.')
parser.add_argument('--light-mesh', action='store_true', help='Use the lightweight sprite geometry on the private render copy.')
parser.add_argument('--inspect-mesh', action='store_true', help='Inventory the visible evaluated geometry, then leave without rendering.')
parser.add_argument('--core', action='store_true', help='Export the first playable sample schedule at fixed native timing.')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
for path_name in ('repo', 'design', 'preserved', 'output'):
    setattr(args, path_name, getattr(args, path_name).resolve())
design = args.design / 'art/mameluke'
armour, weapon, action = args.armour, args.weapon, args.action
root = args.output
if args.split and not action.startswith(('standing_', 'riding_')):
    parser.error('The anatomical layer split is specific to bow tracks.')
if args.gait_sample is not None and not 0 <= args.gait_sample < 32:
    parser.error('Gait sample must be in 0..31.')
if args.steady_seat_probe and not (args.pilot and args.split == 'upper' and args.gait_sample is not None and action.startswith('riding_')):
    parser.error('The steady-seat probe requires a fixed-gait upper riding pilot.')
root.mkdir(parents=True, exist_ok=args.resume)
sys.dont_write_bytecode = True


def verified(path, expected):
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != expected:
        raise ValueError(f'Preserved source hash mismatch: {path.name}')
    return path


def resolve(old, *fallbacks):
    path = Path(old)
    parts = path.parts
    if 'shcde-mameluke-design' in parts:
        relative = Path(*parts[parts.index('shcde-mameluke-design') + 1:])
        if relative.parts and relative.parts[0].startswith('design_r'):
            path = args.preserved / relative
    return next((candidate for candidate in (path, *map(Path, fallbacks)) if candidate.is_file()), path)


def read(relative):
    return json.loads((design / relative).read_text(encoding='utf8'))


def helper(name, file):
    spec = importlib.util.spec_from_file_location(name, design / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def opened(record):
    path = verified(resolve(record['scene']), record.get('scene_sha256') or record['sha256'])
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    return path


def set_frame(frame):
    bpy.context.scene.frame_set(int(frame), subframe=float(frame % 1))
    bpy.context.view_layer.update()


def mount(obj, rig, bone, transform):
    obj.parent = rig
    obj.parent_type = 'BONE'
    obj.parent_bone = bone
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    target = rig.matrix_world @ rig.pose.bones[bone].matrix
    obj.matrix_parent_inverse = obj.matrix_world.inverted() @ target
    obj.matrix_basis = Matrix(transform)
    bpy.context.view_layer.update()
    assert np.abs(np.array(target.inverted() @ obj.matrix_world) - transform).max() < 2e-5


def activate(preset, revision):
    objects = bpy.data.objects
    for name, action_name in preset['actions'].items():
        data = objects[name].animation_data_create()
        data.action = bpy.data.actions[action_name] if action_name else None
        if data.action and len(data.action.slots):
            data.action_slot = data.action.slots[0]
    rig_name = next(n for n in preset['actions'] if n != 'AnimalArmature' and objects[n].type == 'ARMATURE')
    rig = objects[rig_name]
    if 'source_guard_profile' in preset:
        profile = preset['source_guard_profile']
        for name, (low, high) in profile['limits_deg'].items():
            constraint = rig.pose.bones[profile['controls'][name]].constraints['Cataphract anatomical bounds']
            for axis, lo, hi in zip('xyz', low, high):
                setattr(constraint, 'min_' + axis, math.radians(lo))
                setattr(constraint, 'max_' + axis, math.radians(hi))
    set_frame(1)
    sword = objects['Mameluke_Sabre_Roll_Corrected_R10']
    lance = objects['Mameluke_Arabic_Lance_R42']
    if revision == 108 and weapon == 'saber':
        sword.parent = None
        sword.parent_type = 'OBJECT'
        sword.parent_bone = ''
    else:
        mount(sword, rig, 'hand_r' if weapon == 'saber' else 'pelvis', preset['mounts'][sword.name])
    mount(lance, rig, 'hand_r', preset['mounts'][lance.name])
    shield = objects['Mameluke_Seljuk_Eagle_Shield_R28']
    if revision != 108:
        mount(shield, rig, 'lowerarm_l', preset['mounts'][shield.name])
    lance.hide_render = weapon != 'lance'
    lance.hide_set(False)
    sword.hide_render = False
    for modifier in sword.modifiers:
        if modifier.type == 'NODES':
            modifier.show_render = modifier.show_viewport = weapon == 'lance'
    for key in ('combat_cuff', 'combat_lining', 'cuff_pair'):
        pair = preset.get(key)
        if not pair:
            continue
        original = objects[pair['original']]
        derived = objects[pair.get('derived') or pair['lance']]
        for index, slot in enumerate(original.material_slots):
            derived.material_slots[index].link = 'OBJECT'
            derived.material_slots[index].material = slot.material
        selected = key != 'cuff_pair' or weapon == 'lance'
        original.hide_render, derived.hide_render = selected, not selected
    if revision == 111:
        for name in json.loads(bpy.context.scene.get('Mameluke_R111_underlaps', '[]')):
            objects[name].hide_render = name != preset.get('underlap')
        if preset.get('underlap'):
            objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap'].hide_render = True


if action.startswith(('standing_', 'riding_')):
    mode, aim_string = action.split('_')
    aim = int(aim_string)
    assert 0 <= aim < 8
    source_mode = 'stationary' if mode == 'standing' else 'riding'
    case = armour + '_' + source_mode
    row = read(f'design_r115/{case}_fast_native.json')
    source = opened(row)
    replay = helper('mameluk_export_replay', 'design_r115/replay.py')
    common = replay.c
    common.resolve_file = resolve
    context, setup = common.bind()
    context.update(style=armour, mode=source_mode, source=next(
        entry for entry in read('design_r113/CURRENT_REVIEW.json')['native_setups']
        if entry['style'] == armour and entry['mode'] == source_mode))
    base = common.cache(setup['cache'], 'base')
    data, donor, offset, _ = replay.source_action(context, base, source_mode, aim)
    metadata = next(entry for entry in read(f'design_r115/{case}_fast_actions.json') if entry['aim'] == aim)
    support = common.npz(verified(resolve(metadata['cache']), metadata['sha256']))
    assert np.array_equal(data['indices'], support['indices'])
    clocks = helper('mameluk_export_clocks', 'design_r116/independent.py')
    phases = 32
    indices = list(data['indices'])
    release = next((i for i in range(1, len(indices)) if data['arrow_visible'][i-1] and not data['arrow_visible'][i]), None)
    if release is None:
        raise ValueError('Source has no arrow release edge')

    def shot_index(phase):
        if phase <= 20:
            return round(phase * (release - 1) / 20)
        return release + round((phase - 21) * (len(indices) - 1 - release) / 10)

    def gait_index(phase):
        # An entire gallop occupies 24 source frames. For standing, sample
        # the cached base over its loop, independently of the upper motion.
        span = 24 if mode == 'riding' else int(base['indices'][-1]) + 1
        target = phase * span / 32
        return min(range(len(base['indices'])), key=lambda i: abs(int(base['indices'][i]) - target))

    def steady_shot(shot, gait):
        # Preserve the gait's lower pose and the shot's entire upper pose.
        # Compensate only at their parent-child junction. Back-lance, bow and
        # arrow follow the same upper transform as the original clipped pose.
        baked, fitted, mount_offset, cache, carry = clocks.compose(context, data, base, donor, support, shot, gait, offset)
        names = list(data['names'])
        rig = context['rig']
        spine = rig.pose.bones['spine_01']
        upper = {spine.name, *(child.name for child in spine.children_recursive)}
        pelvis = names.index(spine.parent.name)
        rotation = np.eye(4)
        rotation[:3, :3] = base['posed'][gait_index(0), pelvis, :3, :3] @ np.linalg.inv(base['posed'][gait, pelvis, :3, :3])
        center = baked['posed'][0, pelvis, :3, 3]
        rotation[:3, 3] = center - rotation[:3, :3] @ center
        for i, name in enumerate(names):
            if name in upper:
                baked['posed'][0, i] = rotation @ baked['posed'][0, i]
        i = names.index(spine.name)
        baked['basis'][0, i] = np.array(spine.bone.convert_local_to_pose(
            Matrix(baked['posed'][0, i]), spine.bone.matrix_local,
            parent_matrix=Matrix(baked['posed'][0, pelvis]), parent_matrix_local=spine.parent.bone.matrix_local, invert=True))
        world = np.array(rig.matrix_world)
        around = world @ rotation @ np.linalg.inv(world)
        baked['bow_vertices'] = clocks.transform(baked['bow_vertices'], around)
        baked['string_vertices_0'] = clocks.transform(baked['string_vertices_0'], around)
        baked['arrow_world'] = around @ baked['arrow_world']
        for key in ('guide', 'sling', 'cuffs'):
            fitted[key] = clocks.transform(fitted[key], around)
        for key in ('sling', 'cuffs'):
            cache[key] = clocks.transform(cache[key], around)
        replay.apply(context, baked, fitted, around[:3, :3] @ mount_offset, cache, 0, weapon)

    def apply(phase):
        if args.split or args.gait_sample is not None:
            shot = shot_index(phase if args.split == 'upper' else args.pilot_phase if args.pilot else 0)
            sampled = args.gait_sample if args.gait_sample is not None else 0 if args.split == 'upper' else phase
            gait = gait_index(sampled)
            if args.steady_seat_probe:
                steady_shot(shot, gait)
            else:
                clocks.apply(context, data, base, donor, support, shot, gait, offset, weapon)
            if args.split and phase == (args.pilot_phase if args.pilot else 0):
                split = helper('mameluk_export_layers', 'design_r116/layer_setup.py')
                # Classify even the arrow if it is only visible at a later phase.
                arrow = context['arrow']
                old_visibility = arrow.hide_render
                arrow.hide_render = False
                try:
                    split.partition(context)
                finally:
                    arrow.hide_render = old_visibility
            return
        index = shot_index(phase)
        if mode == 'riding':
            gait = min(range(len(base['indices'])), key=lambda i: abs(int(base['indices'][i]) - (phase * 3 % 24)))
            clocks.apply(context, data, base, donor, support, index, gait, offset, weapon)
        else:
            replay.apply(context, data, donor, offset, support, index, weapon)

elif action in ('death', 'arrow_death'):
    kind = ('arrow_' if action == 'arrow_death' else 'ordinary_') + weapon
    record = read(f'design_r117/{armour}_{kind}_native_palette.json')
    source = opened(record)
    phases = 24

    def apply(phase):
        set_frame(1 + (record['frames'][1] - 1) * phase / (phases - 1))

elif armour == 'lamellar' and weapon == 'saber' and action in ('idle', 'attentive'):
    # R108 contains the additional outfit/loadout combinations, while these
    # two lamellar saber actions remain in their approved R104/R105 scenes.
    revision = 104 if action == 'idle' else 105
    record = read(f'design_r{revision}/scene_receipt.json')
    source = opened(record)
    phases = 32

    def apply(phase):
        set_frame(1 + (record['frames'][1] - 1) * phase / phases)

else:
    revision = {'idle': 108, 'attentive': 108, 'walk': 109, 'gallop': 110, 'melee': 111}[action]
    record = (read('design_r108/banks_receipt.json')[armour] if revision == 108 else
              read(f'design_r{revision}/{armour}_scene_receipt.json'))
    source = opened(record)
    key = armour + '_' + weapon + '_'
    phases = 18 if action == 'melee' else 32
    if action == 'melee':
        names = [key + s for s in (('downward', 'upward') if weapon == 'saber' else ('medium', 'downward'))]
        presets = [record['presets'][name] for name in names]
    else:
        name = key + ('relaxed' if action == 'idle' else action)
        presets = [record['presets'][name]]
    active_preset = None

    def apply(phase):
        global active_preset
        index = phase // 9 if action == 'melee' else 0
        preset = presets[index]
        if index != active_preset:
            activate(preset, revision)
            active_preset = index
        if action == 'melee':
            set_frame(1 + (preset['end'] - 1) * (phase % 9) / 8)
        else:
            set_frame(1 + (preset['end'] - 1) * phase / phases)

# Keep the allowed Mameluk coat selection in the native shader. The approved
# R118 helper removes the donor's white markings and keeps its hair and hooves.
def apply_solid_coat():
    palette = helper('mameluk_export_palette', 'design_r118/variant_materials.py')
    palette.R = args.repo
    canonical = bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
    copied = []
    if action.startswith(('standing_', 'riding_')):
        names = list(base['gear_names'])
        if canonical.name not in names or len(names) != len(context['gear']):
            raise ValueError('The cached horse geometry does not identify its coat surface.')
        copied.append(context['gear'][names.index(canonical.name)])
    else:
        copied.extend(ob for ob in bpy.context.scene.objects if ob.type == 'MESH' and not ob.hide_render
                      and ob != canonical and ('Kenchoo_Body' in ob.name or
                      (len(ob.data.vertices) == len(canonical.data.vertices) and ob.data is canonical.data)))
    coat = palette.coat(args.coat)
    material = canonical.material_slots[0].material
    attributes = ('R49_Horse_HairZone', 'R49_Horse_MuzzleZone', 'R49_Horse_HoofZone')
    for horse in copied:
        assert len(horse.data.vertices) == len(canonical.data.vertices), (horse.name, 'Coat topology differs')
        horse.material_slots[0].link = 'OBJECT'
        horse.material_slots[0].material = material
        for name in attributes:
            old = canonical.data.attributes[name]
            values = np.empty(len(old.data), np.float32)
            old.data.foreach_get('value', values)
            dest = horse.data.attributes.get(name) or horse.data.attributes.new(name, 'FLOAT', 'POINT')
            dest.data.foreach_set('value', values)
    coat['copied_horse_surfaces'] = [horse.name for horse in copied]
    return coat


coat = apply_solid_coat()


sys.path[:0] = [str(args.repo / path) for path in (
    'art/hoplite/sprites', 'art/cataphract/review/shield_masks_r101')]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_sprites as camera_tools
from adapter import replace_principled
import team_aov
import sprite_mesh
from core_frames import source_phase as core_phase

configuration_path = args.repo / 'art/cataphract/review/sprite_pilot_r96/sprite_config.json'
config = json.loads(configuration_path.read_text(encoding='utf8'))
canvas = 512 if action in ('death', 'arrow_death') else 384
config['canvas'].update(width=canvas, height=canvas, pivot_px=[canvas // 2, 144])
config['render'].update(threads=1, persistent_data=args.persistent_data)
scene = bpy.context.scene
camera_tools.setup_render(config, 8 if args.pilot else 12)
if args.team_aov:
    team_aov.install(scene, root)
camera_tools.setup_lights(config, 'hoplite-b')
camera = camera_tools.Camera(config)
original_meshes = [ob for ob in scene.objects if ob.type in ('MESH', 'CURVE')]
lights = [ob for ob in scene.objects if ob.type == 'LIGHT' and not ob.hide_render]
original_camera = camera.cam.matrix_world.copy()
original_lights = [(light, light.matrix_world.copy()) for light in lights]
material_pairs = {}
mesh_changes = []
mesh_recipe = hashlib.sha256(Path(sprite_mesh.__file__).read_bytes()).hexdigest() if args.light_mesh else None

source_record = record if 'record' in globals() else row
identity = {'source': source.name, 'source_hash': source_record.get('scene_sha256') or source_record['sha256'],
            'armour': armour, 'weapon': weapon, 'action': action, 'coat': args.coat, 'phases': phases,
            'pilot': args.pilot, 'pilot_phase': args.pilot_phase,
            'team_aov_sha256': hashlib.sha256(Path(team_aov.__file__).read_bytes()).hexdigest() if args.team_aov else None,
            'split': args.split, 'gait_sample': args.gait_sample, 'steady_seat_probe': args.steady_seat_probe,
            'light_mesh_recipe': mesh_recipe,
            'schedule': 'core' if args.core else 'full',
            'export_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'config_sha256': hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()}
recipe = root / 'export_recipe.json'
if args.resume:
    assert recipe.is_file() and json.loads(recipe.read_text(encoding='utf8')) == identity, 'The interrupted export recipe differs.'
else:
    recipe.write_text(json.dumps(identity, indent=2) + '\n', encoding='utf8')


def complete_frame(stem):
    marker = root / f'{stem}.verified'
    if not marker.is_file():
        return False
    recorded = json.loads(marker.read_text(encoding='utf8'))
    names = [f'{stem}_colour.png', f'{stem}_mask.png']
    if args.split != 'upper':
        names.append(f'{stem}_shadow.npz')
    for name in names:
        verified(root / name, recorded[name])
    if args.split == 'upper':
        return True
    with np.load(root / f'{stem}_shadow.npz') as native:
        topology = str(native['topology'])
    if topology not in verified_topology:
        verified(root / topology, recorded[topology])
        verified_topology.add(topology)
    return True


def isolate_surface(tree, visible_part):
    output = next(node for node in tree.nodes if node.type == 'OUTPUT_MATERIAL' and node.is_active_output)
    surface = output.inputs['Surface']
    original = surface.links[0].from_socket
    camera_path = tree.nodes.new('ShaderNodeLightPath')
    hide = tree.nodes.new('ShaderNodeMath')
    hide.operation = 'MULTIPLY'
    tree.links.new(camera_path.outputs['Is Camera Ray'], hide.inputs[0])
    if visible_part is None:
        face = tree.nodes.new('ShaderNodeAttribute')
        face.attribute_name = 'R116_Upper_Face'
        input_value = face.outputs['Fac']
        if args.split == 'upper':
            invert = tree.nodes.new('ShaderNodeMath')
            invert.operation = 'SUBTRACT'
            invert.inputs[0].default_value = 1.
            tree.links.new(input_value, invert.inputs[1])
            input_value = invert.outputs[0]
        tree.links.new(input_value, hide.inputs[1])
    else:
        hide.inputs[1].default_value = float(visible_part != args.split)
    # The lower stage reveals what is behind the rider. The upper stage
    # preserves the original occlusion from saddle, horse and pelvic gear.
    hidden = tree.nodes.new('ShaderNodeHoldout' if args.split == 'upper' else 'ShaderNodeBsdfTransparent')
    mix = tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(hide.outputs[0], mix.inputs[0])
    tree.links.new(original, mix.inputs[1])
    tree.links.new(hidden.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], surface)


def materials(source_material, part):
    key = source_material, part
    if key in material_pairs:
        return material_pairs[key]
    beauty = source_material.copy()
    if not beauty.use_nodes:
        beauty.use_nodes = True
        shader = next(node for node in beauty.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
        shader.inputs['Base Color'].default_value = source_material.diffuse_color
        shader.inputs['Roughness'].default_value = source_material.roughness
        shader.inputs['Metallic'].default_value = source_material.metallic
    tree = beauty.node_tree
    team = bool(beauty.get('team_colour') or beauty.get('team_color_region'))
    selector = None
    if team:
        tint = tree.nodes.get(beauty.get('team_colour_tint_node', '')) or tree.nodes.get('SHCDE_Team_Color')
        if tint is not None and tint.type == 'RGB':
            original = tint.outputs[0].default_value
            neutral = max(original[:3])
            tint.outputs[0].default_value = (neutral, neutral, neutral, original[3])
        elif 'Varangian_Padded_Team' in source_material.name:
            vector = tree.nodes['Vector Math'].inputs[1]
            neutral = max(vector.default_value)
            vector.default_value = (neutral,) * 3
        else:
            raise ValueError(f'Unknown Mameluk team tint: {source_material.name}')
        selector = next((node.name for node in tree.nodes if node.name.startswith('Sprite_Team_Mask_R')), None)
    if args.team_aov:
        team_aov.instrument(tree, selector, team)
        if args.split:
            isolate_surface(tree, part)
        material_pairs[key] = (beauty,)
        return material_pairs[key]
    mask = beauty.copy()
    if selector:
        tree = mask.node_tree
        channel = tree.nodes.new('ShaderNodeCombineColor')
        tree.links.new(tree.nodes[selector].outputs[0], channel.inputs['Red'])
        replace_principled(mask, channel.outputs[0])
    elif any(n.type == 'BSDF_PRINCIPLED' for n in mask.node_tree.nodes):
        replace_principled(mask, color=(float(team), 0, 0, 1))
    elif team:
        raise ValueError(f'Missing mask shader: {source_material.name}')
    if args.split:
        isolate_surface(beauty.node_tree, part)
        isolate_surface(mask.node_tree, part)
    material_pairs[key] = beauty, mask
    return material_pairs[key]


def layer_part(obj):
    if not args.split:
        return None
    if obj.type == 'CURVE':
        return 'upper' if obj['R116_constant_upper'] else 'lower'
    values = obj.data.attributes.get('R116_Upper_Face')
    if values is None:
        raise ValueError(f'No shooting layer for {obj.name}')
    data = np.empty(len(values.data), dtype=np.float32)
    values.data.foreach_get('value', data)
    if np.all(data == 0):
        return 'lower'
    if np.all(data == 1):
        return 'upper'
    return None


def projected_mesh_inputs(visible):
    samples = []
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in visible:
        if any(part in obj.name.lower() for part in ('sabre', 'lance', 'arrow', 'blood', 'string', 'bowsheath')):
            continue
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        try:
            if not mesh or not len(mesh.polygons):
                continue
            points = np.empty((len(mesh.vertices), 3), np.float32)
            mesh.vertices.foreach_get('co', points.ravel())
            world = np.array(evaluated.matrix_world)
            mesh.calc_loop_triangles()
            triangles = np.empty((len(mesh.loop_triangles), 3), np.int32)
            mesh.loop_triangles.foreach_get('vertices', triangles.ravel())
            samples.append((points @ world[:3, :3].T + world[:3, 3], triangles))
        finally:
            if mesh:
                evaluated.to_mesh_clear()
    offsets = np.cumsum([0] + [len(points) for points, _ in samples[:-1]])
    vertices = np.vstack([points for points, _ in samples])
    triangles = np.vstack([faces + offset for (_, faces), offset in zip(samples, offsets)])
    name = hashlib.sha256(triangles.tobytes()).hexdigest()[:16] + '.npy'
    if not (root / name).exists():
        staged = root / (name + '.tmp')
        with staged.open('wb') as stream:
            np.save(stream, triangles)
        staged.replace(root / name)
    with (root / name).open('rb') as stream:
        expected = hashlib.file_digest(stream, 'sha256').hexdigest()
    return vertices, name, expected


rows = []
verified_topology = set()
parts = {}
seat_anchors = {}
frame_aliases = {}
first_gait_phase = {}
prepared_mesh = False
if args.split:
    scene.cycles.transparent_max_bounces = 64
assert not args.pilot or 0 <= args.pilot_phase < phases
for phase in ([args.pilot_phase] if args.pilot else range(phases)):
    stems = [f'{phase:03d}_{facing}' for facing in range(8)]
    if args.split == 'lower' and not args.pilot:
        # The lower layer's pose and its shadow use the same fixed shot and
        # sampled gait. Repeated source indices have identical render inputs.
        source_phase = first_gait_phase.setdefault(gait_index(phase), phase)
    else:
        source_phase = core_phase(phase, phases, action, args.split) if args.core and not args.pilot else phase
    if source_phase != phase:
        for facing, stem in enumerate(stems):
            source_stem = f'{source_phase:03d}_{facing}'
            frame_aliases[stem] = source_stem
            if args.split:
                seat_anchors[stem] = seat_anchors[source_stem]
        rows.extend(stems)
        continue
    completed = {stem for stem in stems if complete_frame(stem)} if args.resume else set()
    if len(completed) == len(stems) and not (args.split and phase == (args.pilot_phase if args.pilot else 0)):
        if args.split:
            for stem in stems:
                seat_anchors[stem] = json.loads((root / f'{stem}.verified').read_text(encoding='utf8'))['seat']
        rows.extend(stems)
        continue
    for obj in original_meshes:
        if obj.name.lower() in ('ground', 'floor'):
            obj.hide_render = True
    apply(phase)
    if args.light_mesh and not prepared_mesh:
        cached = set(context['gear']) | {context['bow'], context['string']} if 'context' in globals() else set()
        mesh_changes = sprite_mesh.prepare(original_meshes, cached)
        bpy.context.view_layer.update()
        prepared_mesh = True
    if args.inspect_mesh:
        graph = bpy.context.evaluated_depsgraph_get()
        records = []
        for obj in original_meshes:
            if obj.type == 'MESH' and not obj.hide_render and obj.visible_camera:
                mesh = obj.evaluated_get(graph).data
                mesh.calc_loop_triangles()
                records.append(dict(name=obj.name, triangles=len(mesh.loop_triangles),
                                    modifiers=[(m.name, m.type, m.show_render, m.show_viewport) for m in obj.modifiers]))
        (root / 'mesh_inventory.json').write_text(json.dumps(dict(meshes=records, changes=mesh_changes,
                    triangles=sum(row['triangles'] for row in records)), indent=2) + '\n', encoding='utf8')
        break
    if args.split:
        pelvis = context['rig'].pose.bones['spine_01'].parent
        seat = context['rig'].matrix_world @ pelvis.matrix.translation
    visible = [ob for ob in original_meshes if not ob.hide_render and ob.visible_camera]
    assert len(visible) > 20, 'Incomplete Mameluk appearance'
    for obj in visible:
        if obj not in parts:
            parts[obj] = layer_part(obj)
    muted = [obj for obj in visible if args.split == 'lower' and parts[obj] == 'upper']
    for obj in muted:
        obj.visible_camera = False
    slots = [(slot, slot.link, slot.material, materials(slot.material, parts[obj]))
             for obj in visible if obj not in muted for slot in obj.material_slots if slot.material]
    # The lower layer is the sole owner of the mounted bow ground shadow.
    if args.split != 'upper':
        shadow_vertices, topology_name, topology_hash = projected_mesh_inputs(visible)
    if args.team_aov:
        # The eight views use the same evaluated pose and material bindings.
        for slot, _, _, pair in slots:
            slot.link = 'OBJECT'
            slot.material = pair[0]
    for facing in range(8):
        stem = stems[facing]
        rows.append(stem)
        if stem in completed:
            if args.split:
                seat_anchors[stem] = json.loads((root / f'{stem}.verified').read_text(encoding='utf8'))['seat']
            continue
        inverse_turn = Matrix.Rotation(math.radians((facing - 3) * 45), 4, 'Z')
        camera.cam.matrix_world = inverse_turn @ original_camera
        for light, world in original_lights:
            light.matrix_world = inverse_turn @ world
        if args.split:
            bpy.context.view_layer.update()
            projected = world_to_camera_view(scene, camera.cam, seat)
            seat_anchors[stem] = [projected.x * camera.W, projected.y * camera.H]
        hashes = {}
        outputs = [f'{stem}_colour.png', f'{stem}_mask.png']
        if args.split != 'upper':
            rotated = shadow_vertices @ np.array(inverse_turn.to_3x3())
            height = np.maximum(rotated[:, 2] - config['ground_z'], 0)
            rotated[:, :2] += height[:, None] * np.array(config['shadow']['shear'])
            rotated[:, 2] = config['ground_z']
            points = np.rint(camera.to_px(rotated) * 32).astype(np.int32)
            outputs.append(f'{stem}_shadow.npz')
            np.savez_compressed(root / outputs[-1], pts32=points, topology=topology_name)
            hashes[topology_name] = topology_hash
        if args.team_aov:
            # A killed render can leave one incomplete compositor file. Only
            # remove this worker's fixed-name output before redoing the frame.
            for stale in root.glob('_current_team_*.exr'):
                stale.unlink()
        if args.team_aov:
            bpy.context.view_layer.update()
            camera_tools.render_to(root / f'{stem}_colour.png')
            team_aov.capture(root, root / f'{stem}_colour.png', root / f'{stem}_mask.png')
        else:
            for kind, render_pass in enumerate(('colour', 'mask')):
                for slot, _, _, pair in slots:
                    slot.link = 'OBJECT'
                    slot.material = pair[kind]
                camera_tools.set_view(scene, 'Standard' if kind == 0 else 'Raw')
                bpy.context.view_layer.update()
                camera_tools.render_to(root / f'{stem}_{render_pass}.png')
        if args.split:
            hashes['seat'] = seat_anchors[stem]
        for name in outputs:
            with (root / name).open('rb') as stream:
                hashes[name] = hashlib.file_digest(stream, 'sha256').hexdigest()
        marker = root / f'{stem}.verified.tmp'
        marker.write_text(json.dumps(hashes) + '\n', encoding='utf8')
        marker.replace(root / f'{stem}.verified')
    for slot, link, material, _ in slots:
        slot.link = link
        slot.material = material
    for obj in muted:
        obj.visible_camera = True
    print(f'Mameluk {action} phase {phase + 1}/{phases}', flush=True)

if args.inspect_mesh:
    sys.exit(0)

manifest = dict(source=source.name, armour=armour, weapon=weapon, action=action,
                source_hash=identity['source_hash'],
                pilot=args.pilot, phases=phases, frames=rows, ground_pivot=[camera.px, camera.H-camera.py],
                shadow=config['shadow'], mask=config['mask'], coat=coat, split=args.split,
                gait_sample=args.gait_sample, steady_seat_probe=args.steady_seat_probe, seat_anchors=seat_anchors,
                frame_aliases=frame_aliases, light_mesh_recipe=mesh_recipe, mesh_changes=mesh_changes,
                shadow_exported=args.split != 'upper', schedule='core' if args.core else 'full')
done = root / 'frames.json.tmp'
done.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
done.replace(root / 'frames.json')

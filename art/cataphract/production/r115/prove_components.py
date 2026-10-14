"""Isolated native camera-ray holdout export feasibility, unchanged approved actor.

This does not implement a game renderer. Keep true original materials for every
secondary/shadow ray; camera holdouts replace only opaque PBR branches and keep
the original transparent decal branches. Inspect reconstruction separately.
"""
from pathlib import Path
import bpy, json, math, sys
import numpy as np
from mathutils import Matrix
H = Path(__file__).resolve().parent; R = H.parents[3]; O = H / '_work/component_proof'
O.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(R / 'art/cataphract/review/variant_fit_finish_r114'),
               str(R / 'art/cataphract/review/relaxed_idle_r109'), str(R / 'art/hoplite/sprites')]
import native as n
import render_sprites as rs
from materials import team_depth_copy
inputs = n.read(H / 'inputs.json'); spec = next(x for x in inputs['actions'] if x['action'] == 'rest')
source = R / spec['scene']; assert n.sha(source) == spec['sha256']
assert not list(O.glob('*.png')), 'Preserve a completed/failed prototype before rerun'
bpy.ops.wm.open_mainfile(filepath=str(source)); s = bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
visible = [o for o in s.objects if o.type in ['MESH', 'CURVE'] and not o.hide_render and not o.hide_get() and o.name != 'Ground']
before = {'hand': n.c.mesh_hash(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']),
          'actions': {a.name: n.action_hash(a) for a in bpy.data.actions}}
for o in s.objects:
    if o.type in ['LIGHT', 'CAMERA'] or o.name == 'Ground': o.hide_render = True
cfg = n.read(R / 'art/cataphract/review/sprite_pilot_r96/sprite_config.json')
rs.setup_render(cfg, 64); rs.setup_lights(cfg, cfg['lighting']['preset']); cam = rs.Camera(cfg)
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
gpu = [d for d in prefs.devices if d.type == 'OPTIX']; assert gpu
for d in prefs.devices: d.use = d == gpu[0]
s.cycles.device = 'GPU'
originals = {slot.material.name: slot.material for o in visible for slot in o.material_slots if slot.material}
beauty = {name: team_depth_copy(m, False) for name, m in originals.items()}
slot_names = {(o.name, i): slot.material.name for o in visible for i, slot in enumerate(o.material_slots) if slot.material}
for o in visible:
    marked = [i for i, slot in enumerate(o.material_slots) if slot.material and slot.material.get('team_colour')]
    if marked:
        attr = o.data.attributes.get('sprite_team') or o.data.attributes.new('sprite_team', 'FLOAT', 'FACE')
        attr.data.foreach_set('value', np.array([float(p.material_index in marked) for p in o.data.polygons], np.float32)); o.data.update()
    o.hide_render = True
shields = {'R97_R72_10_00', 'R97_R72_10_01'} | set(n.read(R / 'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json')['round_mount']['new_supports'])
clones, matrices, roles = [], {}, {}
dg = bpy.context.evaluated_depsgraph_get()
for original in visible:
    e = original.evaluated_get(dg)
    mesh = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg)
    ob = bpy.data.objects.new('R115_Snapshot_' + original.name, mesh); s.collection.objects.link(ob); ob.matrix_world = e.matrix_world.copy()
    for i, slot in enumerate(ob.material_slots):
        slot.link = 'OBJECT'; slot.material = beauty[slot_names[original.name, i]]
    roles[ob.name] = 'horse' if original.name.startswith('Kenchoo_') else 'shield' if original.name in shields else 'core'
    clones.append(ob); matrices[ob.name] = e.matrix_world.copy()
assert {key: sum(x == key for x in roles.values()) for key in ['core', 'horse', 'shield']} == {'core': 32, 'horse': 3, 'shield': 6}

def holdout_copy(mat):
    m = mat.copy(); m.name = 'R115_Camera_Holdout_' + mat.name; nt = m.node_tree
    path = nt.nodes.new('ShaderNodeLightPath'); hold = nt.nodes.new('ShaderNodeHoldout')
    opaque = [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED']; assert opaque
    for bs in opaque:
        destinations = [link.to_socket for link in nt.links if link.from_socket == bs.outputs['BSDF']]
        assert destinations
        mix = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(path.outputs['Is Camera Ray'], mix.inputs[0])
        nt.links.new(bs.outputs['BSDF'], mix.inputs[1]); nt.links.new(hold.outputs[0], mix.inputs[2])
        for dest in destinations: nt.links.new(mix.outputs[0], dest)
    return m

holdouts = {name: holdout_copy(m) for name, m in beauty.items()}
rows = []
for facing in range(8):
    rot = Matrix.Rotation(math.radians((3 - facing) * 45), 4, 'Z')
    for ob in clones: ob.matrix_world = rot @ matrices[ob.name]
    bpy.context.view_layer.update()
    for group in ['reference', 'core', 'horse', 'shield']:
        for original, ob in zip(visible, clones):
            for i, slot in enumerate(ob.material_slots):
                name = slot_names[original.name, i]
                slot.material = beauty[name] if group == 'reference' or roles[ob.name] == group else holdouts[name]
        dest = O / f'{group}_f{facing}.png'; rs.render_to(dest)
        rows.append({'group': group, 'facing': facing, 'path': dest.relative_to(R).as_posix(), 'sha256': n.sha(dest)})
    print('## R115 component proof native facing', facing, flush=True)
assert n.sha(source) == spec['sha256']
assert n.c.mesh_hash(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']) == before['hand']
assert {a.name: n.action_hash(a) for a in bpy.data.actions} == before['actions']
(H / 'component_render_receipt.json').write_text(json.dumps({'status': 'PROPOSED export-only feasibility, no runtime/install',
    'source_sha256': spec['sha256'], 'native_phase': 0, 'camera': cam.info(), 'rows': rows, 'roles': roles,
    'original_pose_hand_source_UV_and_secondary_material_rays_preserved': True,
    'scope': 'Single original phase, all8 facings; actual full-reference and three native camera-holdout groups. Does not certify other loadouts/actions, composition or a game implementation.'}, indent=2) + '\n', encoding='utf8')
print('## R115 component native feasibility renders complete', flush=True)

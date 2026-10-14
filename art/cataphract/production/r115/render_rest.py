"""Export the approved complete R114 rest through the native sprite path.

This is one production action, not an installable complete unit. No source save,
live-hierarchy facing turn, pose change or hand alteration is permitted here.
"""
from pathlib import Path
import bpy, hashlib, json, math, sys, time
import numpy as np
from mathutils import Matrix

H = Path(__file__).resolve().parent
R = H.parents[3]
W = H / '_work'
O = W / 'raw/rest'
O.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(R / 'art/cataphract/review/variant_fit_finish_r114'),
               str(R / 'art/cataphract/review/relaxed_idle_r109'),
               str(R / 'art/hoplite/sprites')]
import native as n
import render_sprites as rs
from materials import team_depth_copy, mask_copy

read = lambda p: json.loads(p.read_text(encoding='utf8'))
inputs = read(H / 'inputs.json')
for p, digest in inputs['inputs'].items():
    assert n.sha(R / p) == digest, ('Frozen helper changed', p)
spec = next(x for x in inputs['actions'] if x['action'] == 'rest')
source = R / spec['scene']
assert n.sha(source) == spec['sha256']
assert not (O / 'frames.json').exists(), 'Do not overwrite a completed export'
assert not list(O.glob('rest*.png')), 'Preserve partial renders before retry'
bpy.ops.wm.open_mainfile(filepath=str(source))
s = bpy.context.scene
s.frame_set(0); bpy.context.view_layer.update()
visible = [o for o in s.objects if o.type in ['MESH', 'CURVE'] and not o.hide_render and not o.hide_get() and o.name != 'Ground']
assert any(o.name == 'R114_Round_Actual_Palm_Grip' for o in s.objects)
assert set(read(R / 'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json')['round_mount']['new_supports']).issubset({o.name for o in visible}), 'Preserve all four actual curve straps/grip in the sprite export'
assert s.render.fps == 40 and len(visible) > 30
protected = {'hand': n.c.mesh_hash(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']),
             'actions': {a.name: n.action_hash(a) for a in bpy.data.actions},
             'rigs': {o.name: n.c.rig_hash(o) for o in s.objects if o.type == 'ARMATURE'}}
for o in s.objects:
    if o.type in ['LIGHT', 'CAMERA'] or o.name == 'Ground': o.hide_render = True
cfg = read(R / 'art/cataphract/review/sprite_pilot_r96/sprite_config.json')
rs.setup_render(cfg, 64)
lighting = rs.setup_lights(cfg, cfg['lighting']['preset'])
cam = rs.Camera(cfg)
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
gpu = [d for d in prefs.devices if d.type == 'OPTIX']
assert gpu, 'Expected existing OptiX runtime; no dependency install permitted'
for d in prefs.devices: d.use = d == gpu[0]
s.cycles.device = 'GPU'
s.render.threads = 2
materials = {slot.material.name: slot.material for o in visible for slot in o.material_slots if slot.material}
beauty = {name: team_depth_copy(m, False) for name, m in materials.items()}
masks = {name: mask_copy(beauty[name])[0] for name in materials}
slot_materials = {(o.name, i): slot.material.name for o in visible for i, slot in enumerate(o.material_slots) if slot.material}
team_report = []
for o in visible:
    marked = [i for i, slot in enumerate(o.material_slots) if slot.material and slot.material.get('team_colour')]
    if marked:
        attr = o.data.attributes.get('sprite_team') or o.data.attributes.new('sprite_team', 'FLOAT', 'FACE')
        vals = np.array([float(p.material_index in marked) for p in o.data.polygons], dtype=np.float32)
        attr.data.foreach_set('value', vals); o.data.update()
        team_report.append({'object': o.name, 'team_faces': int(vals.sum())})
    o.hide_render = True
clones = []
native_matrices = {}
active_frame = None
active_pass = 'beauty'
max_native_drift = 0.0

def snapshot(frame):
    global active_frame, clones, native_matrices, max_native_drift
    if active_frame == frame: return
    for ob in clones:
        mesh = ob.data; bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(mesh)
    clones = []; native_matrices = {}
    s.frame_set(frame); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for original in visible:
        evaluated = original.evaluated_get(dg)
        mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=dg)
        ob = bpy.data.objects.new('R115_Snapshot_' + original.name, mesh)
        s.collection.objects.link(ob); ob.matrix_world = evaluated.matrix_world.copy()
        for i, slot in enumerate(ob.material_slots):
            key = slot_materials.get((original.name, i))
            if key:
                slot.link = 'OBJECT'; slot.material = beauty[key] if active_pass == 'beauty' else masks[key]
        expected, triangles = n.gk.world_mesh(original)
        actual, copy_triangles = n.gk.world_mesh(ob)
        assert expected.shape == actual.shape and np.array_equal(triangles, copy_triangles), original.name
        error = float(np.abs(expected - actual).max())
        assert error < 4e-6, ('Native snapshot fidelity', original.name, error)
        max_native_drift = max(max_native_drift, error)
        clones.append(ob); native_matrices[ob.name] = evaluated.matrix_world.copy()
    active_frame = frame
    bpy.context.view_layer.update()

def turn(facing):
    rotation = Matrix.Rotation(math.radians((3 - facing) * 45), 4, 'Z')
    for ob in clones: ob.matrix_world = rotation @ native_matrices[ob.name]
    bpy.context.view_layer.update()
    return np.array(rotation.to_3x3())

records = []
margin, ground, shear = cfg['canvas']['margin_px'], cfg['ground_z'], cfg['shadow']['shear']
# Every second original 40fps phase retains a complete 3.6s action at 20fps.
# Endpoint144 is checked separately; it is not an extra displayed loop frame.
for phase, frame in enumerate(range(0, 144, 2)):
    snapshot(frame); turn(3)
    base = {ob.name: n.gk.world_mesh(ob)[0] for ob in clones}
    for facing in range(8):
        rotation = turn(facing)
        points, shadows, triangles, offset, drift = [], [], [], 0, 0.0
        for ob in clones:
            xyz, tri = n.gk.world_mesh(ob)
            drift = max(drift, float(np.abs(xyz - base[ob.name] @ rotation.T).max()))
            points.append(cam.to_px(xyz))
            z = np.maximum(xyz[:, 2] - ground, 0)
            q = np.stack([xyz[:, 0] + shear[0] * z, xyz[:, 1] + shear[1] * z, np.full(len(xyz), ground)], axis=1)
            shadows.append(cam.to_px(q)); triangles.append(tri + offset); offset += len(xyz)
        assert drift < 4e-6, ('Facing applied more than once', frame, facing, drift)
        shadow = np.vstack(shadows); tri = np.vstack(triangles)
        bounds = np.vstack(points + [shadow])
        box = [float(bounds[:, 0].min()), float(bounds[:, 1].min()), float(bounds[:, 0].max()), float(bounds[:, 1].max())]
        assert box[0] > margin and box[1] > margin and box[2] < cam.W - margin and box[3] < cam.H - margin, ('Canvas clipping', frame, facing, box)
        key = f'rest_f{facing}_p{phase:02d}'
        top = 'topology_' + hashlib.sha256(tri.tobytes()).hexdigest()[:16] + '.npy'
        if not (O / top).exists(): np.save(O / top, tri)
        np.savez_compressed(O / (key + '.shadow.npz'), pts32=np.rint(shadow * 32).astype(np.int32), topology=np.array(top))
        records.append({'key': key, 'phase': phase, 'native_sample_frame': frame, 'facing': facing,
                        'image': key + '.png', 'raw_mask': key + '_raw_m.png', 'shadow': key + '.shadow.npz',
                        'bounds_px': box, 'facing_geometry_drift': drift, 'slot': phase * 8 + facing, 'x_slot': None})
    if phase % 12 == 0: print('## R115 rest geometry', phase, '/72 x8', flush=True)
assert len(records) == 576
snapshot(144); turn(3)
endpoint = {ob.name: n.gk.world_mesh(ob)[0] for ob in clones}
snapshot(0); turn(3)
closure = {ob.name: float(np.abs(n.gk.world_mesh(ob)[0] - endpoint[ob.name]).max()) for ob in clones}
assert max(closure.values()) < 1e-4, ('Source rest loop seam', max(closure.values()))
(H / 'rest_geometry.json').write_text(json.dumps({'source_sha256': spec['sha256'], 'frames': 576,
    'native_snapshot_maximum_error_m': max_native_drift, 'loop_endpoint_error_m': closure,
    'scope': 'Actual full rest geometry and eight native snapshot facings; original source contacts are not re-certified here.'}, indent=2) + '\n', encoding='utf8')
for passname in ['beauty', 'mask']:
    active_pass = passname; active_frame = None
    rs.set_view(s, 'Standard' if passname == 'beauty' else 'Raw', 'None')
    for i, row in enumerate(records):
        snapshot(row['native_sample_frame']); turn(row['facing'])
        dest = O / row['image' if passname == 'beauty' else 'raw_mask']
        assert not dest.exists()
        rs.render_to(dest)
        row[passname + '_sha256'] = n.sha(dest)
        if i % 48 == 0:
            (W / 'render_progress.json').write_text(json.dumps({'pass': passname, 'done': i + 1, 'per_pass': 576, 'time': time.time()}, indent=2) + '\n')
            print('## R115 rest', passname, i + 1, '/576', flush=True)
s.frame_set(0); bpy.context.view_layer.update()
assert n.c.mesh_hash(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']) == protected['hand']
assert {a.name: n.action_hash(a) for a in bpy.data.actions} == protected['actions']
assert {o.name: n.c.rig_hash(o) for o in s.objects if o.type == 'ARMATURE'} == protected['rigs']
assert n.sha(source) == spec['sha256']
manifest = {'status': 'RENDERED raw complete approved rest; complete unit/install pending',
            'source': spec, 'camera': cam.info(), 'shadow': cfg['shadow'], 'mask': cfg['mask'],
            'lighting': lighting, 'team': {'neutral': .67, 'preserved_depth': .56, 'regions': team_report},
            'native_renderable_surfaces': [{'name': o.name, 'type': o.type} for o in visible],
            'frames': records, 'duration_seconds': 3.6, 'fps': 20,
            'scope': 'Scale steel, source Black horse and fitted small round; normal owner-color bank only. Not a native slot assignment or full variant atlas.'}
(O / 'frames.json').write_text(json.dumps(manifest, indent=1) + '\n', encoding='utf8')
(H / 'rest_render_receipt.json').write_text(json.dumps({'source_sha256': spec['sha256'],
    'raw_manifest': (O / 'frames.json').relative_to(R).as_posix(), 'manifest_sha256': n.sha(O / 'frames.json'),
    'sprite_frames': 576, 'images': 1152, 'source_original_hand_rigs_actions_unchanged': True,
    'status': 'Raw completed action, finishing/visual inspection/complete unit integration pending'}, indent=2) + '\n', encoding='utf8')
print('## R115 complete approved rest beauty/mask export', flush=True)

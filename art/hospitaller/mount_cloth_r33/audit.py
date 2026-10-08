"""Fresh-file preservation and deterministic playback audit for a full trial."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mounted_posture_r14'))
import fit
import bpy
import numpy as np

p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--candidate', type=Path, required=True)
p.add_argument('--samples', type=Path, required=True)
p.add_argument('--control', required=True)
p.add_argument('--pin-count', type=int, default=41)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
assert not a.out.exists()
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
digest = lambda v: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()


def mesh_digest(obj):
    mesh = obj.data
    keys = {}
    if mesh.shape_keys:
        for key in mesh.shape_keys.key_blocks:
            co = np.empty(len(key.data) * 3, dtype=np.float32)
            key.data.foreach_get('co', co)
            keys[key.name] = hashlib.sha256(co.tobytes()).hexdigest()
    return digest(dict(vertices=[list(v.co) for v in mesh.vertices], faces=[list(f.vertices) for f in mesh.polygons],
        keys=keys, groups=[g.name for g in obj.vertex_groups],
        weights=[[(g.group, g.weight) for g in v.groups] for v in mesh.vertices],
        uv={u.name: [list(v.uv) for v in u.data] for u in mesh.uv_layers},
        materials=[m.name if m else None for m in mesh.materials]))


def action_digest(action):
    return digest([[fc.data_path, fc.array_index, [[list(k.co), k.interpolation,
        list(k.handle_left), list(k.handle_right)] for k in fc.keyframe_points]]
        for layer in action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves])


def rest_digest(rig):
    return digest({b.name: dict(matrix=[list(r) for r in b.matrix_local],
        parent=b.parent.name if b.parent else None) for b in rig.data.bones})


def material_digest(material):
    if not material.use_nodes:
        return digest(dict(color=list(material.diffuse_color), nodes=False))
    nodes = []
    for node in material.node_tree.nodes:
        values = []
        for socket in node.inputs:
            if not hasattr(socket, 'default_value'):
                continue
            value = socket.default_value
            if isinstance(value, (int, float, bool, str)):
                values.append((socket.identifier, value))
            elif hasattr(value, '__len__'):
                values.append((socket.identifier, list(value)))
        nodes.append(dict(name=node.name, type=node.bl_idname, values=values,
            image=getattr(getattr(node, 'image', None), 'name', None)))
    return digest(dict(nodes=nodes, links=[(l.from_node.name, l.from_socket.identifier,
        l.to_node.name, l.to_socket.identifier) for l in material.node_tree.links]))


def image_digest(image):
    packed = hashlib.sha256(bytes(image.packed_file.data)).hexdigest() if image.packed_file else None
    return digest(dict(packed=packed, source=image.source, size=list(image.size),
                       colorspace=image.colorspace_settings.name, filepath=image.filepath))


def visible():
    for obj in bpy.context.scene.objects:
        obj.hide_viewport = False
        obj.hide_set(False)
        for mod in obj.modifiers:
            if mod.type in ('CLOTH', 'COLLISION'):
                assert not mod.show_viewport and not mod.show_render


bpy.ops.wm.open_mainfile(filepath=str(a.source))
visible()
scene = bpy.context.scene
meshes = {o.name: mesh_digest(o) for o in scene.objects if o.type == 'MESH'}
actions = {act.name: action_digest(act) for act in bpy.data.actions}
rigs = [o.name for o in scene.objects if o.type == 'ARMATURE']
rests = {name: rest_digest(bpy.data.objects[name]) for name in rigs}
materials = {m.name: material_digest(m) for m in bpy.data.materials}
images = {image.name: image_digest(image) for image in bpy.data.images}
props = ['R21 | sheathed longsword carrier', 'R21 transfer | Mounted lance shaft',
         'R21 transfer | R20 | enlarged mounted cataphract_kite_no_boss']
refs = {}
for frame in np.arange(1, 144.001, .5):
    scene.frame_set(int(frame), subframe=float(frame % 1))
    bpy.context.view_layer.update()
    refs[frame] = dict(bones={(name, b.name): np.array(b.matrix_basis) for name in rigs for b in bpy.data.objects[name].pose.bones},
        roots={name: np.array(bpy.data.objects[name].matrix_world) for name in rigs + props})
bpy.ops.wm.open_mainfile(filepath=str(a.candidate))
visible()
scene = bpy.context.scene
mesh_errors = [name for name, value in meshes.items() if mesh_digest(bpy.data.objects[name]) != value]
action_errors = [name for name, value in actions.items() if action_digest(bpy.data.actions[name]) != value]
rest_errors = [name for name, value in rests.items() if rest_digest(bpy.data.objects[name]) != value]
material_errors = [name for name, value in materials.items() if material_digest(bpy.data.materials[name]) != value]
image_errors = [name for name, value in images.items() if image_digest(bpy.data.images[name]) != value]
pose_error = root_error = 0.
for frame, reference in refs.items():
    scene.frame_set(int(frame), subframe=float(frame % 1))
    bpy.context.view_layer.update()
    pose_error = max(pose_error, max(float(np.abs(np.array(bpy.data.objects[r].pose.bones[b].matrix_basis) - co).max())
        for (r, b), co in reference['bones'].items()))
    root_error = max(root_error, max(float(np.abs(np.array(bpy.data.objects[n].matrix_world) - co).max())
        for n, co in reference['roots'].items()))
bank = json.loads(scene['r12_bank'])
garment = bpy.data.objects[bank['copies']['Hospitaller R11 | back cape']]
protected = bpy.data.objects['R24 chest-carried back cape']
assert [m.name for m in garment.data.materials] == [m.name for m in protected.data.materials]
assert [tuple(f.vertices) for f in garment.data.polygons] == [tuple(f.vertices) for f in protected.data.polygons]
assert [[list(v.uv) for v in u.data] for u in garment.data.uv_layers] == [[list(v.uv) for v in u.data] for u in protected.data.uv_layers]
assert [list(v.vector) for v in garment.data.attributes['R21 approved cloth coordinates'].data] == [
    list(v.vector) for v in protected.data.attributes['R21 approved cloth coordinates'].data]
arrays = np.load(a.samples)
assert len(arrays['raw']) == len(arrays['display']) == 144
control = bpy.data.objects[a.control]
playback_error = pin_error = 0.
contacts = []
body = bpy.data.objects['R21 | transfer body and dependent drape']
equipment = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and o != garment]
for frame in range(1, 145):
    scene.frame_set(frame)
    points, faces = fit.evaluated(garment)
    playback_error = max(playback_error, float(np.linalg.norm(np.array(points) - arrays['display'][frame - 1], axis=1).max()))
    anchor = np.array([v.co[:] for v in control.data.shape_keys.key_blocks[1 + 2 * (frame - 1)].data])
    pin_error = max(pin_error, float(np.linalg.norm(anchor[:a.pin_count] - arrays['raw'][frame - 1, :a.pin_count], axis=1).max()))
    if frame in (1, 8, 19, 37, 49, 61, 67, 79, 95, 103, 111, 126, 144):
        hits = {}
        for obj in equipment:
            other, triangles = fit.evaluated(obj)
            count = len(fit.crossings(points, faces, other, triangles))
            if count:
                hits[obj.name] = count
        contacts.append(dict(frame=frame, crossings=hits))
        print('R33_CONTACT_AUDIT', frame, hits, flush=True)
report = dict(source_sha256=sha(a.source), candidate_sha256=sha(a.candidate), samples_sha256=sha(a.samples),
    mesh_count=len(meshes), action_count=len(actions), rig_count=len(rigs), mesh_errors=mesh_errors, action_errors=action_errors,
    rest_errors=rest_errors, material_count=len(materials), image_count=len(images),
    material_errors=material_errors, image_errors=image_errors, sewn_pin_count=a.pin_count,
    half_frame_pose_samples=len(refs), maximum_pose_difference=pose_error, maximum_root_prop_difference=root_error,
    native_playback_all_144_frames_maximum_m=playback_error, sewn_pin_error_m=pin_error, enabled_physics=[],
    material_uv_topology_original_coordinate_attribute_preserved=True, contacts=contacts,
    limitations=['Sampled exact surface crossings, including intended hidden seam contacts; no containment certificate',
                 'Author visual review and in-game testing remain pending', 'Self-audit, not independent review'])
a.out.write_text(json.dumps(report, indent=2) + '\n')
assert not mesh_errors and not action_errors and not rest_errors and not material_errors and not image_errors
assert pose_error < 1e-5 and root_error < 1e-5
assert playback_error < 1e-5 and pin_error < .001
print('R33_PRESERVATION_PASS', flush=True)

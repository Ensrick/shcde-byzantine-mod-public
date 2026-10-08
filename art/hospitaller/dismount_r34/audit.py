"""Reopened reverse motion, original assets, frozen playback and contact audit."""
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
p.add_argument('--build', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
assert not a.out.exists()
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
digest = lambda value: hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def mesh_digest(obj):
    mesh = obj.data
    keys = {}
    if mesh.shape_keys:
        for key in mesh.shape_keys.key_blocks:
            co = np.empty(len(key.data) * 3, dtype=np.float32)
            key.data.foreach_get('co', co)
            keys[key.name] = hashlib.sha256(co.tobytes()).hexdigest()
    co = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get('co', co)
    return digest(dict(vertices=hashlib.sha256(co.tobytes()).hexdigest(), keys=keys,
        faces=[(list(f.vertices), f.material_index) for f in mesh.polygons],
        groups=[g.name for g in obj.vertex_groups],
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
    return digest(dict(packed=hashlib.sha256(bytes(image.packed_file.data)).hexdigest() if image.packed_file else None,
        source=image.source, colorspace=image.colorspace_settings.name, size=list(image.size), filepath=image.filepath))


def visible():
    for obj in bpy.context.scene.objects:
        obj.hide_viewport = False
        obj.hide_set(False)
        for mod in obj.modifiers:
            if mod.type in ('CLOTH', 'COLLISION'):
                assert not mod.show_viewport and not mod.show_render


build = json.loads(a.build.read_text())
assert sha(a.source) == build['source_sha256'] and sha(a.candidate) == build['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(a.source))
visible()
scene = bpy.context.scene
meshes = {o.name: mesh_digest(o) for o in scene.objects if o.type == 'MESH'}
actions = {act.name: action_digest(act) for act in bpy.data.actions}
rests = {o.name: rest_digest(o) for o in scene.objects if o.type == 'ARMATURE'}
materials = {m.name: material_digest(m) for m in bpy.data.materials}
images = {i.name: image_digest(i) for i in bpy.data.images}
refs = []
phases = np.arange(1, 144.001, .5)
for phase in phases:
    scene.frame_set(int(phase), subframe=float(phase % 1))
    refs.append(dict(bones=np.array([np.array(bpy.data.objects[r].pose.bones[b].matrix_basis) for r, b in build['bone_names']]),
                     roots=np.array([np.array(bpy.data.objects[n].matrix_world) for n in build['root_names']])))
bpy.ops.wm.open_mainfile(filepath=str(a.candidate))
visible()
scene = bpy.context.scene
checks = dict(mesh_errors=[n for n, v in meshes.items() if mesh_digest(bpy.data.objects[n]) != v],
    action_errors=[n for n, v in actions.items() if action_digest(bpy.data.actions[n]) != v],
    rest_errors=[n for n, v in rests.items() if rest_digest(bpy.data.objects[n]) != v],
    material_errors=[n for n, v in materials.items() if material_digest(bpy.data.materials[n]) != v],
    image_errors=[n for n, v in images.items() if image_digest(bpy.data.images[n]) != v])
pose_error = root_error = 0.
for index, phase in enumerate(phases):
    scene.frame_set(int(phase), subframe=float(phase % 1))
    bones = np.array([np.array(bpy.data.objects[r].pose.bones[b].matrix_basis) for r, b in build['bone_names']])
    roots = np.array([np.array(bpy.data.objects[n].matrix_world) for n in build['root_names']])
    pose_error = max(pose_error, float(np.abs(bones - refs[-1 - index]['bones']).max()))
    root_error = max(root_error, float(np.abs(roots - refs[-1 - index]['roots']).max()))
bank = json.loads(scene['r12_bank'])
cape = bpy.data.objects[bank['copies']['Hospitaller R11 | back cape']]
template = bpy.data.objects['R24 chest-carried back cape']
assert [tuple(f.vertices) for f in cape.data.polygons] == [tuple(f.vertices) for f in template.data.polygons]
assert [[list(v.uv) for v in u.data] for u in cape.data.uv_layers] == [[list(v.uv) for v in u.data] for u in template.data.uv_layers]
assert [list(v.vector) for v in cape.data.attributes['R21 approved cloth coordinates'].data] == [
    list(v.vector) for v in template.data.attributes['R21 approved cloth coordinates'].data]
assert [m.name for m in cape.data.materials] == [m.name for m in template.data.materials]
arrays = np.load(a.samples)
assert len(arrays['raw']) == len(arrays['display']) == 144
control = bpy.data.objects['R34 native dismount cape']
playback_error = pin_error = 0.
equipment = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and o != cape]
contacts = []
for frame in range(1, 145):
    scene.frame_set(frame)
    points, faces = fit.evaluated(cape)
    playback_error = max(playback_error, float(np.linalg.norm(np.array(points) - arrays['display'][frame - 1], axis=1).max()))
    anchor = np.array([v.co[:] for v in control.data.shape_keys.key_blocks[1 + 2 * (frame - 1)].data])
    pin_error = max(pin_error, float(np.linalg.norm(anchor[:41] - arrays['raw'][frame - 1, :41], axis=1).max()))
    if frame in (1, 8, 19, 37, 49, 61, 67, 79, 84, 95, 103, 111, 126, 144):
        hits = {}
        for obj in equipment:
            other, triangles = fit.evaluated(obj)
            count = len(fit.crossings(points, faces, other, triangles))
            if count:
                hits[obj.name] = count
        contacts.append(dict(frame=frame, crossings=hits))
        print('R34_CONTACT_AUDIT', frame, hits, flush=True)
report = dict(source_sha256=sha(a.source), candidate_sha256=sha(a.candidate), samples_sha256=sha(a.samples),
    mesh_count=len(meshes), action_count=len(actions), rig_count=len(rests), material_count=len(materials), image_count=len(images),
    **checks, half_frame_pose_samples=len(refs), maximum_reverse_pose_error=pose_error, maximum_reverse_root_error=root_error,
    native_playback_all_144_frames_maximum_m=playback_error, sewn_pin_error_m=pin_error,
    material_uv_topology_original_coordinate_attribute_preserved=True, enabled_physics=[], contacts=contacts,
    limitations=['Sampled strict surface crossings including unclassified sewn-layer contacts, not containment/continuous clearance',
                 'Guided native cloth, inherited uncalibrated fabric settings', 'Single-agent self-audit; author/game review pending'])
a.out.write_text(json.dumps(report, indent=2) + '\n')
assert all(not values for values in checks.values())
assert pose_error < 1e-5 and root_error < 1e-5 and playback_error < 1e-5 and pin_error < .001
print('R34_SAVED_PRESERVATION_PASS', flush=True)

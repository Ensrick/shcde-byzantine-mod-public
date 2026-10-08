"""Join the cape to the actual moving rear hem of the secured mantle."""
import json
import numpy as np
import bpy
from mathutils import Vector
import back_fit


def hem(scene, binding=None):
    bank = json.loads(scene['r12_bank'])
    obj = bpy.data.objects[bank['copies']['Hospitaller R11 | shoulder mantle']]
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    values = np.array([tuple(ev.matrix_world @ v.co) for v in mesh.vertices])
    ev.to_mesh_clear()
    n = len(values) // 2
    mids = (values[:n] + values[n:]) / 2
    assert n == 1425
    ids = np.arange(12 * 29 + 7, 12 * 29 + 22)
    curve = mids[ids]
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]
    if binding is None:
        sampled = np.stack([np.interp(np.linspace(0, distance[-1], 41), distance, curve[:, i]) for i in range(3)], axis=1)
    else:
        sampled = curve[binding[0]] * (1 - binding[1][:, None]) + curve[binding[0] + 1] * binding[1][:, None]
    sampled[:, 2] -= .004
    return sampled


def prepare(scene, obj, collection, fixed_binding=False):
    scene.frame_set(1)
    initial = np.array([v.co[:] for v in obj.data.shape_keys.key_blocks[1].data])
    binding = None
    if fixed_binding:
        bank = json.loads(scene['r12_bank'])
        mantle = bpy.data.objects[bank['copies']['Hospitaller R11 | shoulder mantle']]
        ev = mantle.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = ev.to_mesh()
        co = np.array([tuple(ev.matrix_world @ v.co) for v in mesh.vertices])
        ev.to_mesh_clear()
        n = len(co) // 2
        curve = ((co[:n] + co[n:]) / 2)[12 * 29 + 7:12 * 29 + 22]
        distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]
        target_distance = np.linspace(0, distance[-1], 41)
        segment = np.clip(np.searchsorted(distance, target_distance, side='right') - 1, 0, len(curve) - 2)
        t = (target_distance - distance[segment]) / (distance[segment + 1] - distance[segment])
        binding = (segment, t)
    target = hem(scene, binding)
    row = np.arange(len(initial)) // 41
    col = np.arange(len(initial)) % 41
    weight = np.maximum(1 - row / 20, 0)
    delta = (target - initial[:41])[col] * weight[:, None]
    seeded = initial + delta
    obj.data.calc_loop_triangles()
    faces = np.array([t.vertices[:] for t in obj.data.loop_triangles])
    fitted, report = back_fit.fit(seeded, faces, list(collection.objects), radial=True, limit=.18)
    # The attachment is defined by the real mantle hem, never by a projection.
    fitted[:41] = target
    delta = fitted - initial
    rig = bpy.data.objects['Templar']
    scene.frame_set(1)
    inverse = np.linalg.inv(np.array(rig.matrix_world @ rig.pose.bones['mixamorig:Spine2'].matrix))
    for index, key in enumerate(list(obj.data.shape_keys.key_blocks)[1:]):
        frame = 1 + index * .5
        scene.frame_set(int(frame), subframe=frame % 1)
        matrix = np.array(rig.matrix_world @ rig.pose.bones['mixamorig:Spine2'].matrix) @ inverse
        values = np.array([v.co[:] for v in key.data]) + delta @ matrix[:3, :3].T
        current = hem(scene, binding)
        difference = current - values[:41]
        values += difference[col] * np.maximum(1 - row / 3, 0)[:, None]
        values[:41] = current
        key.data.foreach_set('co', values.astype(np.float32).ravel())
    rest = np.array([v.co[:] for v in obj.data.shape_keys.key_blocks['Basis'].data])
    obj.data.shape_keys.key_blocks['Basis'].data.foreach_set('co', (rest + delta).astype(np.float32).ravel())
    obj.data.update()
    obj.data.shape_keys.update_tag()
    scene.frame_set(1)
    report.update(attachment='Actual secured mantle rear hem, native row12 columns7..21, arc-length resampled to41 cape vertices',
                  sewn_points=41, half_frame_attachment_tracks=287, post_bake_projection=False)
    report['fixed_material_correspondence'] = fixed_binding
    if fixed_binding:
        report['binding_segments'] = binding[0].tolist()
        report['binding_weights'] = binding[1].tolist()
    print('R33_MANTLE_ATTACHMENT', json.dumps(report), flush=True)
    return report

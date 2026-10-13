"""Pinned old collector plus stricter paired clocks/inventory for one new cape.

Imports only existing read-only collection helpers. Never saves a scene and
never edits an existing actor. Source comparison opens use the exact R34 file.
"""
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
SOURCE = Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend')
SOURCE_SHA = '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
HELPER_MANIFEST = REPO/'art/lord/varangian_base/boot_gold_r34/SOURCE_HELPER_HASHES.json'
HELPER_MANIFEST_SHA = 'dc1cf0c398e70785f806ccf070f896ff59554f0403c3dc2441ee979518ae1493'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_collectors():
    assert sha(HELPER_MANIFEST) == HELPER_MANIFEST_SHA, 'Pinned helper manifest changed'
    manifest = json.loads(HELPER_MANIFEST.read_text())
    for path, expected in manifest.items():
        assert sha(REPO/path) == expected, ('Pinned native dependency changed', path)
    sys.path.insert(0, str(REPO/'art/lord/varangian_base/purple_r33'))
    import native_check as nc
    assert Path(nc.__file__).resolve() == (REPO/'art/lord/varangian_base/purple_r33/native_check.py').resolve()
    assert Path(nc.mm.__file__).resolve() == (REPO/'art/lord/varangian_base/elbow_fit_r32/audit_preservation/modifier_metadata_v3.py').resolve()
    assert Path(nc.supp.__file__).resolve() == (REPO/'art/lord/varangian_base/waist_connection_r31/audit_preservation/scoped_guard.py').resolve()
    for module, relative in [('stable_signature', 'art/lord/varangian_base/donor_arms_r30/stable_signature.py'),
                              ('elbow_guard', 'art/lord/varangian_base/elbow_fit_r32/audit_preservation/elbow_guard.py')]:
        assert module in sys.modules and Path(sys.modules[module].__file__).resolve() == (REPO/relative).resolve(), ('Unexpected imported helper', module)
    # stable_signature imports model_signature lazily; bind it from the exact
    # verified source path now, before the first collection.
    import model_signature
    assert Path(model_signature.__file__).resolve() == (REPO/'art/lord/varangian_base/skirt_restore_r29/model_signature.py').resolve()
    return nc, manifest


def scalar_controls(value, mm, path):
    """Writable scalar/array/ID controls; named containers have explicit capture."""
    result = {}
    for prop in value.bl_rna.properties:
        name = prop.identifier
        if name == 'rna_type' or prop.is_readonly or prop.type == 'COLLECTION':
            continue
        field = getattr(value, name)
        if prop.type == 'POINTER' and field is not None and not isinstance(field, mm.bpy.types.ID):
            continue
        if isinstance(field, float) and not math.isfinite(field):
            result[name] = {'IEEE_float_hex': field.hex()}
        else:
            result[name] = mm.plain(field, path + '/' + name)
    return result


def action_metadata(action, mm):
    def group_capture(g):
        return {'controls': scalar_controls(g, mm, action.name + '/group'),
                'channels': [[fc.data_path, fc.array_index] for fc in g.channels]}
    def fc_capture(fc):
        key_fields = ['handle_left_type', 'handle_right_type', 'easing', 'type', 'amplitude', 'back', 'period']
        controls = [[getattr(k, p) for p in key_fields] for k in fc.keyframe_points]
        return {'controls': scalar_controls(fc, mm, action.name + '/fcurve'),
                'group': fc.group.name if fc.group else None,
                'modifiers': [mm.rna(m, action.name + '/fcurve/modifier/' + str(i)) for i,m in enumerate(fc.modifiers)],
                'key_controls_fields': key_fields,
                'key_controls_sha256': hashlib.sha256(json.dumps(controls, allow_nan=False).encode()).hexdigest(),
                'sampled_points': hashlib.sha256(json.dumps([list(p.co) for p in fc.sampled_points], allow_nan=False).encode()).hexdigest()}
    row = {'controls': scalar_controls(action, mm, action.name),
           'slots': [{'controls': scalar_controls(s, mm, action.name + '/slot'),
                      'identifier': s.identifier, 'handle': s.handle,
                      'target_id_type': s.target_id_type} for s in action.slots], 'layers': []}
    if action.is_action_layered:
        for layer in action.layers:
            lr = {'controls': scalar_controls(layer, mm, action.name + '/layer'), 'strips': []}
            for strip in layer.strips:
                sr = {'controls': scalar_controls(strip, mm, action.name + '/strip'), 'channelbags': []}
                if hasattr(strip, 'channelbags'):
                    for bag in strip.channelbags:
                        sr['channelbags'].append({'slot_handle': bag.slot_handle,
                                                   'fcurves': [fc_capture(fc) for fc in bag.fcurves],
                                                   'groups': [group_capture(g) for g in bag.groups]})
                lr['strips'].append(sr)
            row['layers'].append(lr)
    else:
        row['legacy_fcurves'] = [fc_capture(fc) for fc in action.fcurves]
        row['legacy_groups'] = [group_capture(g) for g in action.groups]
    # Raw coordinate/handle hashes are already protected by the frozen helper;
    # this supplemental metadata protects slots/layers/mute/modifiers/easing.
    return row


def node_group_metadata(group, mm):
    nodes = {}
    for n in group.nodes:
        sockets = {}
        for kind in ['inputs', 'outputs']:
            sockets[kind] = [{'identifier': s.identifier, 'name': s.name,
                              'type': s.bl_idname,
                              'controls': scalar_controls(s, mm, group.name + '/' + n.name + '/' + kind)}
                             for s in getattr(n, kind)]
        nodes[n.name] = {'type': n.bl_idname, 'controls': scalar_controls(n, mm, group.name + '/' + n.name),
                         'sockets': sockets}
    return {'type': group.bl_idname, 'controls': scalar_controls(group, mm, group.name),
            'nodes': nodes,
            'links': [[l.from_node.name, l.from_socket.identifier,
                       l.to_node.name, l.to_socket.identifier, l.is_muted] for l in group.links],
            'interface': [scalar_controls(item, mm, group.name + '/interface') for item in group.interface.items_tree]}


def animation(ad, mm, path):
    if ad is None:
        return None
    slot = getattr(ad, 'action_slot', None)
    return {'action': ad.action.name if ad.action else None,
            'slot': slot.identifier if slot else None,
            'slot_handle': getattr(ad, 'action_slot_handle', None),
            'use_nla': ad.use_nla, 'action_blend_type': ad.action_blend_type,
            'action_extrapolation': ad.action_extrapolation,
            'action_influence': ad.action_influence,
            'nla': [mm.rna(track, path + '/nla/' + str(i)) for i, track in enumerate(ad.nla_tracks)],
            'drivers': [mm.rna(fc, path + '/driver/' + str(i)) for i, fc in enumerate(ad.drivers)]}


def extra_state(nc):
    """All ID names, object data/bindings/clocks, constraints and scene clocks."""
    bpy, mm = nc.bpy, nc.mm
    bpy.context.scene.frame_set(240)
    bpy.context.view_layer.update()
    inventories = sorted(p.identifier for p in bpy.data.bl_rna.properties
                         if p.type == 'COLLECTION' and p.identifier != 'rna_type')
    for kind in inventories:
        assert all(isinstance(d, bpy.types.ID) for d in getattr(bpy.data, kind)), ('Unsupported non-ID collection', kind)
    inventory = {kind: sorted(x.name for x in getattr(bpy.data, kind)) for kind in inventories}
    objects, animations = {}, {}
    for obj in bpy.data.objects:
        row = {'type': obj.type, 'data': obj.data.name if obj.data else None,
               'parent': obj.parent.name if obj.parent else None,
               'parent_type': obj.parent_type, 'parent_bone': obj.parent_bone,
               'parent_inverse': [list(x) for x in obj.matrix_parent_inverse],
               'world': [list(x) for x in obj.matrix_world],
               'local': [list(x) for x in obj.matrix_local],
               'basis': [list(x) for x in obj.matrix_basis],
               'hide_render': obj.hide_render, 'hide_viewport': obj.hide_viewport,
               'hide_get': obj.hide_get(), 'rotation_mode': obj.rotation_mode,
               'collections': sorted(c.name for c in obj.users_collection),
               'custom': mm.plain({k: obj[k] for k in obj.keys()}, obj.name + '/properties'),
               'constraints': [mm.rna(c, obj.name + '/constraint/' + str(i))
                               for i, c in enumerate(obj.constraints)],
               'field': mm.rna(obj.field, obj.name + '/field') if obj.field else None}
        if obj.type == 'ARMATURE':
            row['pose_constraints'] = {b.name: [mm.rna(c, obj.name + '/' + b.name + '/constraint/' + str(i))
                                               for i, c in enumerate(b.constraints)] for b in obj.pose.bones}
            row['pose_controls'] = {b.name: {'controls':scalar_controls(b,mm,obj.name+'/'+b.name),
                                             'custom':mm.plain({k:b[k] for k in b.keys()},obj.name+'/'+b.name+'/custom')}
                                    for b in obj.pose.bones}
        if obj.type == 'MESH':
            row['shape_keys'] = obj.data.shape_keys.name if obj.data.shape_keys else None
        objects[obj.name] = row
    for kind in inventories:
        for data in getattr(bpy.data, kind):
            if hasattr(data, 'animation_data'):
                animations[data.bl_rna.identifier + ':' + data.name] = animation(data.animation_data, mm, kind + '/' + data.name)
            if kind in {'materials', 'worlds'} and data.node_tree:
                animations['NodeTree:' + kind + ':' + data.name] = animation(data.node_tree.animation_data, mm, kind + '/' + data.name + '/nodes')
    scenes = {s.name: {'frame_start': s.frame_start, 'frame_end': s.frame_end,
                        'fps': s.render.fps, 'fps_base': s.render.fps_base,
                        'frame_map_old': s.render.frame_map_old, 'frame_map_new': s.render.frame_map_new,
                        'world': s.world.name if s.world else None,
                        'camera': s.camera.name if s.camera else None,
                        'gravity': list(s.gravity), 'use_gravity': s.use_gravity,
                        'unit_scale': s.unit_settings.scale_length,
                        'objects': sorted(o.name for o in s.objects)} for s in bpy.data.scenes}
    # Scene membership includes one added object and is normalized separately.
    collections = {c.name: {'objects': sorted(o.name for o in c.objects),
                            'children': sorted(k.name for k in c.children),
                            'hide_render': c.hide_render, 'hide_viewport': c.hide_viewport}
                   for c in bpy.data.collections}
    for s in bpy.data.scenes:
        collections['SCENE_ROOT:' + s.name] = {'objects': sorted(o.name for o in s.collection.objects),
                                               'children': sorted(c.name for c in s.collection.children),
                                               'hide_render': s.collection.hide_render,
                                               'hide_viewport': s.collection.hide_viewport}
    return {'inventory': inventory, 'objects': objects, 'animation': animations,
            'scenes': scenes, 'collections': collections,
            'actions': {a.name: action_metadata(a, mm) for a in bpy.data.actions},
            'node_groups': {g.name: node_group_metadata(g, mm) for g in bpy.data.node_groups},
            'rig_data': {a.name:{b.name:{'head_local':list(b.head_local),'tail_local':list(b.tail_local),
                                       'matrix_local':[list(r) for r in b.matrix_local],
                                       'parent':b.parent.name if b.parent else None,
                                       'controls':scalar_controls(b,mm,a.name+'/'+b.name),
                                       'custom':mm.plain({k:b[k] for k in b.keys()},a.name+'/'+b.name+'/custom')}
                                 for b in a.bones} for a in bpy.data.armatures}}


def object_world_vertices(obj, depsgraph):
    """Actual evaluated mesh local float32 -> world float64, with native topology."""
    import numpy as np
    ev = obj.evaluated_get(depsgraph)
    mesh = ev.to_mesh()
    try:
        co = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3).astype(np.float64)
        matrix = np.asarray(ev.matrix_world, np.float64)
        world = co @ matrix[:3, :3].T + matrix[:3, 3]
        mesh.calc_loop_triangles()
        tri = np.asarray([list(t.vertices) for t in mesh.loop_triangles], np.int32).reshape(-1, 3)
        assert np.isfinite(world).all(), ('Nonfinite native geometry', obj.name)
        return world, tri
    finally:
        ev.to_mesh_clear()

"""Actual saved cloak geometry vs exact raw Cloth samples; no actor writes.

Solidify is disabled ONLY on the declared new cape for midsurface evaluation,
then restored before sampling physical thickness. Existing modifiers/actors
remain untouched. Half phases test declared linear playback, not a half-step
native Cloth solve. Contacts are measured crossings, not collision approval.
"""
import json
import copy
from pathlib import Path
import numpy as np
from native_capture import object_world_vertices, sha


def curves(action):
    if action.is_action_layered:
        return [fc for layer in action.layers for strip in layer.strips
                if hasattr(strip, 'channelbags') for bag in strip.channelbags for fc in bag.fcurves]
    return list(action.fcurves)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def check_solidify_recipe(nc, modifier):
    """Immutable R34/R25 two-millimetre render recipe; only name changes.

    RNA defaults do not describe constructor-initialized common modifier flags.
    The explicit immutable source recipe avoids that false rejection while
    protecting every new-render control instead of exempting the new modifier.
    """
    base = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/source')
    receipt = json.loads((base/'receipt.json').read_text())
    require(sha(base/'state.json') == receipt['state_sha256'], 'Changed Solidify source authority')
    frozen = json.loads((base/'state.json').read_text())['modifiers']['Lord_R25_Native_Cape_Replay']
    require(len(frozen) == 1 and frozen[0]['rna_type'] == 'SolidifyModifier', 'Source Solidify authority unexpected')
    expected = copy.deepcopy(frozen[0])
    expected['writable_properties']['name'] = 'R35 two millimetre wool thickness'
    require(expected['writable_properties']['thickness'] == float(np.float32(.002))
            and expected['writable_properties']['offset'] == 0., 'Source thickness authority differs')
    actual = nc.mm.rna(modifier, 'R35/new/Solidify')
    require(actual == expected, ('New Solidify controls differ from immutable two-millimetre render recipe',
            {k: [expected['writable_properties'].get(k),v] for k,v in actual['writable_properties'].items()
             if expected['writable_properties'].get(k) != v}))
    return {'expected_origin': 'Pinned source R34 hidden R25 Solidify; new modifier name only', 'controls': expected}


def check_setup(nc, obj, names, data, initial):
    bpy = nc.bpy
    key = obj.data.shape_keys
    require(obj.name == names['object'] and obj.type == 'MESH', 'Wrong replay object')
    require(obj.data.name == names['mesh'] and key and key.name == names['key'], 'Broken object/mesh/Key linkage')
    require(obj.parent is None and not obj.constraints and not obj.vertex_groups, 'Replay unexpectedly actor-bound')
    require(not obj.hide_render and not obj.hide_viewport and not obj.hide_get() and obj.visible_get(), 'Replay hidden')
    require(np.array_equal(np.asarray(obj.matrix_world), np.eye(4)), 'World-space raw replay transformed')
    require(obj.animation_data is None and obj.data.animation_data is None, 'New actor/object clock')
    require(len(obj.modifiers) == 1 and obj.modifiers[0].type == 'SOLIDIFY', 'Replay modifier recipe differs')
    solid = obj.modifiers[0]
    solidify_recipe = check_solidify_recipe(nc, solid)
    require(abs(solid.thickness - .002) < 1e-9 and solid.offset == 0 and solid.show_viewport and solid.show_render,
            'Wrong cloak thickness/offset/visibility')
    require(len(obj.material_slots) == 1 and obj.material_slots[0].link == 'DATA'
            and obj.material_slots[0].material.name == 'team_colour_varangian_cloak_red', 'Original team cloth not assigned')
    require(key.use_relative and key.reference_key.name == 'Basis', 'Wrong relative replay Basis')
    require([k.name for k in key.key_blocks] == ['Basis'] + [f'Native frame {f}' for f in range(120, 241)],
            'Missing/extra/native frame shape key order changed')
    ad = key.animation_data
    require(ad is not None and ad.action is not None and ad.action.name == names['action'], 'Missing/misbound replay action')
    require(not ad.nla_tracks and not ad.drivers, 'Unexpected replay NLA/drivers')
    require(ad.action_influence == 1 and ad.action_blend_type == 'REPLACE', 'Replay action blend altered')
    require(not ad.action.is_action_layered or ad.action_slot is not None, 'Missing layered replay action slot')
    if ad.action.is_action_layered:
        require(len(ad.action.slots) == 1 and ad.action_slot.target_id_type == 'KEY', 'Extra/wrong replay slot target')
    fcurves = curves(ad.action)
    require(len(fcurves) == 121, 'Replay curve count differs')
    by_path = {fc.data_path: fc for fc in fcurves}
    require(len(by_path) == 121, 'Duplicate replay paths')
    for frame in range(240, 361):
        path = 'key_blocks[' + json.dumps(f'Native frame {frame-120}') + '].value'
        require(path in by_path, ('Native replay path missing', frame))
        fc = by_path[path]
        require(fc.array_index == 0 and not fc.mute and not fc.modifiers and not fc.sampled_points,
                ('Replay control muted/modified', frame))
        require([[float(v) for v in k.co] for k in fc.keyframe_points] == [[frame-1, 0], [frame, 1], [frame+1, 0]],
                ('Replay triangle-linear keys differ', frame))
        require(all(k.interpolation == 'LINEAR' for k in fc.keyframe_points), ('Nonlinear replay', frame))
    vertices = len(obj.data.vertices)
    require(vertices == 1073 and data['positions'].shape == (301, vertices, 3), 'Incomplete raw simulation')
    require(np.array_equal(data['frames'], np.arange(301)), 'Incomplete raw native frame range')
    require(np.array_equal(data['pins'], np.arange(37)), 'Native pin identity changed')
    require(np.array_equal(data['review_positions'], data['positions'][120:241]), 'Review samples edited independently')
    require(np.isfinite(data['positions']).all(), 'Nonfinite raw simulation')
    require([list(p.vertices) for p in obj.data.polygons] == data['faces'].tolist(), 'Replay topology differs from raw')
    require(np.array_equal(initial['faces'], data['faces']) and np.array_equal(initial['pins'], data['pins']), 'Native topology/pins differ from source input')
    require(len(obj.data.uv_layers) == 1 and obj.data.uv_layers.active_index == 0 and obj.data.uv_layers[0].active_render,
            'Replay UV selectors differ')
    uv = np.empty(len(obj.data.uv_layers[0].data)*2, np.float32)
    obj.data.uv_layers[0].data.foreach_get('uv', uv)
    require(np.allclose(uv.reshape(-1, 2), initial['uv'], rtol=0, atol=1e-7), 'Replay original UV altered')
    for k in key.key_blocks:
        require(not k.mute and k.relative_key == key.reference_key and k.vertex_group == '', 'Replay key muted/masked')
        co = np.empty(len(k.data)*3, np.float32)
        k.data.foreach_get('co', co)
        frame = 120 if k.name == 'Basis' else int(k.name.removeprefix('Native frame '))
        require(np.array_equal(co.reshape(-1,3), data['positions'][frame].astype(np.float32)),
                ('Raw saved key coordinates differ from native float32 storage', k.name))
    return {'object': obj.name, 'mesh': obj.data.name, 'key': key.name, 'action': ad.action.name,
            'slot': ad.action_slot.identifier if ad.action_slot else None,
            'vertex_count': vertices, 'face_count': len(obj.data.polygons),
            'material': obj.material_slots[0].material.name, 'binding': 'world identity/no parent',
            'linear_one_hot_curves': 121, 'original_UV': 'MATCH within float32 storage',
            'solidify_recipe': solidify_recipe}


def evaluate_replay(nc, obj, names, build, root, out, contact=True):
    bpy = nc.bpy
    data = np.load(root/'native_samples.npz', allow_pickle=False)
    initial = np.load(root/'initial.npz', allow_pickle=False)
    pin_file = root/'pin_targets.npz'
    targets = np.load(pin_file, allow_pickle=False)
    require(targets['targets'].shape == (361, 37, 3) and np.array_equal(targets['pins'], data['pins']), 'Pin target authority incomplete')
    require(np.isfinite(targets['targets']).all(), 'Nonfinite sewn target authority')
    source_setup = json.loads((root/'SETUP.json').read_text())
    require(build['colliders'] == source_setup['colliders'], 'Native collider selection changed after solve')
    setup = check_setup(nc, obj, names, data, initial)
    # Independently reconstruct original actor-bound sewn targets. This catches
    # a finite but altered target file, instead of trusting a late computed hash.
    from mathutils import Vector
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
    matrix0 = rig.matrix_world @ rig.pose.bones['spine_03'].matrix
    bound = [matrix0.inverted() @ Vector(initial['positions'][i]) for i in data['pins']]
    solid = obj.modifiers[0]
    flags = (solid.show_viewport, solid.show_render)
    phases, points, key_values, contact_rows, triangulations = [], [], [], [], []
    maximum_target_error = 0.
    try:
        solid.show_viewport = solid.show_render = False
        for i in range(241):
            phase = 240 + i*.5
            bpy.context.scene.frame_set(int(phase), subframe=phase % 1)
            bpy.context.view_layer.update()
            actual, triangles = object_world_vertices(obj, bpy.context.evaluated_depsgraph_get())
            require(actual.shape == (1073, 3), ('Mid-surface topology changed', phase))
            lo, hi = int(np.floor(phase)), int(np.ceil(phase))
            expected = (data['positions'][lo-120] + data['positions'][hi-120])*.5 if lo != hi else data['positions'][lo-120]
            error = float(np.linalg.norm(actual - expected, axis=1).max())
            require(error <= 1e-6, ('Saved native raw/linear replay mismatch', phase, error))
            expected_weights = np.zeros(121)
            expected_weights[lo-240] += 1 if lo == hi else .5
            if lo != hi:
                expected_weights[hi-240] += .5
            weights = np.asarray([k.value for k in obj.data.shape_keys.key_blocks[1:]])
            require(np.array_equal(weights, expected_weights), ('Replay key blending wrong', phase))
            if lo == hi:
                pose = rig.matrix_world @ rig.pose.bones['spine_03'].matrix
                expected_targets = np.asarray([pose @ p for p in bound])
                target_error = float(np.linalg.norm(targets['targets'][lo-120] - expected_targets, axis=1).max())
                require(target_error <= 1e-6, ('Sewn targets do not follow protected actual actor', phase, target_error))
                maximum_target_error = max(maximum_target_error, target_error)
            points.append(actual); key_values.append(weights); triangulations.append(triangles)
            phases.append({'phase': phase, 'raw_or_declared_interpolation_error_m': error})
    finally:
        solid.show_viewport, solid.show_render = flags
        bpy.context.view_layer.update()
    actual = np.asarray(points)
    pin_errors = np.linalg.norm(actual[::2, data['pins']] - targets['targets'][120:241], axis=2)
    pin_to_raw = np.linalg.norm(actual[::2, data['pins']] - data['positions'][120:241, data['pins']], axis=2)
    np.savez_compressed(out/'replay_motion.npz', phases=np.arange(240, 360.5, .5), native_phases=np.arange(120,240.5,.5),
                        world_positions=actual, triangles_by_phase=np.asarray(triangulations), pins=data['pins'],
                        key_values=np.asarray(key_values), native_targets=targets['targets'][120:241])
    if contact:
        contact_rows = measure_contacts(nc, obj, build['colliders'], data['pins'], actual[::2], data['faces'])
        nc.write(out/'contacts.json', contact_rows)
    bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
    return {'setup': setup, 'native_integer_samples': 121, 'native_review_frames':[120,240], 'display_review_frames':[240,360], 'loop_seam':'UNFINISHED', 'linear_half_phases': 120,
            'maximum_replay_error_m': max(p['raw_or_declared_interpolation_error_m'] for p in phases),
            'pin_error_to_sewn_native_targets_m': {'maximum': float(pin_errors.max()), 'mean': float(pin_errors.mean())},
            'pin_replay_error_to_raw_m': float(pin_to_raw.max()),
            'independent_target_error_to_protected_spine03_m': maximum_target_error,
            'maximum_half_phase_vertex_step_m': float(np.linalg.norm(np.diff(actual, axis=0), axis=2).max()),
            'native_review_wrap_gap_m': float(np.linalg.norm(actual[-1]-actual[0], axis=1).max()),
            'hem_z_range_m': [float(actual[:,:,2].min()), float(actual[:,:,2].max())],
            'phase_comparison': phases,
            'contacts': contact_rows.get('summary') if isinstance(contact_rows, dict) else 'NOT RUN',
            'native_solve_excluded_colliders': source_setup['excluded_colliders'],
            'pin_targets_sha256': sha(pin_file),
            'limitations': 'Raw integer Cloth samples; half phases are declared linear replay, not another Cloth solve. Wrap is measured, not repaired. Triangle intersections are reported without author/collision-clearance acceptance.'}


def solidify_source_map(world, triangles, midsurface, faces):
    """Verify actual standard EXTRUDE ordering before assigning source IDs.

    Midpoints prove point correspondence; each mapped triangle must belong to
    exactly one original sheet face or its boundary edge. Failure stops instead
    of inventing source identity for arbitrary generated geometry.
    """
    from collections import Counter
    n = len(midsurface)
    require(world.shape == (n*2,3) and triangles.max() < n*2, 'Unexpected Solidify layout; source map not proven')
    error = float(np.linalg.norm((world[:n]+world[n:])*.5 - midsurface, axis=1).max())
    require(error <= 1e-6, ('Solidify source vertex order/midpoint not proven', error))
    owners = [set() for _ in range(n)]
    edges = Counter()
    for fi, face in enumerate(faces):
        ids = [int(v) for v in face]
        for vi in ids:
            owners[vi].add(fi)
        for a,b in zip(ids,ids[1:]+ids[:1]):
            edges[tuple(sorted([a,b]))] += 1
    boundary = {e for e,count in edges.items() if count == 1}
    source_vertices = triangles % n
    source_faces = []
    for ids in source_vertices:
        unique = sorted(set(int(v) for v in ids))
        require(len(unique) in {2,3}, ('Unexpected mapped triangle', unique))
        if len(unique) == 2:
            require(tuple(unique) in boundary, ('Generated rim does not follow original boundary', unique))
        matches = set.intersection(*(owners[i] for i in unique))
        require(len(matches) == 1, ('Generated triangle has no unique source sheet face', unique, matches))
        source_faces.append(next(iter(matches)))
    return source_vertices, np.asarray(source_faces, np.int32), error


def measure_contacts(nc, cape, collider_names, pins, midsurfaces, source_faces):
    """All integer phases, actual Solidify-on geometry and every declared target."""
    from mathutils.bvhtree import BVHTree
    bpy = nc.bpy
    require(collider_names and len(set(collider_names)) == len(collider_names), 'Empty/duplicate collider selection')
    rows, totals = [], {n: {'phases_with_crossings': 0, 'maximum_pairs': 0, 'total_pairs': 0,
                          'pin_adjacent_pairs': 0, 'free_cloth_pairs': 0} for n in collider_names}
    maximum_mapping_error = 0.
    for frame in range(240, 361):
        bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        cv, ct = object_world_vertices(cape, dg)
        require(len(ct) > 0, 'Empty actual cloak geometry')
        source_vertex_map, source_face_map, mapping_error = solidify_source_map(cv,ct,midsurfaces[frame-240],source_faces)
        maximum_mapping_error = max(maximum_mapping_error,mapping_error)
        ctree = BVHTree.FromPolygons(cv.tolist(), ct.tolist(), all_triangles=True)
        hits = {}
        for name in collider_names:
            target = bpy.data.objects.get(name)
            require(target is not None and target.type == 'MESH', ('Missing actual collider', name))
            require(not target.hide_render and not target.hide_viewport and not target.hide_get(), ('Collider invisible', name))
            tv, tt = object_world_vertices(target, dg)
            require(len(tv) and len(tt), ('Empty collider selected', name, frame))
            pairs = sorted(ctree.overlap(BVHTree.FromPolygons(tv.tolist(), tt.tolist(), all_triangles=True)))
            row = {'pairs': len(pairs)}
            if pairs:
                # Complete triangle identity pairs retained; location examples
                # are centroids, not fabricated intersection coordinates.
                row['triangle_pairs'] = [[int(a), int(b)] for a,b in pairs]
                groups = {'PIN_ADJACENT': [], 'FREE_CLOTH': []}
                for a,b in pairs:
                    label = 'PIN_ADJACENT' if np.isin(source_vertex_map[a],pins).any() else 'FREE_CLOTH'
                    groups[label].append((a,b))
                row['classification'] = {}
                examples = []
                for label, hits_here in groups.items():
                    point_ids = sorted({int(v) for a,b in hits_here for v in source_vertex_map[a]})
                    row['classification'][label] = {'pairs':len(hits_here),
                        'source_face_ids':sorted({int(source_face_map[a]) for a,b in hits_here}),
                        'source_vertex_ids':point_ids,
                        'source_rows':sorted({v//37 for v in point_ids}),
                        'source_columns':sorted({v%37 for v in point_ids})}
                    examples.extend(hits_here[:4])
                row['examples'] = [{'cape_evaluated_triangle': int(a), 'collider_evaluated_triangle': int(b),
                                    'cape_vertex_ids': ct[a].tolist(),
                                    'cape_source_vertex_ids':source_vertex_map[a].tolist(),
                                    'cape_source_face_id':int(source_face_map[a]),
                                    'cape_triangle_centroid_world_m': cv[ct[a]].mean(axis=0).tolist(),
                                    'collider_triangle_centroid_world_m': tv[tt[b]].mean(axis=0).tolist()}
                                   for a,b in examples]
                totals[name]['phases_with_crossings'] += 1
                totals[name]['maximum_pairs'] = max(totals[name]['maximum_pairs'], len(pairs))
                totals[name]['total_pairs'] += len(pairs)
                totals[name]['pin_adjacent_pairs'] += len(groups['PIN_ADJACENT'])
                totals[name]['free_cloth_pairs'] += len(groups['FREE_CLOTH'])
            hits[name] = row
        rows.append({'frame': frame, 'actual_cape_vertices': len(cv), 'actual_cape_triangles': len(ct), 'targets': hits})
    return {'summary': {'integer_phases': 121, 'actual_targets': len(collider_names),
                        'solidify': 'ON: actual2mm rendered geometry', 'per_target': totals},
            'source_mapping': {'world_pair_midpoint_maximum_error_m': maximum_mapping_error,
                               'sheet_vertex_grid':[29,37], 'policy':'Verified pair-midpoints and unique original-face/boundary-edge topology',
                               'PIN_ADJACENT':'Triangle includes an original37-row0 pin; classification does NOT excuse the crossing'},
            'rows': rows,
            'limits': 'BVH triangle crossings do not detect fully enclosed surfaces or prove continuous collision freedom.121 integer contact phases only; interpolation contacts not tested. No contacts silently excluded, including covered neckline/pinned region. Original face identity is separately verified; evaluated triangle IDs remain generated native IDs.'}

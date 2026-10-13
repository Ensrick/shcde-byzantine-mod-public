"""Bounded read-only dense18 crossing/proxy diagnostic; no cloth solve or save."""
import hashlib
import json
import os
import sys
import time
import traceback
from collections import Counter, defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
sys.path[:0] = [str(OWN), str(REPO / 'art/tools'), str(REPO / 'art/reference_workflow/checks'),
                 str(REPO / 'art/lord/varangian_base/walk_cloak_r35/audit_review')]
import contact_gate_dense18 as cg
import native_capture as cap
import gear_kit as gk
import compare_preservation as cp
import replay_v2 as replay

ROOT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36')
CANDIDATE_SHA = '9e39ac33462566ebcc9eec0c523df6d717d4d0a0e103d5d2f8771ebd7f09af2d'
CONTACT_ROWS_SHA = '47c7a1d4827e6440d5d00fcb94a177ca150cd3b8e697e43c8a078ecfe3fac0bc'
NATIVE_RECIPE_SHA = '89607d5dce2a285d22ba1ddf527bccf133a1c97d7e15dd55904e46340ff58ec3'
SELECTED = {'Lord_R17_Neck_and_Upper_Chest_Guard': (355, [256, 257, 330, 343]),
            'Lord_R30_Scale_shoulder_l': (388, [278, 285, 314, 317])}


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def topology(vertices, triangles):
    def edges_for(tri):
        edges = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
        counts = Counter(tuple(sorted(e)) for e in edges.tolist())
        directed = Counter(tuple(e) for e in edges.tolist())
        return {'boundary_edges': sum(n == 1 for n in counts.values()),
                'nonmanifold_edges': sum(n > 2 for n in counts.values()),
                'inconsistent_shared_edge_orientation': sum(n == 2 and directed[e] != 1
                                                             for e, n in counts.items())}
    indexed = edges_for(triangles)
    unique, inverse = np.unique(vertices, axis=0, return_inverse=True)
    welded = edges_for(inverse[triangles])
    normal = np.cross(vertices[triangles[:, 1]] - vertices[triangles[:, 0]],
                      vertices[triangles[:, 2]] - vertices[triangles[:, 0]])
    return {'indexed': indexed, 'exact_position_welded': welded,
            'exact_position_welded_vertices': len(unique),
            'degenerate_triangles': int(np.sum(np.linalg.norm(normal, axis=1) < 1e-12)),
            'closed_consistent_surface': all(welded[k] == 0 for k in welded),
            'signed_volume_m3': float(np.einsum('ij,ij->', vertices[triangles[:, 0]],
                np.cross(vertices[triangles[:, 1]], vertices[triangles[:, 2]])) / 6)}


def winding(points, body):
    result = []
    for start in range(0, len(points), 24):
        p = points[start:start + 24]
        a, b, c = (body[None, :, i, :] - p[:, None, :] for i in range(3))
        la, lb, lc = (np.linalg.norm(v, axis=2) for v in (a, b, c))
        numerator = np.einsum('pij,pij->pi', a, np.cross(b, c))
        denominator = la * lb * lc + np.einsum('pij,pij->pi', a, b) * lc
        denominator += np.einsum('pij,pij->pi', b, c) * la + np.einsum('pij,pij->pi', c, a) * lb
        result.extend((np.sum(2 * np.arctan2(numerator, denominator), axis=1) / (4 * np.pi)).tolist())
    return np.asarray(result)


def sample_triangle(triangle, subdivisions=32):
    weights = np.asarray([(a / subdivisions, b / subdivisions, 1 - (a + b) / subdivisions)
                          for a in range(subdivisions + 1) for b in range(subdivisions + 1 - a)])
    return weights @ triangle


def distances(points, vertices, triangles, tree, closed):
    near = [tree.find_nearest(Vector(point)) for point in points]
    assert all(row[0] is not None for row in near)
    normals = np.asarray([tuple(row[1]) for row in near])
    distance = np.asarray([row[3] for row in near])
    nearest = np.asarray([tuple(row[0]) for row in near])
    signed = np.einsum('ij,ij->i', points - nearest, normals)
    values = {'point_count': len(points), 'minimum_unsigned_clearance_m': float(distance.min()),
              'minimum_oriented_nearest_surface_clearance_m': float(signed.min()),
              'maximum_oriented_nearest_surface_clearance_m': float(signed.max()),
              'negative_nearest_normal_samples': int(np.sum(signed < -1e-7)),
              'surface_closed_consistent': closed}
    inside = np.zeros(len(points), bool)
    if closed:
        # Winding is used only when the complete actual surface is closed/coherent.
        wn = winding(points, vertices[triangles])
        inside = np.abs(wn) > .5
        values.update(inside_samples=int(inside.sum()), winding_minimum=float(wn.min()),
                      winding_maximum=float(wn.max()),
                      maximum_sampled_volume_penetration_m=float(distance[inside].max()) if inside.any() else 0.)
    worst = int(np.argmax(np.where(inside, distance, 0))) if inside.any() else int(np.argmin(signed))
    values.update(worst_sample_world_m=points[worst].tolist(),
                  worst_sample_nearest_world_m=nearest[worst].tolist(),
                  worst_sample_body_triangle=int(near[worst][2]))
    return values


def crossing_segments(cloth_triangles, body_triangles, pairs, source_map, face):
    boundary = {tuple(sorted((int(a), int(b)))) for a, b in zip(face, np.roll(face, -1))}
    counts, events = Counter(), []
    for cloth_id, body_id in sorted(pairs):
        ct, bt = cloth_triangles[cloth_id], body_triangles[body_id]
        for direction, T, U in [('cloth edge', ct, bt), ('body edge', bt, ct)]:
            e1, e2 = U[1] - U[0], U[2] - U[0]
            for j, k in ((0, 1), (1, 2), (2, 0)):
                delta = T[k] - T[j]
                pv = np.cross(delta, e2); det = float(e1 @ pv)
                if abs(det) <= 1e-12:
                    continue
                tv = T[j] - U[0]; u = float(tv @ pv) / det; qv = np.cross(tv, e1)
                v, parameter = float(delta @ qv) / det, float(e2 @ qv) / det
                if u < -1e-7 or v < -1e-7 or u + v > 1 + 1e-7 or not -1e-7 <= parameter <= 1 + 1e-7:
                    continue
                label = direction
                mapped = None
                if direction == 'cloth edge':
                    mapped = tuple(sorted((int(source_map[cloth_id, j]), int(source_map[cloth_id, k]))))
                    label = 'material boundary edge' if mapped in boundary else 'quad diagonal'
                counts[label] += 1
                events.append({'shell_triangle': cloth_id, 'body_triangle': body_id, 'direction': direction,
                               'classification': label, 'mapped_material_edge': list(mapped) if mapped else None,
                               'intersection_world_m': (T[j] + parameter * delta).tolist()})
    return {'event_counts': dict(counts), 'events': events}


def main():
    started = time.monotonic(); out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
    result = {'status': 'RUNNING', 'process_id': os.getpid(), 'native_saves': 0, 'cloth_solves': 0,
              'scope': 'Eight selected actual RED patch phases plus exact121 collision proxy reconstruction; no repeat full contact scan.'}
    def stage(label, **data):
        result['last_stage'] = label; result['elapsed_seconds'] = time.monotonic() - started
        write(out / 'progress.json', result); print('## diagnostic', label, json.dumps(data), flush=True)
    def budget():
        assert time.monotonic() - started < 270, 'Diagnostic bounded runtime reached; preserve completed evidence'
    try:
        stage('started', process_id=os.getpid())
        candidate = Path(bpy.data.filepath); assert cap.sha(candidate) == CANDIDATE_SHA
        assert cap.sha(cap.SOURCE) == cg.SOURCE_SHA
        recipe = OWN.parent / 'build_native_dense18_v2.py'; assert cap.sha(recipe) == NATIVE_RECIPE_SHA
        deps = json.loads((OWN.parent / 'DENSE18_NATIVE_V2_DEPENDENCIES.json').read_text())
        for path, expected in deps.items(): assert cap.sha(path) == expected, path
        contacts_path = ROOT / 'attachment_review/dense18_saved_v1/contacts_actual121.jsonl'
        assert cap.sha(contacts_path) == CONTACT_ROWS_SHA
        rows = {row['frame']: row for row in map(json.loads, contacts_path.read_text().splitlines())}
        raw_file = np.load(ROOT / 'native_dense18_v2/native_samples.npz', allow_pickle=False)
        raw, faces = raw_file['positions'], raw_file['faces']
        cape = bpy.data.objects['Lord_R36_Native_Cape_Replay']
        selected_results, geometry = [], {}
        for name, (face_id, frames) in SELECTED.items():
            for frame in frames:
                budget(); bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get(); cv, ct = cap.object_world_vertices(cape, dg)
                bv, bt = cap.object_world_vertices(bpy.data.objects[name], dg)
                source_map, face_map, map_error = replay.solidify_source_map(cv, ct, raw[frame + 240], faces)
                pairs, broad = cg.bounded_crossings(cv[ct], bv[bt])
                assert pairs == {tuple(p) for p in rows[frame]['targets'][name]['pairs']}
                assert {int(face_map[a]) for a, _ in pairs} == {face_id}
                shell_ids = np.flatnonzero(face_map == face_id)
                assert len(shell_ids) == 4
                tree = BVHTree.FromPolygons(bv, bt, all_triangles=True); topo = topology(bv, bt)
                body_normals = np.cross(bv[bt[:, 1]] - bv[bt[:, 0]], bv[bt[:, 2]] - bv[bt[:, 0]])
                body_normals /= np.linalg.norm(body_normals, axis=1)[:, None]
                contact_ids = sorted({b for _, b in pairs}); normals = body_normals[contact_ids]
                angular_span = float(np.degrees(np.arccos(np.clip(normals @ normals.T, -1, 1))).max())
                corner_ids = faces[face_id]; corners = raw[frame + 240, corner_ids]
                samples = np.concatenate([sample_triangle(cv[ct[i]]) for i in shell_ids])
                record = {'target': name, 'frame': frame, 'face_id': face_id,
                          'actual_pair_count': len(pairs), 'actual_pair_ids': [list(p) for p in sorted(pairs)],
                          'body_topology': topo, 'contact_body_triangle_ids': contact_ids,
                          'contact_surface_normal_angular_span_degrees': angular_span,
                          'base_corner_clearance': distances(corners, bv, bt, tree, topo['closed_consistent_surface']),
                          'base_corner_world_positions_m': corners.tolist(),
                          'shell_patch_sampled_clearance': distances(samples, bv, bt, tree, topo['closed_consistent_surface']),
                          'sampling': {'triangle_barycentric_intervals': 32,
                                       'maximum_sample_spacing_m': float(np.linalg.norm(cv[ct[shell_ids]] - np.roll(cv[ct[shell_ids]], -1, axis=1), axis=2).max() / 32),
                                       'limit': 'Sampled penetration is a measured lower bound on the patch maximum, not an analytic maximum.'},
                          'crossing_segments': crossing_segments(cv[ct], bv[bt], pairs, source_map, corner_ids)}
                selected_results.append(record)
                key = 'sample_' + str(len(selected_results) - 1)
                geometry[key + '_cloth_original_vertex_ids'] = np.unique(ct[shell_ids])
                geometry[key + '_cloth_positions'] = cv[geometry[key + '_cloth_original_vertex_ids']]
                geometry[key + '_cloth_triangle_coordinates'] = cv[ct[shell_ids]]
                geometry[key + '_cloth_triangles_source_ids'] = ct[shell_ids]
                geometry[key + '_base_corner_positions'] = corners
                geometry[key + '_body_positions'] = bv
                geometry[key + '_body_triangles'] = bt
                write(out / 'selected_patch_diagnostics.json', selected_results)
                stage('selected RED patch measured', target=name, frame=frame,
                      corner=record['base_corner_clearance'], shell=record['shell_patch_sampled_clearance'])
        np.savez_compressed(out / 'selected_geometry.npz', **geometry)
        result['selected_geometry_sha256'] = cap.sha(out / 'selected_geometry.npz')
        result['selected_patch_diagnostics_sha256'] = cap.sha(out / 'selected_patch_diagnostics.json')
        stage('selected geometry preserved', actual_patch_phases=len(selected_results))

        # A disposable memory reconstruction follows the frozen recipe's clock
        # and copy route. No Cloth modifier exists or evaluates in this phase.
        bpy.ops.wm.open_mainfile(filepath=str(candidate))
        cape = bpy.data.objects['Lord_R36_Native_Cape_Replay']; cape.hide_viewport = True; cape.hide_set(True)
        names = list(cg.EXPECTED_SURFACE_NAMES); reference = []
        for phase in range(121):
            budget(); bpy.context.scene.frame_set(240 + phase); bpy.context.view_layer.update()
            reference.append({name: {'positions': cg.array_sha(v), 'triangles': cg.array_sha(t)}
                              for name in names for v, t in [gk.world_mesh(bpy.data.objects[name])]})
        write(out / 'actual_source121_surface_hashes.json', reference)
        stage('source121 surface reference captured')
        for ob in list(bpy.data.objects):
            if not ob.animation_data or not ob.animation_data.action: continue
            original = ob.animation_data.action; slot = ob.animation_data.action_slot; dup = original.copy()
            dup.name = 'R36 diagnostic temporary periodic ' + ob.name
            for ofc, fc in zip(cp.action_curves(original), cp.action_curves(dup)):
                values = [ofc.evaluate(240 + f) for f in range(121)]
                for modifier in list(fc.modifiers): fc.modifiers.remove(modifier)
                fc.keyframe_points.clear(); fc.keyframe_points.add(121)
                fc.keyframe_points.foreach_set('co', np.column_stack([np.arange(121), values]).ravel())
                for key in fc.keyframe_points: key.interpolation = 'LINEAR'
                fc.modifiers.new('CYCLES'); fc.update()
            ob.animation_data.action = dup
            if slot: ob.animation_data.action_slot = next(q for q in dup.slots if q.identifier == slot.identifier)
        collection = bpy.data.collections.new('R36 diagnostic copied collision'); bpy.context.scene.collection.children.link(collection)
        proxies = {}
        for name in names:
            obj = bpy.data.objects[name].copy(); obj.name = 'R36 diagnostic collider ' + name; collection.objects.link(obj)
            obj.hide_render = True; obj.hide_viewport = False; obj.hide_set(False); obj.display_type = 'WIRE'
            for modifier in list(obj.modifiers):
                if modifier.type == 'COLLISION': obj.modifiers.remove(modifier)
            obj.modifiers.new('R36 actual equipped collision', 'COLLISION')
            obj.collision.thickness_outer = .003; obj.collision.thickness_inner = .001
            obj.collision.cloth_friction = .025; obj.collision.use_culling = False
            proxies[name] = obj
        actual_proxy_rows = []
        for phase in range(121):
            budget(); bpy.context.scene.frame_set(phase); bpy.context.view_layer.update()
            row = {'native_phase': phase, 'source_phase': phase + 240, 'objects': {}}
            for name, proxy in proxies.items():
                v, t = gk.world_mesh(proxy); sv, st = gk.world_mesh(bpy.data.objects[name])
                observed = {'positions': cg.array_sha(v), 'triangles': cg.array_sha(t)}
                assert observed == reference[phase][name], ('Proxy differs from actual source phase', phase, name)
                assert np.array_equal(v, sv) and np.array_equal(t, st), ('Proxy differs from native source object', phase, name)
                row['objects'][name] = observed
            actual_proxy_rows.append(row)
            if phase % 30 == 0 or phase == 120:
                write(out / 'proxy121_progress.json', actual_proxy_rows); stage('native proxy checkpoint', phases_complete=phase + 1)
        write(out / 'actual_proxy121_surface_hashes.json', actual_proxy_rows)
        # Report actual reconstructed Collision properties, including defaults.
        properties = {}
        for name, obj in proxies.items():
            properties[name] = {'modifier_order': [(m.name, m.type) for m in obj.modifiers],
                                'collision': {p.identifier: getattr(obj.collision, p.identifier)
                                  for p in obj.collision.bl_rna.properties
                                  if p.type in {'BOOLEAN', 'INT', 'FLOAT', 'STRING', 'ENUM'} and p.identifier != 'rna_type'},
                                'matrix_world_determinant': float(obj.matrix_world.determinant())}
        write(out / 'actual_proxy_properties.json', properties)
        bpy.ops.wm.open_mainfile(filepath=str(candidate))
        assert cap.sha(candidate) == CANDIDATE_SHA and cap.sha(cap.SOURCE) == cg.SOURCE_SHA
        result.update(status='DIAGNOSTIC COMPLETE; PROXY121 EXACT', candidate_sha256=CANDIDATE_SHA,
                      source_sha256=cg.SOURCE_SHA, frozen_native_recipe_sha256=NATIVE_RECIPE_SHA,
                      proxy_phases=121, actual_targets=34, original_saved_scene_reopened_in_memory=True,
                      elapsed_seconds=time.monotonic() - started,
                      artifacts_sha256={p.name: cap.sha(p) for p in out.iterdir() if p.is_file()},
                      limits='Proxy reconstruction proves this frozen route at integer clocks, not substep fidelity. Sampled geometric penetration does not establish a continuous or maximum-depth certificate.')
        write(out / 'diagnostic.json', result); print('## diagnostic COMPLETE', json.dumps(result), flush=True)
    except BaseException as error:
        result.update(status='INCOMPLETE', failure=str(error), traceback=traceback.format_exc(),
                      elapsed_seconds=time.monotonic() - started)
        write(out / 'failure.json', result); raise


if __name__ == '__main__': main()

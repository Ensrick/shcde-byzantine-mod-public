"""Five targeted actual saved contact phases; loading is outside the90s work budget."""
import hashlib
import json
import os
import sys
import time
from pathlib import Path
import numpy as np

OWN = Path(__file__).resolve().parent
AUDIT_COMMON = OWN.parent / 'pattern_audit'
sys.path.insert(0, str(AUDIT_COMMON))
import focused
import generic
cap, cg, replay = focused.cap, focused.cg, focused.replay
MASS_ROOT = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_fold002_v1')
OUT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/fold002_audit/saved_v1')
FRAMES = (240, 270, 300, 330, 360)


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def points(a, b):
    """Actual edge/face intersection coordinates using the frozen inclusive predicate."""
    found = []
    for t, u in ((a, b), (b, a)):
        e1, e2 = u[1] - u[0], u[2] - u[0]
        for j, k in ((0, 1), (1, 2), (2, 0)):
            direction = t[k] - t[j]
            pv = np.cross(direction, e2); determinant = float(np.dot(e1, pv))
            if abs(determinant) <= 1e-12:
                continue
            inverse = 1 / determinant; tv = t[j] - u[0]
            bary_u = float(np.dot(tv, pv)) * inverse
            qv = np.cross(tv, e1); bary_v = float(np.dot(direction, qv)) * inverse
            parameter = float(np.dot(e2, qv)) * inverse
            if bary_u >= -1e-7 and bary_v >= -1e-7 and bary_u + bary_v <= 1 + 1e-7 and -1e-7 <= parameter <= 1 + 1e-7:
                position = t[j] + parameter * direction
                if not any(np.linalg.norm(position - old) < 1e-7 for old in found):
                    found.append(position)
    return [value.tolist() for value in found]


def main():
    import bpy
    import gear_kit as gk
    from mathutils.bvhtree import BVHTree
    started = time.monotonic()
    OUT.mkdir(parents=True, exist_ok=False)
    freeze = json.loads((OWN / 'FREEZE.json').read_text())
    for path, expected in freeze['files_sha256'].items():
        assert cap.sha(path) == expected, ('Frozen probe dependency changed', path)
    candidate = Path(bpy.data.filepath)
    assert candidate.resolve() == (MASS_ROOT / 'Lord_R38_Tailored_Cape_Walk.blend').resolve()
    for path, expected in freeze['inputs_sha256'].items():
        assert cap.sha(path) == expected, ('Frozen saved source/input changed', path)
    data = np.load(focused.INPUT, allow_pickle=False)
    authority = json.loads((MASS_ROOT / 'source_actor_phases.json').read_text())
    cape = bpy.data.objects['Lord_R38_Native_Cape_Replay']
    solid = cape.modifiers[-1]
    assert solid.type == 'SOLIDIFY' and abs(solid.thickness - .002) < 1e-9 and solid.offset == 0
    baked = json.loads((MASS_ROOT / 'setup.json').read_text())['colliders']
    visible = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get() and o != cape)
    assert visible == authority['visible'] and set(baked) == set(cg.EXPECTED_SURFACE_NAMES)
    rigs = sorted((o for o in bpy.data.objects if o.type == 'ARMATURE'), key=lambda o: o.name)
    scene_controls = {'Scene.use_gravity': bool(bpy.context.scene.use_gravity),
                      'render.frame_map_old': int(bpy.context.scene.render.frame_map_old),
                      'render.frame_map_new': int(bpy.context.scene.render.frame_map_new)}
    rows = []
    for frame in FRAMES:
        assert time.monotonic() - started < 90, 'Finite90s targeted work budget exceeded; retain real completed phases'
        bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
        original_flags = (solid.show_viewport, solid.show_render)
        try:
            solid.show_viewport = solid.show_render = False
            bpy.context.view_layer.update()
            mid, mid_tri = gk.world_mesh(cape)
            generic.require_exact(mid_tri, data['triangles'])
        finally:
            solid.show_viewport, solid.show_render = original_flags
            bpy.context.view_layer.update()
        cv, ct = gk.world_mesh(cape)
        assert cv.shape == (2826, 3) and ct.shape == (5648, 3)
        source_map, face_map, map_error = replay.solidify_source_map(cv, ct, mid, data['faces'])
        h = hashlib.sha256(); actual_bodies = {}
        for name in visible:
            body, tri = gk.world_mesh(bpy.data.objects[name]); actual_bodies[name] = (body, tri)
            h.update(name.encode()); h.update(body.tobytes()); h.update(tri.tobytes())
        for rig in rigs:
            h.update(rig.name.encode()); h.update(np.asarray(rig.matrix_world).tobytes())
            for bone in rig.pose.bones:
                h.update(bone.name.encode()); h.update(np.asarray(bone.matrix).tobytes())
        assert h.hexdigest() == authority['hashes'][frame - 240], ('Saved source actor changed', frame)
        row = {'frame': frame, 'actor_source_exact': True, 'scene_controls': scene_controls,
               'actual_shell_world_bounds_m': {'minimum': cv.min(axis=0).tolist(), 'maximum': cv.max(axis=0).tolist()},
               'shell_mapping_error_m': map_error,
               'vertices': len(cv), 'triangles': len(ct), 'targets': {}, 'contacts': []}
        for name, (body, body_tri) in actual_bodies.items():
            if body.shape == (0, 3) and body_tri.shape == (0, 3):
                assert name not in baked, ('Required native anatomical target empty', name)
                row['targets'][name] = {'status': 'NOT CHECKED: empty evaluated original extra surface', 'vertices': 0, 'triangles': 0,
                                       'role': 'Additional actor ID hashed for preservation; not a physical worn surface or clearance pass'}
                write(OUT / f'FRAME_{frame}_PARTIAL.json', row)
                print('## R38 extra surface explicitly unsampleable', frame, name, flush=True)
                continue
            cg.mesh_arrays(body, body_tri, name)
            pairs, broad = cg.bounded_crossings(cv[ct], body[body_tri])
            row['targets'][name] = {'status': 'ACTUALLY MEASURED', 'vertices': len(body), 'triangles': len(body_tri), 'pairs': len(pairs), 'broadphase_tested': broad,
                                   'role': 'Native baked collider' if name in baked else 'Additional visible actor surface'}
            for cloth_id, body_id in sorted(pairs):
                intersections = points(cv[ct[cloth_id]], body[body_tri[body_id]])
                assert intersections, ('Measured crossing lacks actual intersection coordinates', name, frame, cloth_id, body_id)
                row['contacts'].append({'target': name, 'cloth_triangle_id': cloth_id, 'target_triangle_id': body_id,
                                        'cloth_original_vertex_ids': source_map[cloth_id].tolist(), 'cloth_original_face_id': int(face_map[cloth_id]),
                                        'world_intersection_points_m': intersections,
                                        'actual_cloth_triangle_world_m': cv[ct[cloth_id]].tolist(),
                                        'actual_target_triangle_world_m': body[body_tri[body_id]].tolist()})
            write(OUT / f'FRAME_{frame}_PARTIAL.json', row)
            print('## R38 per-object contacts', frame, name, len(pairs),
                  [item['world_intersection_points_m'] for item in row['contacts'] if item['target'] == name][:6], flush=True)
        tree = BVHTree.FromPolygons(cv.tolist(), ct.tolist(), all_triangles=True)
        candidates = sorted({(a, b) for a, b in tree.overlap(tree) if a < b and not set(source_map[a]) & set(source_map[b])})
        self_contacts = []
        if len(candidates) < 50000:
            if candidates:
                ids = np.asarray(candidates, np.int64)
                hits = generic.paired_crossings(cv[ct[ids[:, 0]]], cv[ct[ids[:, 1]]])
                for a, b in ids[hits]:
                    intersections = points(cv[ct[a]], cv[ct[b]])
                    assert intersections
                    self_contacts.append({'cloth_triangle_a': int(a), 'cloth_triangle_b': int(b),
                                          'cloth_original_vertex_ids_a': source_map[a].tolist(), 'cloth_original_vertex_ids_b': source_map[b].tolist(),
                                          'world_intersection_points_m': intersections})
            row['self_contact'] = {'status': 'MEASURED', 'nonadjacent_bvh_pairs': len(candidates), 'pairs': self_contacts,
                                   'adjacency_exclusion': 'Triangles sharing any original fabric vertex, including their opposite sheets/rim, excluded; all other candidates tested.'}
        else:
            row['self_contact'] = {'status': 'OPEN: bounded candidate cap', 'candidate_count': len(candidates)}
        rows.append(row)
        write(OUT / f'FRAME_{frame}.json', row)
        write(OUT / 'progress.json', {'status': 'RUNNING', 'process_id': os.getpid(), 'elapsed_work_seconds': time.monotonic() - started,
                                    'completed_frames': [item['frame'] for item in rows],
                                    'body_crossings': sum(len(item['contacts']) for item in rows),
                                    'sampled_self_crossings': sum(len(item['self_contact'].get('pairs', [])) for item in rows)})
        print('## R38 contact coordinates', frame, 'body', len(row['contacts']), 'self', len(self_contacts),
              [(item['target'], item['world_intersection_points_m']) for item in row['contacts'][:8]], flush=True)
    for path, expected in freeze['inputs_sha256'].items():
        assert cap.sha(path) == expected
    result = {'status': 'FIVE ACTUAL CONTACT PHASES COMPLETE; NO OTHER CONTACT/CLOAK QUALITY VERDICT',
              'process_id': os.getpid(), 'candidate': str(candidate), 'candidate_sha256': cap.sha(candidate),
              'completed_frames': list(FRAMES), 'work_seconds': time.monotonic() - started,
              'scene_controls': scene_controls,
              'actual_five_phase_shell_bounds_m': {'minimum': np.min([row['actual_shell_world_bounds_m']['minimum'] for row in rows], axis=0).tolist(),
                                                  'maximum': np.max([row['actual_shell_world_bounds_m']['maximum'] for row in rows], axis=0).tolist()},
              'next_full_check_scope': 'Not run: all121 integers plus120 replay half phases, full actual2mm shell/body integer contacts, raw/header/scene controls and loop positions/velocities; empty extras explicit.',
              'native_colliders': baked, 'additional_visible_surfaces': sorted(set(visible) - set(baked)),
              'total_body_crossing_pairs': sum(len(row['contacts']) for row in rows),
              'total_sampled_self_crossing_pairs': sum(len(row['self_contact'].get('pairs', [])) for row in rows),
              'phase_receipts_sha256': {str(OUT / f'FRAME_{frame}.json'): cap.sha(OUT / f'FRAME_{frame}.json') for frame in FRAMES},
              'native_saves': 0, 'native_solves': 0, 'source_recaptures': 0,
              'limits': 'Five integer phases only, actual2mm shell/source actor surfaces, inclusive noncoplanar edge/face contacts. Self shared-source-vertex adjacency excluded. No continuous/half/other-phase/inside-volume/copanar or natural-drape/author acceptance certificate.'}
    write(OUT / 'RESULTS.json', result)
    print('## R38 contact probe COMPLETE', result['total_body_crossing_pairs'], result['total_sampled_self_crossing_pairs'], flush=True)


if __name__ == '__main__':
    main()

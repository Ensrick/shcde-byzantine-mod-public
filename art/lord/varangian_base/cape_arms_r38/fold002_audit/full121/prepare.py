"""Fork and freeze the prior proven saved observer; no Blender job or capture."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
COMMON = OWN.parents[1] / 'pattern_audit'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()


def replace_once(text, old, new):
    assert text.count(old) == 1, old[:120]
    return text.replace(old, new, 1)


def main():
    assert not (OWN / 'FREEZE.json').exists()
    previous = json.loads((OWN.parent / 'FREEZE.json').read_text())
    for key in ('files_sha256', 'inputs_sha256'):
        for path, expected in previous[key].items():
            assert sha(path) == expected, ('Previous frozen file changed', path)
    source = COMMON / 'focused.py'
    assert sha(source) == 'db603d763a809a368f3b9383768aeac60e7d150626b1f43f7a5dcc70cf80ea06'
    script = source.read_text()
    script = replace_once(script, 'REPO = OWN.parents[4]', 'REPO = OWN.parents[5]\nCOMMON = OWN.parents[1] / \'pattern_audit\'')
    script = replace_once(script, 'sys.path[:0] = [str(OWN),', 'sys.path[:0] = [str(COMMON), str(OWN),')
    script = replace_once(script, "pattern_v5_native_v2')", "pattern_fold002_v1')")
    script = replace_once(script, "< 270, 'Finite270s internal audit bound reached; preserve partial evidence'", "< 1200, 'Finite1200s internal audit bound reached; preserve partial evidence'")
    script = replace_once(script, "'static_preservation': 'SEPARATE FULL TYPED AUDIT REQUIRED',", "'static_preservation': 'SEPARATE CERTIFIED ARM-V2 FULL TYPED RECEIPT; NOT RE-RUN HERE',")
    script = replace_once(script, "args.out.mkdir(parents=True, exist_ok=False)", "assert args.self_contact, 'This frozen invocation requires the five key self phases'\n    args.out.mkdir(parents=True, exist_ok=False)")
    script = replace_once(script, "assert all(cap.sha(OWN / name) == expected for name, expected in freeze['scripts_sha256'].items())", "assert all(cap.sha(path) == expected for path, expected in freeze['files_sha256'].items())\n        assert all(cap.sha(path) == expected for path, expected in freeze['inputs_sha256'].items())")
    script = replace_once(script, "assert Path(build['source']).resolve() == SOURCE.resolve() and Path(build['candidate']).resolve() == candidate.resolve()", "assert Path(build['source']).resolve() == SOURCE.resolve() and Path(build['candidate']).resolve() == candidate.resolve()\n        assert build['native_steps'] == 481 and build['selected'] == [360, 480]\n        scene_controls = {'Scene.use_gravity': bool(bpy.context.scene.use_gravity), 'render.frame_map_old': int(bpy.context.scene.render.frame_map_old), 'render.frame_map_new': int(bpy.context.scene.render.frame_map_new)}")
    script = replace_once(script, "assert len(rigs) == 4", "assert len(rigs) == 4\n        checkpoint('raw/header/fixed topology/UV/saved keys and original8 authority validated', native_samples=len(raw), selected=selected)")
    script = replace_once(script, "actor.append({'frame': frame, 'sha256': h.hexdigest()})", "actor.append({'frame': frame, 'sha256': h.hexdigest()})\n            if (frame - 240) % 20 == 0 or frame == 360:\n                write(args.out / 'actor_actual121_PARTIAL.json', actor)\n                checkpoint('source actor progress', completed_integer_phases=len(actor))")
    script = replace_once(script, "all_targets = list(baked) + extras\n        totals = {name: {'integer_phases': 0, 'contact_pairs': 0, 'maximum_pairs': 0} for name in all_targets}\n        self_rows = []", "all_targets = list(baked) + extras\n        empty_ids = {'Male_Peasant_Feet', 'Varangian_Armour_Torso'}\n        assert set(extras) == {'CC0_Eyebrows', 'CC0_Eyes', 'Ground', 'Lord_Helmet_Lips_Jan_27', 'Lord_Mace'} | empty_ids\n        totals = {name: {'integer_phases': 0, 'empty_integer_phases': 0, 'contact_pairs': 0, 'maximum_pairs': 0} for name in all_targets}\n        self_rows = []; bounds = []")
    script = replace_once(script, "'midpoint_pair_error_m': mapping_error, 'targets': {}}", "'midpoint_pair_error_m': mapping_error, 'targets': {}, 'contacts': [],\n                       'actual_shell_world_bounds_m': {'minimum': vertices.min(axis=0).tolist(), 'maximum': vertices.max(axis=0).tolist()}}\n                bounds.append(row['actual_shell_world_bounds_m'])")
    script = replace_once(script, "body, body_triangles = gk.world_mesh(bpy.data.objects[name]); cg.mesh_arrays(body, body_triangles, name)", "body, body_triangles = gk.world_mesh(bpy.data.objects[name])\n                    if body.shape == (0, 3) and body_triangles.shape == (0, 3):\n                        assert name in empty_ids and name not in baked, ('Required physical target empty', frame, name)\n                        row['targets'][name] = {'status': 'NOT CHECKED: empty evaluated original extra surface', 'vertices': 0, 'triangles': 0, 'scope': 'Actor ID preserved; not a physical surface or clearance pass'}\n                        totals[name]['empty_integer_phases'] += 1\n                        write(args.out / f'FRAME_{frame}_PARTIAL.json', row)\n                        continue\n                    assert name not in empty_ids, ('Originally empty donor became nonempty', frame, name)\n                    cg.mesh_arrays(body, body_triangles, name)")
    script = replace_once(script, "row['targets'][name] = {'contact_pairs': len(pairs),", "row['targets'][name] = {'status': 'ACTUALLY MEASURED', 'contact_pairs': len(pairs),")
    script = replace_once(script, "totals[name]['maximum_pairs'] = max(totals[name]['maximum_pairs'], len(pairs))", "totals[name]['maximum_pairs'] = max(totals[name]['maximum_pairs'], len(pairs))\n                    for cloth_id, body_id in sorted(pairs):\n                        intersections = points(vertices[triangles[cloth_id]], body[body_triangles[body_id]])\n                        assert intersections, ('Crossing lacks actual coordinates', frame, name, cloth_id, body_id)\n                        row['contacts'].append({'target': name, 'cloth_triangle_id': cloth_id, 'target_triangle_id': body_id, 'cloth_original_vertex_ids': source_map[cloth_id].tolist(), 'cloth_original_face_id': int(face_map[cloth_id]), 'world_intersection_points_m': intersections})\n                    write(args.out / f'FRAME_{frame}_PARTIAL.json', row)\n                    if pairs:\n                        print('## R38 actual contact', frame, name, len(pairs), [item['world_intersection_points_m'] for item in row['contacts'] if item['target'] == name][:6], flush=True)")
    script = replace_once(script, "stream.write(json.dumps(row, allow_nan=False) + '\\n'); stream.flush()", "assert len(row['targets']) == 41 and sum(target['status'] == 'ACTUALLY MEASURED' for target in row['targets'].values()) == 39\n                write(args.out / f'FRAME_{frame}.json', row)\n                stream.write(json.dumps(row, allow_nan=False) + '\\n'); stream.flush()")
    script = replace_once(script, "'crossing_pairs': ids[hits].tolist(), 'count': int(hits.sum())})", "'crossing_pairs': ids[hits].tolist(), 'count': int(hits.sum()), 'actual_intersections': [{'triangles': [int(a), int(b)], 'world_intersection_points_m': points(vertices[triangles[a]], vertices[triangles[b]])} for a, b in ids[hits]]})")
    script = replace_once(script, "bpy.context.scene.frame_set(240); bpy.context.view_layer.update()\n        assert cap.sha(candidate)", "assert all(totals[name]['integer_phases'] == 121 for name in set(all_targets) - empty_ids)\n        assert all(totals[name]['empty_integer_phases'] == 121 and totals[name]['integer_phases'] == 0 for name in empty_ids)\n        assert len(bounds) == 121\n        bpy.context.scene.frame_set(240); bpy.context.view_layer.update()\n        assert all(cap.sha(path) == expected for key in ('files_sha256', 'inputs_sha256') for path, expected in freeze[key].items())\n        assert cap.sha(candidate)")
    script = replace_once(script, "status='ACTOR/REPLAY/BINDING PASS; BAKED CONTACT ' + ('PASS' if not any(totals[name]['contact_pairs'] for name in baked) else 'REJECT') + '; FULL STATIC SEPARATE; LOOP/AUTHOR OPEN'", "status='ACTOR/REPLAY/BINDING PASS; ALL39 ACTUAL INTEGER SHELL CONTACT ' + ('NO MEASURED CROSSINGS' if not any(totals[name]['contact_pairs'] for name in set(all_targets) - empty_ids) else 'CROSSINGS MEASURED') + '; FULL STATIC SEPARATE; LOOP/AUTHOR OPEN'")
    script = replace_once(script, "native_selected=selected, native_steps=len(raw), loop_max_m=", "scene_controls=scene_controls, actual_all121_shell_bounds_m={'minimum': np.min([bound['minimum'] for bound in bounds], axis=0).tolist(), 'maximum': np.max([bound['maximum'] for bound in bounds], axis=0).tolist()},\n                      empty_physical_ids_not_checked=sorted(empty_ids),\n                      endpoint_velocity_disagreement_m_per_frame=float(np.linalg.norm((review[1]-review[0]) - (review[-1]-review[-2]), axis=1).max()),\n                      native_selected=selected, native_steps=len(raw), loop_max_m=")
    # Keep the exact previously verified intersection-coordinate function.
    probe = (OWN.parent / 'probe.py').read_text()
    start, stop = probe.index('def points('), probe.index('\n\ndef main():')
    script = replace_once(script, '\n\ndef main():', '\n\n' + probe[start:stop] + '\n\ndef main():')
    ast.parse(script)
    with (OWN / 'audit.py').open('x', encoding='utf-8', newline='\n') as output:
        output.write(script)
    files = dict(previous['files_sha256'])
    files[str(OWN.parent / 'FREEZE.json')] = sha(OWN.parent / 'FREEZE.json')
    files.update({str(path): sha(path) for path in OWN.glob('*.py')})
    proof = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/full_static_audit/saved_v1/STATIC_AUDIT.json')
    assert sha(proof) == '38f712d2b93c365e94b601d29d1192ff2d9cc4a12a0e80ca07521c20ca2e6dc1'
    inputs = dict(previous['inputs_sha256']); inputs[str(proof)] = sha(proof)
    freeze = {'status': 'FOLD002 FULL121 OBSERVER FROZEN BEFORE DISPATCH', 'files_sha256': files, 'inputs_sha256': inputs,
              'frames': list(range(240, 361)), 'replay_half_phases': 120, 'self_phases': [240, 270, 300, 330, 360],
              'required_nonempty_native_surfaces': 34, 'additional_nonempty_surfaces': 5, 'explicit_empty_extra_ids': ['Male_Peasant_Feet', 'Varangian_Armour_Torso'],
              'native_saves': 0, 'native_solves': 0, 'source_recaptures': 0, 'outer_startup_plus_work_bound_seconds': 1500, 'internal_work_bound_seconds': 1200,
              'full_typed_scope': 'Original source ArmV2 certified separately; no new full typed job here',
              'scope': 'All121 integer full2mm both-sheet/rim body contacts; all241 raw replay/fixed topology; UV/key/pin preflight; five self-contact phases only; continuous and visual quality open'}
    with (OWN / 'FREEZE.json').open('x', encoding='utf-8', newline='\n') as output:
        output.write(json.dumps(freeze, indent=2) + '\n')
    print(json.dumps({'status': freeze['status'], 'audit_sha256': sha(OWN / 'audit.py'), 'freeze_sha256': sha(OWN / 'FREEZE.json')}, indent=2))


if __name__ == '__main__':
    main()

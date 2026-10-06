"""Fresh-open geometry/pose preservation and original Hospitaller ink support."""
import ast
import hashlib
import json
import sys
from pathlib import Path
import bpy

here = Path(__file__).resolve().parent
cfg = json.loads((here / 'settings.json').read_text())
source, candidate, report = map(Path, sys.argv[sys.argv.index('--') + 1:][:3])
receipt = json.loads((candidate.parent / 'build_receipt.json').read_text())
helper = here.parent / 'mounted_barding_r9' / 'verify.py'
parsed = ast.parse(helper.read_text())
definitions = [n for n in parsed.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
exec(compile(ast.Module(body=definitions, type_ignores=[]), str(helper), 'exec'), globals())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def snapshot(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    # Newly hidden rider checkpoints otherwise report unevaluated local transforms.
    # Evaluate both versions' named source objects without enabling them in renders.
    for obj in bpy.context.scene.objects:
        if not obj.hide_render or obj.name in cfg['copies']:
            obj.hide_viewport = False
            obj.hide_set(False)
    bpy.context.view_layer.update()
    hashes, world, rigs, visible = {}, {}, {}, {}
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':
            hashes[obj.name] = hashlib.sha256(json.dumps((vertices(obj), faces(obj))).encode()).hexdigest()
            world[obj.name] = np.array(obj.matrix_world)
            if not obj.hide_render:
                visible[obj.name] = evaluated(obj)
        elif obj.type == 'ARMATURE':
            rigs[obj.name] = {b.name: [np.array(b.matrix), np.array(b.bone.matrix_local), np.array(b.scale)]
                              for b in obj.pose.bones}
    return hashes, world, rigs, visible

old, old_world, old_rigs, old_visible = snapshot(source)
old_parts = {name: (vertices(bpy.data.objects[name]), faces(bpy.data.objects[name])) for name in cfg['copies']}
new, new_world, new_rigs, new_visible = snapshot(candidate)
assert all(new[n] == value for n, value in old.items())
world_delta = max(float(abs(matrix - new_world[n]).max()) for n, matrix in old_world.items())
rig_delta = max(float(abs(a - b).max()) for n, bones in old_rigs.items()
                for name, values in bones.items() for a, b in zip(values, new_rigs[n][name]))
if world_delta >= 1e-6 or rig_delta != 0:
    diagnostics = {
        'source_world_delta_m': world_delta, 'rig_delta': rig_delta,
        'objects': sorted([(n, float(abs(matrix - new_world[n]).max())) for n, matrix in old_world.items()], key=lambda p: -p[1])[:12],
        'bones': sorted([(n, name, max(float(abs(a - b).max()) for a, b in zip(values, new_rigs[n][name])))
                         for n, bones in old_rigs.items() for name, values in bones.items()], key=lambda p: -p[2])[:12],
    }
    (candidate.parent / 'failed_preservation.json').write_text(json.dumps(diagnostics, indent=2))
    print('PRESERVATION FAILURE', json.dumps(diagnostics), flush=True)
assert world_delta < 1e-6 and rig_delta == 0
protected = {n: data for n, data in old_visible.items() if n not in cfg['copies']}
assert set(new_visible) == set(protected) | set(cfg['copies'].values())
assert all(len(points) == len(new_visible[n][0]) and triangles == new_visible[n][1]
           for n, (points, triangles) in protected.items())
protected_drift = max(max((a - b).length for a, b in zip(points, new_visible[n][0]))
                      for n, (points, triangles) in protected.items())
assert protected_drift == 0
parts = {}
for old_name, new_name in cfg['copies'].items():
    obj = bpy.data.objects[new_name]
    original_vertices, original_faces = old_parts[old_name]
    current = faces(obj)
    assert vertices(obj) == original_vertices
    assert current['faces'] == original_faces['faces']
    uv_error = 0
    for layer, data in original_faces['uv'].items():
        actual = current['uv'][layer]
        assert len(actual) == len(data)
        if layer == 'Emblem UV' and old_name not in {'Crusader R5 | plain head cloth hood'}:
            expected = [p if p == [-2.0, -2.0] else [.5 + (v - .5) * receipt['emblem_uv_ratio'] for v in p] for p in data]
            uv_error = max(uv_error, max(abs(a - b) for p, q in zip(actual, expected) for a, b in zip(p, q)))
            assert uv_error < 1e-6
        else:
            assert actual == data
    old_points, old_triangles = old_visible[old_name]
    points, triangles = new_visible[new_name]
    assert len(points) == len(old_points) and triangles == old_triangles
    delta = max((a - b).length for a, b in zip(points, old_points))
    assert delta == 0
    parts[new_name] = {'points': len(obj.data.vertices), 'coordinates_weights_topology_exact': True,
                       'evaluated_geometry_delta_m': delta, 'allowed_emblem_uv_target_error': uv_error,
                       'other_uvs_exact': True}
materials = {material for name in cfg['copies'].values() for material in bpy.data.objects[name].data.materials if material}
mask_materials = [m for m in materials if m.get('r11_team_mask_node')]
assert len(mask_materials) == 6
assert all(m['r11_team_mask_node'] in m.node_tree.nodes for m in mask_materials)
kit = combined(['Naminoff_Gear_01', 'Crusader R6 | layered saddle underside', 'Crusader R9 | quarter-turned stirrup irons'])
previous = json.loads((here.parent / 'mounted_barding_r10' / 'settings.json').read_text())
prints = {}
for panel in previous['panels']:
    name = cfg['copies'][panel['candidate']]
    spec = dict(panel, center_z_m=previous['center_z_m'], emblem_size_m=.36 / receipt['glyph_span_uv'])
    prints[name] = emblem_probe(bpy.data.objects[name], spec, kit)
passed = all(m['missing_surface_samples'] == 0 and m['kit_occluded_samples'] == 0
             and m['maximum_projection_error_m'] < 1e-6 for sides in prints.values() for m in sides.values())
result = {'state': 'PROPOSED', 'source_sha256': sha(source), 'candidate_sha256': sha(candidate),
          'source_meshes_exact': len(old), 'source_world_delta_m': world_delta, 'rig_delta': rig_delta,
          'unrelated_visible_objects': len(protected), 'unrelated_evaluated_drift_m': protected_drift,
          'parts': parts, 'team_mask_materials': len(mask_materials), 'visible_cross_width_m': .36,
          'native_rgb': receipt['native_rgb'], 'neutral_base_srgb': receipt['neutral_base_srgb'],
          'emblem_samples': prints, 'sampled_print_checks_pass': passed,
          'limitations': 'Static geometry, pose and sampled ink support only; native tint checked separately on paired Cycles images; full contacts/motion not requalified'}
report.write_text(json.dumps(result, indent=2))
print(json.dumps(result), flush=True)
assert passed, 'Saved failed print probe; restoring the appearance must retain supported glyphs'

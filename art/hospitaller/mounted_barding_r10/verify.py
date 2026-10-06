"""Fresh-open R9 preservation and independent equal-print support checks."""
import ast
import hashlib
import json
import sys
from pathlib import Path
import bpy

here = Path(__file__).resolve().parent
cfg = json.loads((here / 'settings.json').read_text())
source, candidate, report = map(Path, sys.argv[sys.argv.index('--') + 1:][:3])
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

# Reuse the R9 measured surface probe without executing its iron-edit entry point.
helper = here.parent / 'mounted_barding_r9' / 'verify.py'
parsed = ast.parse(helper.read_text())
definitions = [n for n in parsed.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
exec(compile(ast.Module(body=definitions, type_ignores=[]), str(helper), 'exec'), globals())

old, old_world, old_rigs, old_visible = snapshot(source)
old_panels = {p['source']: (vertices(bpy.data.objects[p['source']]), faces(bpy.data.objects[p['source']])) for p in cfg['panels']}
kit_names = ['Naminoff_Gear_01', 'Crusader R6 | layered saddle underside', 'Crusader R9 | quarter-turned stirrup irons']
baseline_cfg = json.loads((here.parent / 'mounted_barding_r9' / 'settings.json').read_text())
kit = combined(kit_names)
baseline_prints = {p['source']: emblem_probe(bpy.data.objects[p['source']], previous, kit)
                   for p, previous in zip(cfg['panels'], baseline_cfg['panels'])}

new, new_world, new_rigs, new_visible = snapshot(candidate)
assert all(new[n] == value for n, value in old.items())
world_delta = max(float(abs(matrix - new_world[n]).max()) for n, matrix in old_world.items())
rig_delta = max(float(abs(a - b).max()) for n, bones in old_rigs.items()
                for name, values in bones.items() for a, b in zip(values, new_rigs[n][name]))
assert world_delta < 1e-6 and rig_delta == 0
replaced = {p['source'] for p in cfg['panels']}
protected = {n: data for n, data in old_visible.items() if n not in replaced}
assert set(new_visible) == set(protected) | {p['candidate'] for p in cfg['panels']}
assert all(len(points) == len(new_visible[n][0]) and triangles == new_visible[n][1]
           for n, (points, triangles) in protected.items())
drift = max(max((a - b).length for a, b in zip(points, new_visible[n][0]))
            for n, (points, triangles) in protected.items())
assert drift == 0

panels = {}
glyph_extents = []
specs = []
for panel in cfg['panels']:
    obj = bpy.data.objects[panel['candidate']]
    previous_vertices, previous_faces = old_panels[panel['source']]
    current = faces(obj)
    assert vertices(obj) == previous_vertices
    assert current['faces'] == previous_faces['faces'] and current['materials'] == previous_faces['materials']
    assert current['uv']['Fabric UV'] == previous_faces['uv']['Fabric UV']
    assert len(old_visible[panel['source']][0]) == len(new_visible[panel['candidate']][0])
    assert old_visible[panel['source']][1] == new_visible[panel['candidate']][1]
    delta = max((a - b).length for a, b in zip(old_visible[panel['source']][0], new_visible[panel['candidate']][0]))
    assert delta == 0
    image = next(n.image for material in obj.data.materials for n in material.node_tree.nodes
                 if n.type == 'TEX_IMAGE' and n.image)
    pixels = np.array(image.pixels[:], np.float32).reshape(image.size[1], image.size[0], 4)
    ys, xs = np.where(pixels[:, :, :3].max(2) > .5)
    assert len(xs)
    span = [(int(xs.max()) - int(xs.min()) + 1) / image.size[0],
            (int(ys.max()) - int(ys.min()) + 1) / image.size[1]]
    map_size = cfg['glyph_max_extent_m'] / max(span)
    extent = [s * map_size for s in span]
    assert abs(max(extent) - cfg['glyph_max_extent_m']) < 1e-9
    assert max(extent) > max(p['emblem_size_m'] * max(span) for p in baseline_cfg['panels'])
    specs.append(dict(panel, center_z_m=cfg['center_z_m'], emblem_size_m=map_size))
    glyph_extents.append(extent)
    panels[panel['candidate']] = {'control_geometry_weights_groups_exact': True, 'fabric_uv_exact': True,
                                  'evaluated_geometry_delta_m': delta,
                                  'map_axes_m': [map_size] * 2, 'glyph_extent_yz_m': extent}
assert glyph_extents[0] == glyph_extents[1]

kit = combined(kit_names)
prints = {p['candidate']: emblem_probe(bpy.data.objects[p['candidate']], p, kit) for p in specs}
result = {'state': 'PROPOSED', 'source_sha256': sha(source), 'candidate_sha256': sha(candidate),
          'source_meshes_exact': len(old), 'source_world_delta_m': world_delta, 'rig_delta': rig_delta,
          'unrelated_visible_objects': len(protected), 'unrelated_evaluated_drift_m': drift,
          'front_rear_glyph_extent_exact': True, 'panels': panels,
          'baseline_emblem_samples': baseline_prints, 'candidate_emblem_samples': prints,
          'limitations': 'Static sampled support, occlusion and projected extent only; no new motion or boot-fit certification'}
passed = all(m['missing_surface_samples'] == 0 and m['kit_occluded_samples'] == 0
             and m['maximum_projection_error_m'] < 1e-6 for sides in prints.values() for m in sides.values())
result['sampled_print_checks_pass'] = passed
report.write_text(json.dumps(result, indent=2))
print(json.dumps(result), flush=True)
assert passed, 'Saved failed probe; enlarge/remap must still preserve glyph support and saddle clearance'

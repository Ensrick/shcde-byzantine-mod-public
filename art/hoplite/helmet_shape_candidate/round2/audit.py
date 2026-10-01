"""Reopen and verify the changed crown and preserved approved appearance."""
import json
import sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import sha, skull_fit, crown_skin_pairs
import beard_variant
import b1_common as b1
import render_sprites as rs
import profile as crown

HERE = Path(__file__).resolve().parent
manifest = json.loads((HERE/'manifest.json').read_text())
assert sha(Path(bpy.data.filepath)) == manifest['candidate_sha256']
assert sha(Path(manifest['source'])) == manifest['source_sha256']
obj = bpy.data.objects[crown.OBJECT]
protected = [o for o in bpy.data.objects if o != obj]
assert beard_variant.protected_digest(protected) == manifest['helmet_shape']['protected_other_objects_sha256']
fit = skull_fit(obj, manifest['helmet_shape']['recipe'])
assert abs(fit['ellipse_profile_margin_mm_min']-manifest['helmet_shape']['skull_fit']['ellipse_profile_margin_mm_min']) < .001
ctx = b1.Ctx()
checks = []
for action in ('Hoplite_Run_Phases', 'Hoplite_Run_X'):
    poses, _, _ = rs.load_block({'blocks': {'clip': {'source': 'run_candidate/round2/run.json', 'action': action}}}, 'clip')
    for phase, pose in poses.items():
        b1.apply_pose(ctx, pose)
        pairs = b1.ac.overlap_pairs(obj, bpy.data.objects[beard_variant.OBJECT])
        surface_pairs = crown_skin_pairs(obj, return_pairs=True)
        visible_pairs = crown_skin_pairs(obj, full=False, return_pairs=True)
        new_pairs = [p for p in surface_pairs if p not in manifest['helmet_shape']['baseline_crown_skin_pairs']]
        new_visible = [p for p in visible_pairs if p not in manifest['helmet_shape']['baseline_visible_crown_skin_pairs']]
        assert pairs == 0
        assert not new_pairs and not new_visible
        checks.append({'action': action, 'phase': phase, 'beard_helmet_pairs': pairs,
                       'crown_skin_pairs': len(surface_pairs), 'visible_crown_skin_pairs': len(visible_pairs),
                       'new_crown_skin_pairs': len(new_pairs), 'new_visible_crown_skin_pairs': len(new_visible)})
assert len(checks) == 32
with bpy.data.libraries.load(manifest['source'], link=False) as (available, loaded):
    assert crown.OBJECT in available.objects
    loaded.objects = [crown.OBJECT]
source_helmet = loaded.objects[0]
assert source_helmet and source_helmet.type == 'MESH'
selected = set(manifest['helmet_shape']['recipe']['selected_vertices'])
protected_indices = set(range(len(obj.data.vertices)))-selected
assert len(selected) == 353 and len(protected_indices) == 453
assert len(obj.data.vertices) == len(source_helmet.data.vertices)
assert all(obj.data.vertices[i].co == source_helmet.data.vertices[i].co for i in protected_indices)
assert [(list(p.vertices),p.material_index) for p in obj.data.polygons] == [(list(p.vertices),p.material_index) for p in source_helmet.data.polygons]
assert [[list(l.uv) for l in layer.data] for layer in obj.data.uv_layers] == [[list(l.uv) for l in layer.data] for layer in source_helmet.data.uv_layers]
assert obj.matrix_basis == source_helmet.matrix_basis
assert obj.parent_type == source_helmet.parent_type and obj.parent_bone == source_helmet.parent_bone
report = {'candidate_sha256': manifest['candidate_sha256'], 'reopened': True,
          'other_objects_mesh_pose_material_bindings_preserved': True,
          'skull_fit': fit, 'run_checks': checks, 'status': 'helmet appearance awaits author verdict'}
report['surface_coverage'] = manifest['helmet_shape']['surface_coverage']
report['source_helmet_comparison'] = {'protected_vertex_positions_identical': len(protected_indices),
                                    'topology_uvs_material_indices_basis_and_bone_parent_identical': True}
recipe = manifest['helmet_shape']['recipe']
rings = [recipe['base_ring']]+recipe['rings_after']
for axis in ('rx','ry'):
    slopes = [(b[axis]-a[axis])/(b['z']-a['z']) for a,b in zip(rings,rings[1:])]
    assert all(b<a for a,b in zip(slopes,slopes[1:])), (axis, slopes)
report['convex_profile'] = {'successive_radius_slopes_strictly_decrease': True,
                            'equation': recipe['profile_equation']}
(HERE/'audit.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('## audit crown fit', round(fit['ellipse_profile_margin_mm_min'], 2), 'mm;', len(checks), 'run samples', flush=True)

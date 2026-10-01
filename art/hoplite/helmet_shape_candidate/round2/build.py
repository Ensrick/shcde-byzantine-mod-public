"""Isolated slender/conical crown on the approved black-bearded appearance."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent.parent/'gear'), str(HERE.parent.parent/'actions'), str(HERE.parent.parent/'sprites')]
import profile as crown
import beard_variant
import b1_common as b1
import b2_common as b2
import b3_common
import render_sprites as rs


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def skull_fit(obj, recipe):
    head = bpy.data.objects['CC0_Head_Only']
    masks = [(m, m.show_viewport) for m in head.modifiers if m.type == 'MASK']
    assert all(m.type in ('ARMATURE', 'MASK') for m in head.modifiers)
    for mod, _ in masks:
        mod.show_viewport = False
    bpy.context.view_layer.update()
    evaluated = head.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    assert len(mesh.vertices) == len(head.data.vertices)
    inverse = obj.matrix_world.inverted()
    points = [inverse @ (head.matrix_world @ v.co) for v in mesh.vertices]
    evaluated.to_mesh_clear()
    for mod, flag in masks:
        mod.show_viewport = flag
    bpy.context.view_layer.update()
    rings = [recipe['base_ring']] + recipe['rings_after']
    selected = [p for p in points if p.z >= crown.BASE_Z]
    assert len(selected) > 20, 'Skull crown selection is empty or implausibly small'
    margins = []
    for point in selected:
        assert point.z < rings[-1]['z'], 'Skull above crown tip'
        lower, upper = next((a, b) for a, b in zip(rings, rings[1:]) if a['z'] <= point.z <= b['z'])
        t = (point.z-lower['z'])/(upper['z']-lower['z'])
        rx, ry, cy = [(1-t)*lower[k]+t*upper[k] for k in ('rx', 'ry', 'cy')]
        normalized = ((point.x/rx)**2+((point.y-cy)/ry)**2)**.5
        margins.append(min(rx, ry)*(1-normalized)*1000)
    assert min(margins) > 2, min(margins)
    return {'full_skull_vertices_above_brow_tested': len(selected),
            'ellipse_profile_margin_mm_min': min(margins),
            'coverage': 'Complete source head with render-mask culling temporarily disabled; crown-local radial containment against interpolated ellipse rings. This is a sampled profile margin, not exact surface distance.'}


def crown_skin_pairs(obj, full=True, return_pairs=False):
    """Actual crown triangles against full source skin; independent of ellipse fit."""
    head = bpy.data.objects['CC0_Head_Only']
    masks = [(m, m.show_viewport) for m in head.modifiers if m.type == 'MASK']
    if full:
        for mod, _ in masks:
            mod.show_viewport = False
    bpy.context.view_layer.update()
    hp, ht = b1.gk.world_mesh(obj)
    sp, st = b1.gk.world_mesh(head)
    for mod, flag in masks:
        mod.show_viewport = flag
    bpy.context.view_layer.update()
    inverse = obj.matrix_world.inverted()
    local_z = [(inverse @ Vector(point)).z for point in hp]
    cap = [list(tri) for tri in ht if min(local_z[i] for i in tri) >= crown.BASE_Z-.00002
           and max(local_z[i] for i in tri) > crown.BASE_Z+.00002]
    assert len(cap) > 500 and len(st) > 100
    pairs = sorted(BVHTree.FromPolygons(hp.tolist(), cap, all_triangles=True).overlap(
                   BVHTree.FromPolygons(sp.tolist(), st.tolist(), all_triangles=True)))
    return [list(pair) for pair in pairs] if return_pairs else len(pairs)


def main():
    source = HERE.parent.parent/'beard_candidate/hoplite_black_beard_r1.blend'
    old_manifest = json.loads((source.parent/'manifest.json').read_text())
    assert Path(bpy.data.filepath).resolve() == source.resolve()
    assert sha(source) == old_manifest['candidate_sha256']
    obj = bpy.data.objects[crown.OBJECT]
    protected = [o for o in bpy.data.objects if o != obj]
    digest = beard_variant.protected_digest(protected)
    uvs = [[list(loop.uv) for loop in layer.data] for layer in obj.data.uv_layers]
    polygons = [(list(p.vertices), p.material_index) for p in obj.data.polygons]
    baseline_pairs = crown_skin_pairs(obj, return_pairs=True)
    baseline_visible = crown_skin_pairs(obj, full=False, return_pairs=True)
    recipe = crown.apply()
    fit = skull_fit(obj, recipe)
    assert all(p in baseline_pairs for p in crown_skin_pairs(obj, return_pairs=True)), 'New crown/skull surface intersections'
    assert all(p in baseline_visible for p in crown_skin_pairs(obj, full=False, return_pairs=True))
    assert uvs == [[list(loop.uv) for loop in layer.data] for layer in obj.data.uv_layers]
    assert polygons == [(list(p.vertices), p.material_index) for p in obj.data.polygons]
    assert digest == beard_variant.protected_digest(protected)
    ctx = b1.Ctx()
    original_pose = b1.capture(ctx.rig)
    checks = []
    for action in ('Hoplite_Run_Phases', 'Hoplite_Run_X'):
        poses, _, _ = rs.load_block({'blocks': {'clip': {'source': 'run_candidate/round2/run.json', 'action': action}}}, 'clip')
        for phase, pose in poses.items():
            b1.apply_pose(ctx, pose)
            count = b1.ac.overlap_pairs(obj, bpy.data.objects[beard_variant.OBJECT])
            surface_pairs = crown_skin_pairs(obj, return_pairs=True)
            visible_pairs = crown_skin_pairs(obj, full=False, return_pairs=True)
            new_pairs = [p for p in surface_pairs if p not in baseline_pairs]
            new_visible = [p for p in visible_pairs if p not in baseline_visible]
            assert count == 0
            assert not new_pairs and not new_visible, (action, phase, new_pairs, new_visible)
            checks.append({'action': action, 'phase': phase, 'beard_helmet_pairs': count,
                           'crown_skin_pairs': len(surface_pairs), 'visible_crown_skin_pairs': len(visible_pairs),
                           'new_crown_skin_pairs': len(new_pairs), 'new_visible_crown_skin_pairs': len(new_visible)})
    assert len(checks) == 32
    b1.apply_pose(ctx, original_pose)
    assert digest == beard_variant.protected_digest(protected)
    output = HERE/'hoplite_convex_fitted_r2.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    manifest = {'object': beard_variant.OBJECT, 'variant': 'black_beard',
                'candidate': str(output), 'candidate_sha256': sha(output),
                'source': str(source), 'source_sha256': sha(source),
                'beard_provenance': old_manifest,
                'helmet_shape': {'recipe': recipe, 'skull_fit': fit, 'run_checks': checks,
                                 'baseline_crown_skin_pairs': baseline_pairs,
                                 'baseline_visible_crown_skin_pairs': baseline_visible,
                                 'surface_coverage': 'Actual triangle overlap against full and normally masked source head. Original six lower-boundary contacts removed; zero candidate head/crown pairs in the tested poses. No skin or masks changed.',
                                 'protected_other_objects_sha256': digest,
                                 'builder_sha256': sha(Path(__file__)), 'profile_sha256': sha(HERE/'profile.py')},
                'status': 'convex closer-fitting crown round 2; approved beard retained; helmet verdict pending'}
    (HERE/'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print('## crown', len(recipe['selected_vertices']), 'vertices; skull margin', round(fit['ellipse_profile_margin_mm_min'], 2), 'mm;', len(checks), 'beard fit samples', flush=True)


if __name__ == '__main__':
    main()

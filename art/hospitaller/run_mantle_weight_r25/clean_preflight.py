"""Try a preserved noncollapsed mantle chart; refuse an invalid pre-bake mesh."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import dump, fit, frame, sha
sys.path.insert(0, str(HERE.parent / 'alert_mantle_run_head_r23'))
from collision_input import fit_seed


def surface(obj):
    obj.data.calc_loop_triangles()
    points = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    faces = [tuple(triangle.vertices) for triangle in obj.data.loop_triangles]
    crossed = [(a, b) for a, b in fit.crossings(points, faces, points, faces)
               if a < b and not set(faces[a]).intersection(faces[b])]
    lengths = [(points[edge.vertices[0]] - points[edge.vertices[1]]).length for edge in obj.data.edges]
    areas = [(points[b] - points[a]).cross(points[c] - points[a]).length * .5 for a, b, c in faces]
    return dict(vertices=len(points), faces=len(faces), minimum_edge=min(lengths),
                zero_edges=sum(value < 1e-7 for value in lengths),
                minimum_triangle_area=min(areas), degenerate_triangles=sum(value < 1e-9 for value in areas),
                disjoint_self_crossings=len(crossed), crossing_pairs=crossed)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert sha(args.stage) in (
        '8d4875719bd726c8647e0e377fd0ae0d7878a2903f3ed024e7b35531b2342d16',
        'ccd95e773012581029e004d373f601ddd2ab3d756d4f11952e372abaade4b83a')
    receipt = json.loads(args.stage.with_name('bake.json').read_text())
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.stage), load_ui=False, use_scripts=False)
    frame(1)
    target = bpy.data.objects['R23 | native mantle']
    source = bpy.data.objects['R12 | native mantle']
    assert len(source.data.vertices) == len(target.data.vertices) == 1425
    assert [list(face.vertices) for face in source.data.polygons] == [list(face.vertices) for face in target.data.polygons]
    cloth = next(mod for mod in target.modifiers if mod.type == 'CLOTH')
    cloth.show_viewport = cloth.show_render = False
    original = np.array([list(vertex.co) for vertex in target.data.vertices])
    before = surface(target)
    source_shape = surface(source)
    mapping = target.matrix_world.inverted() @ source.matrix_world
    mapped = [mapping @ vertex.co for vertex in source.data.vertices]
    target.data.vertices.foreach_set('co', np.array([list(point) for point in mapped], dtype=np.float32).ravel())
    target.data.update()
    restored = surface(target)
    assert source_shape['zero_edges'] == source_shape['degenerate_triangles'] == source_shape['disjoint_self_crossings'] == 0
    assert restored['zero_edges'] == restored['degenerate_triangles'] == restored['disjoint_self_crossings'] == 0
    native_fit = None
    if args.fit:
        colliders = [bpy.data.objects[item['object']] for item in receipt['mantle_correction']['closed_collision_inputs']
                     if not item['object'].endswith('mixamorig:Neck')]
        native_fit = fit_seed(target, colliders, fit, out=args.out / 'fit_failed.json', protect_collar=True)
    after = surface(target)
    differences = np.array([list(vertex.co) for vertex in target.data.vertices]) - original
    record = dict(stage_sha256=sha(args.stage), chart_source=source.name,
                  before=before, clean_chart=source_shape, restored=restored, after=after,
                  initial_body_fit=native_fit, maximum_local_change_from_failed_E=float(np.linalg.norm(differences, axis=1).max()),
                  mass=cloth.settings.mass, wind_weight=cloth.settings.effector_weights.wind,
                  helper_sha256=sha(Path(__file__)), chart_bind_mapping=[list(row) for row in mapping],
                  starting_recipe=receipt['run_specific_inputs'],
                  scope='Only current native mantle starting coordinates from preserved same-topology R12 world chart mapped through current attachment inverse; all current UV/material/groups/attachment/physics/body unchanged',
                  clean=after['zero_edges'] == after['degenerate_triangles'] == after['disjoint_self_crossings'] == 0)
    dump(args.out / 'preflight.json', record)
    assert record['clean'], 'Rest input remains degenerate or self-interpenetrated; no bake permitted'
    cloth.show_viewport = cloth.show_render = True
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / 'inspection_native.blend'), compress=True)
    record['candidate_sha256'] = sha(args.out / 'inspection_native.blend')
    dump(args.out / 'preflight.json', record)
    print('R25 CLEAN REST PREFLIGHT', record['candidate_sha256'], flush=True)


if __name__ == '__main__':
    main()

"""Short native load isolation; not a run candidate or a material calibration."""
import argparse
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import dump, fit, frame, sha

SOURCE_SHA = '5fd936a6020e5a764477b6de21d8290204c7f942864191d702c312ceb47ecfbb'


def solver_properties(modifier):
    result = modifier.solver_result
    if result is None:
        return None
    values = {}
    for prop in result.bl_rna.properties:
        if prop.identifier == 'rna_type':
            continue
        value = getattr(result, prop.identifier)
        if isinstance(value, (str, int, float, bool)) or value is None:
            values[prop.identifier] = value
        else:
            values[prop.identifier] = list(value)
    return values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--object-contacts', choices=('on', 'off'), required=True)
    parser.add_argument('--frames', type=int, default=31)
    parser.add_argument('--contact-shell', type=float)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert sha(args.source) == SOURCE_SHA
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    obj = bpy.data.objects['R23 | native mantle']
    cloth = next(mod for mod in obj.modifiers if mod.type == 'CLOTH')
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type == 'CLOTH':
                mod.show_viewport = mod.show_render = False
    with bpy.context.temp_override(object=obj, active_object=obj, point_cache=cloth.point_cache):
        bpy.ops.ptcache.free_bake()
    frame(1)
    obstacles = list(cloth.collision_settings.collection.objects)
    snapshot = {item.name: fit.evaluated(item) for item in obstacles}
    mantle_world = obj.matrix_world.copy()
    rig = bpy.data.objects['Templar']
    rig_world = {bone.name: fit.world(rig, bone).copy() for bone in rig.pose.bones}
    # Clear only the diagnostic in-memory clocks, retaining the evaluated pose.
    for item in [rig, obj, *obstacles]:
        if item.animation_data:
            item.animation_data_clear()
        if item.type == 'MESH' and item.data.shape_keys and item.data.shape_keys.animation_data:
            item.data.shape_keys.animation_data_clear()
    bpy.context.view_layer.update()
    rest = np.array([list(vertex.co) for vertex in obj.data.vertices])
    edges = np.array([list(edge.vertices) for edge in obj.data.edges])
    lengths = np.linalg.norm(rest[edges[:, 1]] - rest[edges[:, 0]], axis=1)
    assert lengths.min() > 1e-5
    obj.data.calc_loop_triangles()
    triangles = [tuple(triangle.vertices) for triangle in obj.data.loop_triangles]
    faces = np.array(triangles)
    rest_area = np.linalg.norm(np.cross(rest[faces[:, 1]] - rest[faces[:, 0]],
                                      rest[faces[:, 2]] - rest[faces[:, 0]]), axis=1) / 2
    cloth.settings.effector_weights.wind = 0.
    cloth.collision_settings.use_collision = args.object_contacts == 'on'
    shell_changes = None
    if args.contact_shell is not None:
        assert 0.001 <= args.contact_shell <= 0.003
        shell_changes = dict(cloth_before=cloth.collision_settings.distance_min,
                             after=args.contact_shell,
                             obstacles_before={item.name:item.collision.thickness_outer for item in obstacles})
        cloth.collision_settings.distance_min = args.contact_shell
        for item in obstacles:
            item.collision.thickness_outer = args.contact_shell
    cloth.point_cache.frame_start = 1
    cloth.point_cache.frame_end = args.frames
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = args.frames
    cloth.show_viewport = cloth.show_render = True
    rows, tracks = [], []
    start = time.monotonic()
    for phase in range(1, args.frames + 1):
        frame(phase)
        graph = bpy.context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(graph)
        modifier = evaluated.modifiers[cloth.name]
        coords = np.array([list(vertex.co) for vertex in evaluated.data.vertices])
        assert coords.shape == rest.shape and np.isfinite(coords).all()
        tracks.append(coords)
        ratios = np.linalg.norm(coords[edges[:, 1]] - coords[edges[:, 0]], axis=1) / lengths
        area = np.linalg.norm(np.cross(coords[faces[:, 1]] - coords[faces[:, 0]],
                                      coords[faces[:, 2]] - coords[faces[:, 0]]), axis=1) / 2
        world = [obj.matrix_world @ vertex.co for vertex in evaluated.data.vertices]
        tree = BVHTree.FromPolygons(world, triangles, all_triangles=True)
        candidates = [(a, b) for a, b in tree.overlap(tree)
                    if a < b and not set(triangles[a]).intersection(triangles[b])]
        crossing = [(a, b) for a, b in fit.crossings(world, triangles, world, triangles)
                    if a < b and not set(triangles[a]).intersection(triangles[b])]
        obstacle_drift = max(float(np.abs(np.array(fit.evaluated(item)[0]) -
                                        np.array(snapshot[item.name][0])).max()) for item in obstacles)
        rig_drift = max(float(np.abs(np.array(fit.world(rig, bone)) -
                                   np.array(rig_world[bone.name])).max()) for bone in rig.pose.bones)
        assert obstacle_drift < 2e-6 and rig_drift < 2e-6
        assert float(np.abs(np.array(obj.matrix_world) - np.array(mantle_world)).max()) < 2e-6
        row = dict(frame=phase, elapsed_seconds=time.monotonic() - start,
            minimum_edge_ratio=float(ratios.min()), median_edge_ratio=float(np.median(ratios)),
            maximum_edge_ratio=float(ratios.max()), compressed_below_half=int((ratios < .5).sum()),
            stretched_above_double=int((ratios > 2).sum()),
            minimum_triangle_area=float(area.min()), area_ratio=float(area.sum() / rest_area.sum()),
            max_displacement=float(np.linalg.norm(coords - rest, axis=1).max()),
            self_bvh_candidates=len(candidates), self_crossings=len(crossing), solver_original=solver_properties(cloth),
            solver_evaluated=solver_properties(modifier), obstacle_drift=obstacle_drift, rig_drift=rig_drift)
        rows.append(row)
        dump(args.out / 'diagnostic.json', dict(source_sha256=SOURCE_SHA,
            helper_sha256=sha(Path(__file__)), object_contacts=args.object_contacts,
            contact_shell_changes=shell_changes,
            changes='In-memory static relaxed rig, attachment and collision shapes; zero mantle wind response. Paired branch changes only use_collision.',
            original_source_unchanged=True, rows=rows,
            limits='Static load isolation only. Not original run motion, finished cloth, material tuning or author acceptance.'))
        print('R25 STATIC', json.dumps(row), flush=True)
    np.savez_compressed(args.out / 'samples.npz', mantle=np.array(tracks, dtype=np.float32), rest=rest, edges=edges, triangles=faces)
    print('R25 STATIC COMPLETE', args.object_contacts, flush=True)


if __name__ == '__main__':
    main()

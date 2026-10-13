"""Read initial actual surface gaps versus the native contact envelopes."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from static_isolation import SOURCE_SHA, dump, fit, frame, sha

source = Path(sys.argv[sys.argv.index('--source') + 1])
out = Path(sys.argv[sys.argv.index('--out') + 1])
assert sha(source) == SOURCE_SHA
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
obj = bpy.data.objects['R23 | native mantle']
cloth = next(mod for mod in obj.modifiers if mod.type == 'CLOTH')
for item in bpy.context.scene.objects:
    for mod in item.modifiers:
        if mod.type == 'CLOTH':
            mod.show_viewport = mod.show_render = False
frame(1)
obj.data.calc_loop_triangles()
points = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
pin = obj.vertex_groups[cloth.settings.vertex_group_mass].index
hard = {vertex.index for vertex in obj.data.vertices if any(group.group == pin and group.weight > .99 for group in vertex.groups)}
excluded_name = cloth.collision_settings.vertex_group_object_collisions
excluded = obj.vertex_groups[excluded_name].index
excluded_ids = {vertex.index for vertex in obj.data.vertices if any(group.group == excluded and group.weight > 0. for group in vertex.groups)}
rows = []
for obstacle in cloth.collision_settings.collection.objects:
    vertices, faces = fit.evaluated(obstacle)
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=True)
    shell = cloth.collision_settings.distance_min + obstacle.collision.thickness_outer
    near = []
    for index, point in enumerate(points):
        hit, normal, face, distance = tree.find_nearest(point)
        if distance < shell:
            near.append(dict(vertex=index, gap=float(distance), signed_nearest_normal=float((point - hit).dot(normal)),
                hard=index in hard, excluded=index in excluded_ids, face=face))
    crosses = fit.crossings(points, [tuple(triangle.vertices) for triangle in obj.data.loop_triangles], vertices, faces)
    rows.append(dict(object=obstacle.name, combined_contact_shell=float(shell),
        thickness_outer=obstacle.collision.thickness_outer,
        thickness_inner=obstacle.collision.thickness_inner,
        single_sided=obstacle.collision.use_culling, normal_impulses=obstacle.collision.use_normal,
        dimensions=list(obstacle.dimensions), contacts=near,
        free_unexcluded_near=sum(not row['hard'] and not row['excluded'] for row in near),
        actual_surface_crossings=len(crosses)))
dump(out, dict(source_sha256=SOURCE_SHA, helper_sha256=sha(Path(__file__)),
    mantle_dimensions=list(obj.dimensions), body_dimensions=list(bpy.data.objects['Foot R1 | body'].dimensions),
    scene_scale=bpy.context.scene.unit_settings.scale_length, cloth_distance=cloth.collision_settings.distance_min,
    hard_vertices=len(hard), excluded_vertices=len(excluded_ids), rows=rows,
    limits='Nearest surface-normal sign is local, not global containment proof. No simulation or correction.'))
print('R25 MARGINS', [(row['object'], row['combined_contact_shell'], row['free_unexcluded_near']) for row in rows], flush=True)

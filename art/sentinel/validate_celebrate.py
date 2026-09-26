"""Read-only body, bow and guard checks for the Sentinel cheer."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_common as c

ctx = c.b1.Ctx()
rig = c.RIG
bow = bpy.data.objects['Sentinel_Bow_Celebrate']
string = bpy.data.objects['Sentinel_Bowstring_Celebrate']
helmet = bpy.data.objects[c.b1.HELMET]
c.ac.play(rig, bpy.data.actions['Sentinel_Celebrate'])
c.ac.play(bow, bpy.data.actions['Sentinel_Bow_Celebrate_Path'])
rows = []
relative = None
for phase in range(1, 13):
    bpy.context.scene.frame_set(phase)
    bpy.context.view_layer.update()
    bco, btri = c.ac.world_mesh(bow)
    hco, _ = c.ac.world_mesh(helmet)
    palm = rig.matrix_world @ rig.pose.bones['hand_l'].matrix @ c.b2.palm_socket('l')
    bow_tree = BVHTree.FromPolygons(bco.tolist(), btri.tolist(), all_triangles=True)
    now = bow.matrix_world.inverted() @ string.matrix_world
    if relative is None:
        relative = now
    rows.append({'phase': phase,
                 'bow_above_helmet_m': float(bco[:, 2].max() - hco[:, 2].max()),
                 'palm_to_bow_surface_mm': bow_tree.find_nearest(palm.translation)[3] * 1000,
                 'bow_guard_mm': (bow.matrix_world.translation - Matrix(c.GUARD['bow_matrix_world']).translation).length * 1000,
                 'string_relative_mm': (now.translation - relative.translation).length * 1000})
print('SENTINEL_CELEBRATE_GEOMETRY', json.dumps({
    'apex_bow_above_helmet_m': round(rows[-1]['bow_above_helmet_m'], 3),
    'max_palm_to_bow_surface_mm': round(max(r['palm_to_bow_surface_mm'] for r in rows), 2),
    'palm_to_bow_surface_mm_by_phase': [round(r['palm_to_bow_surface_mm'], 1) for r in rows],
    'string_relative_drift_mm': round(max(r['string_relative_mm'] for r in rows), 2),
    'phase1_bow_guard_mm': round(rows[0]['bow_guard_mm'], 2),
}))

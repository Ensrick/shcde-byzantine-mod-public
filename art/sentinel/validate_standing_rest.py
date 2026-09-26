"""Read-only geometry and loop checks for the Sentinel standing rest."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_common as c

ctx = c.b1.Ctx()
rig = c.RIG
bow = bpy.data.objects['Sentinel_Bow_Standing_Rest']
string = bpy.data.objects['Sentinel_Bowstring_Standing_Rest']
c.ac.play(rig, bpy.data.actions['Sentinel_Standing_Rest'])
c.ac.play(bow, bpy.data.actions['Sentinel_Bow_Standing_Rest_Path'])
rows = []
relative = None
for phase in range(1, 16):
    bpy.context.scene.frame_set(phase)
    bpy.context.view_layer.update()
    bco, btri = c.ac.world_mesh(bow)
    palm = rig.matrix_world @ rig.pose.bones['hand_l'].matrix @ c.b2.palm_socket('l')
    bow_tree = BVHTree.FromPolygons(bco.tolist(), btri.tolist(), all_triangles=True)
    now = bow.matrix_world.inverted() @ string.matrix_world
    if relative is None:
        relative = now
    axis = (bow.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    rows.append({
        'phase': phase,
        'palm_to_bow_surface_mm': bow_tree.find_nearest(palm.translation)[3] * 1000,
        'string_relative_mm': (now.translation - relative.translation).length * 1000,
        'bow_axis_off_vertical_deg': math.degrees(axis.angle(Vector((0, 0, 1)))),
        'bow_bottom_m': float(bco[:, 2].min()),
    })
print('SENTINEL_STANDING_REST_GEOMETRY', json.dumps({
    'max_palm_to_bow_surface_mm': round(max(r['palm_to_bow_surface_mm'] for r in rows), 2),
    'palm_to_bow_surface_mm_by_phase': [round(r['palm_to_bow_surface_mm'], 1) for r in rows],
    'string_relative_drift_mm': round(max(r['string_relative_mm'] for r in rows), 2),
    'bow_axis_off_vertical_rest_deg': round(rows[11]['bow_axis_off_vertical_deg'], 2),
    'bow_bottom_rest_m': round(rows[11]['bow_bottom_m'], 3),
}))

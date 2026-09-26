"""Read-only geometry and grip checks for the Archer melee rebuild."""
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

rig = c.RIG
shield = bpy.data.objects['Sentinel_Shield_Held_Melee']
axe = bpy.data.objects['Sentinel_Hand_Axe']
head = bpy.data.objects['CC0_Head_Only']
c.ac.play(shield, bpy.data.actions['Sentinel_Shield_Held_Melee_Path'])
c.ac.play(rig, bpy.data.actions['Sentinel_Melee'])
ctx = c.b1.Ctx()
out = {}
for label, phases in (('stab', range(1, 7)), ('swing', (1, 10, 11, 12))):
    facing, head_distance, wrists, knuckles = [], [], [], []
    for phase in phases:
        bpy.context.scene.frame_set(phase)
        bpy.context.view_layer.update()
        # The Sentinel boss faces local -Y; B3's board path faces local +Y.
        front = (shield.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
        facing.append(front.dot(Vector((0, -1, 0))))
        sco, triangles = c.ac.world_mesh(shield)
        tree = BVHTree.FromPolygons(sco.tolist(), triangles.tolist(), all_triangles=True)
        hco, _ = c.ac.world_mesh(head)
        head_distance.append(min(tree.find_nearest(Vector(p))[3] for p in hco[::3]))
        wrists.append(c.b2.wrist_bend(ctx, 'r'))
        knuckles.append(c.b2.knuckle_angle(ctx, axe.matrix_world))
    out[label] = {
        'board_forward_dot_min': round(min(facing), 3),
        'board_off_forward_deg_max': round(math.degrees(math.acos(min(facing))), 1),
        'head_to_board_mm_min': round(min(head_distance) * 1000, 1),
        'right_wrist_deg_max': round(max(wrists), 1),
        'knuckle_to_haft_deg_max': round(max(knuckles), 1),
    }
print('SENTINEL_MELEE_GEOMETRY', json.dumps(out))

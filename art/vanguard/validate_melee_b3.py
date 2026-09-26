"""Read-only geometric checks for the sixth-list sword actions."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_common as c
import b1_common as b1

rig = c.RIG
shield = bpy.data.objects['Vanguard_Kite_Shield_Melee']
c.ac.play(shield, bpy.data.actions['Vanguard_Kite_Shield_Melee_Path'])
head = bpy.data.objects['CC0_Head_Only']
results = {}
for label, name, phases in (
    ('thrust', 'Vanguard_Sword_Thrust', range(1, 17)),
    ('swing', 'Vanguard_Sword_Swing', range(17, 33)),
):
    c.ac.play(rig, bpy.data.actions[name])
    facing, distance, poses = [], [], []
    for phase in phases:
        bpy.context.scene.frame_set(phase)
        bpy.context.view_layer.update()
        board = shield.matrix_world
        front = (board.to_3x3() @ Vector((0, 1, 0))).normalized()
        facing.append(front.dot(Vector((0, -1, 0))))
        sco, tris = c.ac.world_mesh(shield)
        tree = BVHTree.FromPolygons(sco.tolist(), tris.tolist(), all_triangles=True)
        hco, _ = c.ac.world_mesh(head)
        distance.append(min(tree.find_nearest(Vector(p))[3] for p in hco[::3]))
        poses.append(b1.capture(rig))
    steps = sorted((math.degrees(a[n][0].rotation_difference(b[n][0]).angle),
                    list(phases)[i], n)
                   for i, (a, b) in enumerate(zip(poses, poses[1:])) for n in b1.BODY)
    results[label] = {
        'min_board_forward_dot': round(min(facing), 3),
        'max_board_edge_on_deg': round(math.degrees(math.acos(min(facing))), 1),
        'min_head_to_board_mm': round(min(distance) * 1000, 1),
        'largest_local_steps': [(round(v, 1), p, n) for v, p, n in steps[-5:]],
    }
print('VANGUARD_MELEE_GEOMETRY', json.dumps(results))

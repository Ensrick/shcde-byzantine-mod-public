"""Small two-bone leg target solve without adding constraints to the asset."""

from math import sqrt

import bpy
from mathutils import Matrix, Vector

import build_candidate as util


def solve_leg(rig, side, lift_world):
    """Lift an ankle target in world Z while keeping its XY and foot facing.

    The thigh and calf rotate at their natural joints, with constant bone
    lengths and the source knee-bend plane. The foot keeps its prior world
    orientation. This is used only for shallow landing-heel penetration.
    """
    thigh = rig.pose.bones[f"thigh_{side}"]
    calf = rig.pose.bones[f"calf_{side}"]
    foot = rig.pose.bones[f"foot_{side}"]
    old_foot_orientation = foot.matrix.to_3x3().to_4x4()
    hip, knee, ankle = thigh.head.copy(), calf.head.copy(), calf.tail.copy()
    target = ankle + rig.matrix_world.inverted().to_3x3() @ Vector((0, 0, lift_world))
    upper_length, lower_length = (knee-hip).length, (ankle-knee).length
    distance = (target-hip).length
    assert abs(upper_length-lower_length)+1e-5 < distance < upper_length+lower_length-1e-5
    direction = (target-hip).normalized()
    knee_plane = (knee-hip) - direction*((knee-hip).dot(direction))
    assert knee_plane.length > 0.001
    knee_plane.normalize()
    along = (upper_length**2 + distance**2 - lower_length**2)/(2*distance)
    outward = sqrt(max(0, upper_length**2-along**2))
    knee_target = hip + along*direction + outward*knee_plane
    util.aim_bone(rig, thigh.name, rig.matrix_world @ knee_target)
    util.aim_bone(rig, calf.name, rig.matrix_world @ target)
    foot.matrix = Matrix.Translation(foot.head) @ old_foot_orientation
    bpy.context.view_layer.update()
    return {
        "knee_distance_m": (calf.head-knee_target).length,
        "ankle_distance_m": (calf.tail-target).length,
    }

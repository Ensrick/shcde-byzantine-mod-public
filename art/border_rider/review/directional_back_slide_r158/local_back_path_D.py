"""One continuous body-relative back-support rule; arms never drive the lance."""
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def axes(theta):
    angle = math.radians(theta)
    return np.array([math.sin(angle), -math.cos(angle), 0.]), np.array([math.cos(angle), math.sin(angle), 0.])

def required_back_slope(points, bearing, theta, side_slope, minimum, tree):
    back, side = axes(theta)
    req = [minimum]
    for z in np.linspace(max(bearing[2] + .04, points[:, 2].min()), points[:, 2].max(), 70):
        at_side = side @ bearing + side_slope * (z - bearing[2])
        start = side * at_side + np.array([0.,0.,z]) + back * (back @ np.array([0.,-.20,z]) + .85)
        point, normal, index, distance = tree.ray_cast(Vector(start),Vector(-back),1.7)
        if point is not None:
            req.append((back @ np.array(point) + .023 - back @ bearing) / (z - bearing[2]))
    return max(req)

def capture(objects, read, geo, body_frame, torso_hull, ref, tack_ref, r0, side_ref, bottom_ref, port_local):
    states = []
    raw_side = []
    raw_back = []
    supports = []
    previous_yaw = None
    theta0 = math.degrees(math.atan2(port_local[0], -(port_local[1] + .20)))
    for j in range(239):
        phase = 691 + j * .5
        read.frame(phase)
        rot, off, _ = body_frame.fit(ref, geo.world(objects['BR_R89_Chest_Clasp'])[0])
        tr, to, _ = body_frame.fit(tack_ref, geo.world(objects['BR_R89_Display_BR_Tack'])[0])
        bearing = tr @ side_ref + to
        lower_z = (tr @ bottom_ref + to)[2]
        delta = r0.T @ rot
        yaw = math.degrees(math.atan2(delta[1, 0], delta[0, 0]))
        if previous_yaw is not None:
            yaw = previous_yaw + (yaw - previous_yaw + 180) % 360 - 180
        previous_yaw = yaw
        theta = -175 + 50 * math.tanh((theta0 - 20 + .75 * yaw + 175) / 50)
        points, triangles = torso_hull.hull(objects, geo.world, rot, off)
        tree = BVHTree.FromPolygons(points, triangles, all_triangles=True)
        back, side = axes(theta)
        center = np.array([0., -.20, port_local[2]])
        point, normal, _, _ = tree.ray_cast(Vector(center + back * .85), Vector(-back), 1.1)
        assert point is not None, ('Missing anatomical back ray', phase)
        point, normal = np.array(point), np.array(normal)
        if normal @ back < 0:
            normal = -normal
        port = point + normal / np.linalg.norm(normal) * .023
        bearing_local = rot.T @ (bearing - off)
        dz = port[2] - bearing_local[2]
        assert dz > .25, ('Wrong saddle/upper-back relation', phase, dz)
        sx = side @ (port - bearing_local) / dz
        sy = required_back_slope(points, bearing_local, theta, sx, back @ (port - bearing_local) / dz, tree)
        raw_side.append(sx)
        raw_back.append(sy)
        supports.append((points, bearing_local, tree))
        states.append((rot, off, bearing, lower_z, theta, yaw))
        if j % 40 == 0:
            print('## R158 LOCAL BACK SUPPORT', phase, theta, flush=True)
    weights = np.exp(-np.arange(-9, 10, dtype=float) ** 2 / 18)
    weights /= weights.sum()
    filtered_side = np.convolve(np.pad(raw_side, (9, 9), mode='wrap'), weights, mode='valid')
    required = [required_back_slope(p, b, states[j][4], filtered_side[j], raw_back[j], tree) for j, (p, b, tree) in enumerate(supports)]
    filtered_back = np.convolve(np.pad(raw_back, (9, 9), mode='wrap'), weights, mode='valid')
    lift = float(np.max(np.array(required) - filtered_back)) + .003
    filtered_back += lift
    return states, filtered_side, filtered_back, lift

"""Fit a leather forearm band around the standing spearman's padded sleeve.

The band is a derived mesh in shield-local coordinates. It follows the shield,
which itself follows ``lowerarm_l``. No source mesh or hand pose is changed.
"""

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def _bvh_in_space(obj, inverse_matrix):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        vertices = [inverse_matrix @ (evaluated.matrix_world @ vertex.co) for vertex in mesh.vertices]
        faces = [tuple(polygon.vertices) for polygon in mesh.polygons]
    finally:
        evaluated.to_mesh_clear()
    return BVHTree.FromPolygons(vertices, faces)


def collision_count(first, second):
    """Count intersecting evaluated triangles in world space."""
    from mathutils import Matrix

    identity = Matrix.Identity(4)
    return len(_bvh_in_space(first, identity).overlap(_bvh_in_space(second, identity)))


def prepare_shield_forearm_mount(shield):
    """Remove the source shield's broad rear bar and clear the padded arm.

    The source Hoplite shield has both a narrow hand grip and a broad forearm
    bar. The latter passes through this body's padded sleeve. Only the five
    faces of that bar are removed from the appended, unit-specific copy. A
    fitted band below replaces it; the source Hoplite scene is untouched.
    """
    material_index = list(shield.data.materials).index(bpy.data.materials["belt_leather"])
    mesh = bmesh.new()
    mesh.from_mesh(shield.data)
    broad_bar = [
        face for face in mesh.faces
        if face.material_index == material_index
        and any(abs(vertex.co.x - 0.16) < 1e-5 or abs(vertex.co.x + 0.12) < 1e-5
                for vertex in face.verts)
    ]
    assert len(broad_bar) == 5, f"Expected five broad-bar faces, found {len(broad_bar)}"
    bmesh.ops.delete(mesh, geom=broad_bar, context="FACES")
    mesh.to_mesh(shield.data)
    mesh.free()
    shield.data.update()
    # Shift along shield-local depth, enough to clear the wooden back without
    # changing its front silhouette or the guarding arm pose.
    shield.matrix_world = shield.matrix_world @ Matrix.Translation((0, -0.015, 0))
    shield["broad_source_forearm_bar_removed"] = True
    shield["local_depth_clearance_m"] = 0.015
    bpy.context.view_layer.update()


def _board_back_y(x, z):
    radius_squared = (x / 0.30) ** 2 + (z / 0.54) ** 2
    return -0.055 * (1 - radius_squared) + 0.10 * (x / 0.30) ** 2 + 0.016


def add_shield_forearm_band(shield, sleeve, arm_mesh):
    """Build a 30 mm band with ~7 mm skin clearance and two rivets.

    The evaluated sleeve and arm define the rearward profile. The band joins
    the shield board at each end and wraps over the outer side of the sleeve.
    """
    scene = bpy.context.scene
    inverse_shield = shield.matrix_world.inverted()
    hulls = (_bvh_in_space(sleeve, inverse_shield), _bvh_in_space(arm_mesh, inverse_shield))
    x0, x1 = 0.070, 0.100
    midpoint_x = (x0 + x1) / 2
    spacing = 0.0015
    clearance = 0.007
    raw = []
    for index in range(168):
        z = index * spacing
        hits = []
        for column in range(25):
            x = x0 + (x1 - x0) * column / 24
            for hull in hulls:
                point, _normal, _face, _distance = hull.ray_cast(Vector((x, 0.3, z)), Vector((0, -1, 0)), 0.7)
                if point is not None and -0.02 < point.y < 0.22:
                    hits.append(point.y)
        raw.append((z, max(hits) if hits else None))
    valid = [(z, y) for z, y in raw if y is not None]
    assert valid, "No left-forearm surface under the shield band"
    first, last = valid[0][0], valid[-1][0]
    safe_low, safe_high = first - 0.0075, last + 0.0075
    low, high = safe_low - 0.0195, safe_high + 0.0195

    def outer_envelope(z):
        nearby = [y for station, y in valid if abs(station - z) <= 0.0105]
        if nearby:
            return max(nearby) + clearance
        return min(valid, key=lambda point: abs(point[0] - z))[1] + clearance

    def smoothstep(value):
        value = max(0.0, min(1.0, value))
        return value * value * (3 - 2 * value)

    stations = []
    for index in range(round(low / spacing), round(high / spacing) + 1):
        z = index * spacing
        if z < safe_low:
            t = smoothstep((z - low) / (safe_low - low))
            y = (_board_back_y(midpoint_x, low) + 0.002) * (1 - t) + outer_envelope(safe_low) * t
        elif z > safe_high:
            t = smoothstep((z - safe_high) / (high - safe_high))
            y = outer_envelope(safe_high) * (1 - t) + (_board_back_y(midpoint_x, high) + 0.002) * t
        else:
            y = outer_envelope(z)
        stations.append((z, y))

    vertices = []
    faces = []
    for z, y in stations:
        vertices.extend(((x0, y, z), (x1, y, z), (x0, y + 0.0025, z), (x1, y + 0.0025, z)))
    for index in range(len(stations) - 1):
        base, next_base = 4 * index, 4 * (index + 1)
        faces.extend((
            (base, base + 1, next_base + 1, next_base),
            (base + 2, next_base + 2, next_base + 3, base + 3),
            (base, next_base, next_base + 2, base + 2),
            (base + 1, base + 3, next_base + 3, next_base + 1),
        ))
    last_base = 4 * (len(stations) - 1)
    faces.extend(((0, 2, 3, 1), (last_base, last_base + 1, last_base + 3, last_base + 2)))
    mesh = bpy.data.meshes.new("Shield leather forearm band mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(bpy.data.materials["belt_leather"])
    uv = mesh.uv_layers.new(name="UVMap")
    for polygon in mesh.polygons:
        for loop in polygon.loop_indices:
            vertex = mesh.vertices[mesh.loops[loop].vertex_index].co
            uv.data[loop].uv = (0.94 + 0.04 * (vertex.x - x0) / (x1 - x0),
                                0.94 + 0.04 * (vertex.z - low) / (high - low))
    band = bpy.data.objects.new("Shield_Leather_Forearm_Band", mesh)
    scene.collection.objects.link(band)
    band.parent = shield
    band.matrix_world = shield.matrix_world.copy()
    band["width_m"] = x1 - x0
    band["surface_clearance_m"] = clearance
    band["source"] = "Derived fit over Byzantine_Padded_Sleeve_L"

    rivets = []
    for label, z in (("lower", low), ("upper", high)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=1, location=(0, 0, 0))
        rivet = bpy.context.object
        rivet.name = f"Shield_Band_{label}_Rivet"
        rivet.data.materials.append(bpy.data.materials["shield_boss_iron"])
        rivet.scale = (0.007, 0.003, 0.007)
        rivet.parent = shield
        rivet.location = (midpoint_x, _board_back_y(midpoint_x, z) + 0.004, z)
        rivets.append(rivet)
    bpy.context.view_layer.update()
    assert collision_count(band, sleeve) == 0, "Shield band cuts through padded sleeve"
    assert collision_count(band, arm_mesh) == 0, "Shield band cuts through source arm"
    print("SHIELD_BAND", "stations", len(stations), "range", first, last, "clearance", clearance)
    return band, tuple(rivets)

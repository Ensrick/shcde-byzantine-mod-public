"""Lengthen the Peasant tunic and add a straighter lower cloth layer.

Call :func:`extend_tunic_hem` after importing Male_Peasant.gltf and before
rendering or saving the shared humanoid.  This module changes the existing
``Male_Peasant_Body`` mesh; it creates no separate clothing object and does
not depend on the source mesh's vertex indices.  Blender 4.4 is supported.
"""

from __future__ import annotations

import bmesh
from mathutils import Vector


HEM_Z = 0.665  # Rig-local, before the shared model's global 0.9 Z scaling.
OUTER_SKIRT_ANCHOR_Z = 1.100


def _hem_chains(bm):
    """Find the full boundaries of the source front and back cloth panels."""
    boundary = {
        edge
        for edge in bm.edges
        if len(edge.link_faces) == 1
        and max(v.co.z for v in edge.verts) < 1.016
        and min(v.co.z for v in edge.verts) < 0.975
    }
    remaining = set(boundary)
    chains = []
    while remaining:
        seed = remaining.pop()
        connected = {seed}
        pending = [seed]
        while pending:
            edge = pending.pop()
            for vertex in edge.verts:
                for neighbor in vertex.link_edges:
                    if neighbor in remaining:
                        remaining.remove(neighbor)
                        connected.add(neighbor)
                        pending.append(neighbor)

        adjacency = {}
        for edge in connected:
            for vertex in edge.verts:
                adjacency.setdefault(vertex, []).append(edge)
        ends = [vertex for vertex, edges in adjacency.items() if len(edges) == 1]
        if len(ends) != 2:
            raise ValueError("Expected open Peasant hem chains, not a closed loop")
        path = [ends[0]]
        previous = None
        while True:
            candidates = [edge for edge in adjacency[path[-1]] if edge is not previous]
            if not candidates:
                break
            previous = candidates[0]
            path.append(previous.other_vert(path[-1]))
        if len(path) != len(connected) + 1:
            raise ValueError("Peasant tunic hem has unexpected branches")
        chains.append(path)

    if sorted(len(chain) for chain in chains) != [12, 12, 17]:
        raise ValueError(
            "Could not identify the original CC0 Peasant hem: "
            f"found chain lengths {sorted(len(chain) for chain in chains)}"
        )
    return chains


def _fabric_uv(co, row):
    # A linen-only patch of the source Peasant atlas for the lower layer.
    return Vector((0.230 + 0.30 * co.x, (0.555, 0.470, 0.395)[row]))


def _lengthen_outer_skirt(chains):
    """Stretch the original cloth islands below the belt, keeping their trim."""
    islands = []
    visited = set()
    for chain in chains:
        seed = chain[0]
        if seed in visited:
            continue
        island = {seed}
        pending = [seed]
        visited.add(seed)
        while pending:
            vertex = pending.pop()
            for edge in vertex.link_edges:
                neighbor = edge.other_vert(vertex)
                if neighbor not in visited:
                    visited.add(neighbor)
                    island.add(neighbor)
                    pending.append(neighbor)
        islands.append(island)
    if sorted(len(island) for island in islands) != [491, 593]:
        raise ValueError("Could not isolate the original tunic cloth panels")
    for island in islands:
        for vertex in island:
            if vertex.co.z < OUTER_SKIRT_ANCHOR_Z:
                # The source upper skirt remains the visible outer layer.
                # Its back is shorter in the original, so it needs more
                # lengthening to finish at a similar mid-thigh level.
                stretch = 1.55 + 0.45 * min(1.0, max(0.0, (vertex.co.y + 0.10) / 0.24))
                depth = min(1.0, max(0.0, (OUTER_SKIRT_ANCHOR_Z - vertex.co.z) / 0.17))
                if abs(vertex.co.x) > 0.03:
                    vertex.co.x += (0.022 if vertex.co.x > 0 else -0.022) * depth
                if vertex.co.y < -0.02:
                    vertex.co.y -= 0.060 * depth
                elif vertex.co.y > 0.03:
                    vertex.co.y += 0.035 * depth
                vertex.co.z = OUTER_SKIRT_ANCHOR_Z + (
                    vertex.co.z - OUTER_SKIRT_ANCHOR_Z
                ) * stretch


def _lower_hem_arc(chain):
    # Each source outline has two edge segments on either side of the actual
    # hem.  Extruding those side/slit edges creates faces over the upper skirt.
    # The middle arc alone follows the bottom of each original cloth panel.
    return chain[2:-2]


def _new_position(original, fraction):
    x, y, z = original
    front = y < 0.0
    # A level hem gives the front slit square corners.  Keep the lower layer
    # close to the upper skirt's width instead of making a bell silhouette.
    radial = 1.0 + 0.04 * fraction + 0.04 * fraction * fraction
    out_y = y - 0.020 * fraction if front else y + 0.018 * fraction - 0.004 * fraction * fraction
    return Vector((
        x * radial,
        out_y,
        z + (HEM_Z - z) * fraction,
    ))


def _copy_skin_weights(source, target, layer):
    # Keeping the source hem's pelvis/thigh blending at every new ring avoids
    # a sharp skinning seam and lets each front flap travel with its leg.
    for group_index, weight in source[layer].items():
        target[layer][group_index] = weight


def _quad(bm, edge, a, b, new_a, new_b, uv_layer, row_a, row_b):
    face_loop = edge.link_loops[0]
    if face_loop.vert is a and face_loop.link_loop_next.vert is b:
        vertices = (b, a, new_a, new_b)
    else:
        vertices = (a, b, new_b, new_a)
    face = bm.faces.new(vertices)
    face.material_index = edge.link_faces[0].material_index
    face.smooth = True
    for loop in face.loops:
        vertex = loop.vert
        row = row_a if vertex in (a, b) else row_b
        loop[uv_layer].uv = _fabric_uv(vertex.co, row)
        # The source material's color mix uses corner-domain attributes.
        # Setting them on the generated polygons matches the white tunic.
        for layer in bm.loops.layers.color.values():
            loop[layer] = (1.0, 1.0, 1.0, 1.0)


def extend_tunic_hem(body):
    """Lengthen the original skirt and its lower layer close to the knees.

    Returns a count dictionary.  The new surface shares the source armature,
    material, UV atlas, and vertex groups; it is attached to the old hem.
    The rig itself, animations, belt, and rest pose are left untouched.
    """
    if body.type != "MESH" or body.name != "Male_Peasant_Body":
        raise ValueError("Expected the imported Male_Peasant_Body mesh")
    if body.get("shared_tunic_hem_extended"):
        raise ValueError("The tunic hem was already extended")

    bm = bmesh.new()
    bm.from_mesh(body.data)
    uv_layer = bm.loops.layers.uv.active
    skin_layer = bm.verts.layers.deform.active
    if uv_layer is None or skin_layer is None:
        bm.free()
        raise ValueError("Source Peasant mesh must retain UVs and skin weights")

    try:
        chains = _hem_chains(bm)
        _lengthen_outer_skirt(chains)

        added_vertices = 0
        added_faces = 0
        for outline in chains:
            chain = _lower_hem_arc(outline)
            middle = {}
            bottom = {}
            for source in chain:
                middle[source] = bm.verts.new(_new_position(source.co, 0.50))
                bottom[source] = bm.verts.new(_new_position(source.co, 1.00))
                _copy_skin_weights(source, middle[source], skin_layer)
                _copy_skin_weights(source, bottom[source], skin_layer)
                added_vertices += 2

            for a, b in zip(chain, chain[1:]):
                source_edge = bm.edges.get((a, b))
                _quad(bm, source_edge, a, b, middle[a], middle[b], uv_layer, 0, 1)
                # The newly created middle edge belongs to the first quad.
                middle_edge = bm.edges.get((middle[a], middle[b]))
                _quad(bm, middle_edge, middle[a], middle[b], bottom[a], bottom[b], uv_layer, 1, 2)
                added_faces += 2

        bm.normal_update()
        bm.to_mesh(body.data)
        body.data.update()
        body["shared_tunic_hem_extended"] = True
        return {"hem_chains": len(chains), "vertices_added": added_vertices,
                "faces_added": added_faces, "target_local_z": HEM_Z}
    finally:
        bm.free()

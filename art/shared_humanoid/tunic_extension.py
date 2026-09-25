"""Extend the CC0 Peasant tunic into a loose, rigged knee-near skirt.

Call :func:`extend_tunic_hem` after importing Male_Peasant.gltf and before
rendering or saving the shared humanoid.  This module changes the existing
``Male_Peasant_Body`` mesh; it creates no separate clothing object and does
not depend on the source mesh's vertex indices.  Blender 4.4 is supported.
"""

from __future__ import annotations

from math import atan2, cos, sin

import bmesh
from mathutils import Vector


HEM_Z = 0.670  # Rig-local, before the shared model's global 0.9 Z scaling.


def _hem_chains(bm):
    """Find the source tunic's two open front flaps and one back hem."""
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
    # A linen-only patch of the source Peasant atlas.  The old brown hem UV is
    # remapped below so it does not leave a misplaced dark stripe mid-skirt.
    return Vector((0.230 + 0.30 * co.x, (0.555, 0.470, 0.395)[row]))


def _new_position(original, fraction):
    x, y, z = original
    angle = atan2(y - 0.025, x)
    wave = 0.006 * cos(4.0 * angle + 0.4)
    front = y < 0.0
    # Keep a shallow front split, open enough for leg motion, rather than
    # pulling the source's two front flaps together into a closed cylinder.
    center_split = (0.075 * max(0.0, 1.0 - abs(x) / 0.075)) if front else 0.0
    target_z = HEM_Z + 0.20 * (z - 0.950) + center_split + wave
    flare = 1.0 + 0.30 * fraction
    out_y = 0.025 + (y - 0.025) * flare + (-0.010 if front else 0.006) * fraction
    if front:
        # Let the longer front flaps hang just ahead of the thighs during the
        # walk cycle, rather than intersecting the trousers at full stride.
        out_y -= 0.035 * fraction * min(1.0, max(0.0, -out_y / 0.10))
    return Vector((
        x * flare,
        out_y,
        z + (target_z - z) * fraction,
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
    """Lengthen ``Male_Peasant_Body`` close to the knees.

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
        original_verts = {vertex for chain in chains for vertex in chain}
        original_faces = {face for vertex in original_verts for face in vertex.link_faces}

        # The imported short tunic puts a dark edging exactly on its old hem.
        # Once this edge becomes an internal seam, remap only its border UVs
        # onto the source atlas's linen patch.  Belt/placket UVs stay intact.
        for face in original_faces:
            for loop in face.loops:
                if loop.vert in original_verts:
                    loop[uv_layer].uv = _fabric_uv(loop.vert.co, 0)

        added_vertices = 0
        added_faces = 0
        for chain in chains:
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

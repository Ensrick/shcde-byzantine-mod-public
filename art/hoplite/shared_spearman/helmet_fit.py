"""Refit the imported Hoplite helmet to the shorter shared humanoid head.

Only the derived copy is edited.  The procedural Hoplite source and the
approved shared body, rig, and animation actions remain unchanged.
"""

from math import pi, sin


def refit_helmet(helmet):
    """Narrow the bowl, soften its shoulder, and shorten the mail curtain."""
    mesh = helmet.data
    assert mesh.users == 1, "Refitting the helmet must not edit a shared mesh"
    material_vertices = {"helmet_iron": set(), "mail": set()}
    for polygon in mesh.polygons:
        name = mesh.materials[polygon.material_index].name.split(".")[0]
        if name in material_vertices:
            material_vertices[name].update(polygon.vertices)
    iron = material_vertices["helmet_iron"]
    mail = material_vertices["mail"]
    assert iron and mail and not iron.intersection(mail)

    # The bowl's first dome ring is at source z=1.720, scaled 1.07 about
    # z=1.53.  Leave the brow at its current height while lowering the tip.
    dome_start = 1.53 + (1.720 - 1.53) * 1.07
    iron_top = max(mesh.vertices[index].co.z for index in iron)
    mail_top = max(mesh.vertices[index].co.z for index in mail)
    mail_bottom = min(mesh.vertices[index].co.z for index in mail)
    center_y = -0.00358

    for index in iron:
        vertex = mesh.vertices[index]
        z = vertex.co.z
        t = max(0.0, min(1.0, (z - dome_start) / (iron_top - dome_start)))
        # Source bowl has a conspicuous shoulder flare.  The extra reduction
        # peaks halfway up the dome, preserving a visible point at sprite size.
        radial = 0.90 * (1.0 - 0.06 * sin(pi * t) ** 2)
        vertex.co.x *= radial
        vertex.co.y = center_y + (vertex.co.y - center_y) * radial
        if z > dome_start:
            vertex.co.z = dome_start + (z - dome_start) * 0.88

    for index in mail:
        vertex = mesh.vertices[index]
        t = (mail_top - vertex.co.z) / (mail_top - mail_bottom)
        backness = max(0.0, min(1.0, (vertex.co.y - center_y) / 0.09))
        # The nape needs fuller coverage than the cheek flaps so the head
        # cannot show through from behind after the curtain is shortened.
        radial = 0.90 - 0.05 * t + (0.05 + 0.10 * t) * backness
        vertex.co.x *= radial
        vertex.co.y = center_y + (vertex.co.y - center_y) * radial
        vertex.co.z += 0.006 * (1.0 - t) + 0.045 * t * (1.0 - backness)

    mesh.update()
    helmet["derived_head_fit"] = "narrower bowl, shorter dome and mail curtain"
    helmet["mail_hem_raise_m"] = 0.045
    helmet["dome_height_factor"] = 0.88
    helmet["bowl_radius_factor"] = 0.90
    return helmet

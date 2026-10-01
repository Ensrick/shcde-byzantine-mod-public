"""Crown-only taper against the recorded original mesh, never cumulative."""
import bpy

OBJECT = 'Byzantine_Fitted_Helmet'
BASE_Z = 1.733299970626831
TIP_LIFT = .015
CONE_SHARE = .75


def apply():
    obj = bpy.data.objects[OBJECT]
    assert obj.type == 'MESH' and not obj.modifiers
    assert obj.data.materials[0].name == 'helmet_iron'
    iron = {i for p in obj.data.polygons if p.material_index == 0 for i in p.vertices}
    mail = {i for p in obj.data.polygons if p.material_index == 1 for i in p.vertices}
    assert len(iron) == 481 and len(mail) == 325 and not iron.intersection(mail)
    selected = sorted(i for i in iron if obj.data.vertices[i].co.z > BASE_Z + .00002)
    assert len(selected) == 321
    original = [list(v.co) for v in obj.data.vertices]
    levels = sorted(set(round(obj.data.vertices[i].co.z, 5) for i in selected))
    base = [obj.data.vertices[i].co.copy() for i in iron if abs(obj.data.vertices[i].co.z - BASE_Z) < .00002]
    rx = max(p.x for p in base)
    cy = (max(p.y for p in base) + min(p.y for p in base)) / 2
    ry = (max(p.y for p in base) - min(p.y for p in base)) / 2
    top = max(obj.data.vertices[i].co.z for i in selected)
    before, after = [], []
    for z in levels:
        vertices = [obj.data.vertices[i] for i in selected if abs(obj.data.vertices[i].co.z-z) < .00001]
        old_rx = max(abs(v.co.x) for v in vertices)
        old_cy = (max(v.co.y for v in vertices) + min(v.co.y for v in vertices)) / 2
        old_ry = (max(v.co.y for v in vertices) - min(v.co.y for v in vertices)) / 2
        t = (vertices[0].co.z - BASE_Z) / (top - BASE_Z)
        target_rx = rx*(1-t) + .00131*t
        target_ry = ry*(1-t) + .00153*t
        # Retain the first ring's skull room; ease the taper in above it.
        ease = max(0.0, min(1.0, (t-.10)/.25))
        ease = ease*ease*(3-2*ease)
        share = CONE_SHARE*ease
        new_rx = old_rx*(1-share) + target_rx*share
        new_ry = old_ry*(1-share) + target_ry*share
        new_z = vertices[0].co.z + TIP_LIFT*t
        before.append({'z': z, 'rx': old_rx, 'ry': old_ry, 'cy': old_cy})
        after.append({'z': new_z, 'rx': new_rx, 'ry': new_ry, 'cy': old_cy})
        for vertex in vertices:
            vertex.co.x *= new_rx / old_rx
            vertex.co.y = old_cy + (vertex.co.y-old_cy)*new_ry/old_ry
            vertex.co.z += TIP_LIFT*t
    obj.data.update()
    assert all(list(obj.data.vertices[i].co) == original[i] for i in range(len(original)) if i not in selected)
    return {'object': OBJECT, 'selected_vertices': selected,
            'protected_vertices': len(original)-len(selected),
            'crown_base_local_z': BASE_Z, 'cone_blend': CONE_SHARE,
            'tip_raise_m': TIP_LIFT, 'rings_before': before, 'rings_after': after,
            'lower_taper_ease': 'smooth from normalized crown height 0.10 to 0.35; first ring radial dimensions retained',
            'base_ring': {'z': BASE_Z, 'rx': rx, 'ry': ry, 'cy': cy},
            'band_mail_uvs_materials_parent_and_topology_unchanged': True}

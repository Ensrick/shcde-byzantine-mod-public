"""Convex analytic crown with a snugger iron shell, from the original source."""
import bpy

OBJECT = 'Byzantine_Fitted_Helmet'
BASE_Z = 1.733299970626831
TIP_LIFT = .010
SNUG_SCALE = 1.0
CURVE_POWER = 1.8
LOWER_CURVE = .040
SEAM_CLEARANCE = .001


def apply():
    obj = bpy.data.objects[OBJECT]
    assert obj.type == 'MESH' and not obj.modifiers
    iron = {i for p in obj.data.polygons if p.material_index == 0 for i in p.vertices}
    mail = {i for p in obj.data.polygons if p.material_index == 1 for i in p.vertices}
    assert len(iron) == 481 and len(mail) == 325 and not iron.intersection(mail)
    original = [list(v.co) for v in obj.data.vertices]
    cap_faces = [p for p in obj.data.polygons if p.material_index == 0 and
                 max(obj.data.vertices[i].co.z for i in p.vertices) > BASE_Z+.00002]
    selected = sorted({i for p in cap_faces for i in p.vertices})
    assert len(selected) == 353
    base = [obj.data.vertices[i].co.copy() for i in selected if abs(obj.data.vertices[i].co.z-BASE_Z) < .00002]
    assert len(base) == 32
    rx = max(p.x for p in base)*SNUG_SCALE+SEAM_CLEARANCE
    ry = (max(p.y for p in base)-min(p.y for p in base))/2*SNUG_SCALE+SEAM_CLEARANCE
    cy = (max(p.y for p in base)+min(p.y for p in base))/2
    top = max(obj.data.vertices[i].co.z for i in iron)
    levels = sorted(set(round(obj.data.vertices[i].co.z, 5) for i in iron))
    before, after = [], []
    for z in levels:
        vertices = [obj.data.vertices[i] for i in selected if abs(obj.data.vertices[i].co.z-z) < .00001]
        if not vertices:
            continue
        old_rx = max(abs(v.co.x) for v in vertices)
        old_cy = (max(v.co.y for v in vertices)+min(v.co.y for v in vertices))/2
        old_ry = (max(v.co.y for v in vertices)-min(v.co.y for v in vertices))/2
        t = max(0., (vertices[0].co.z-BASE_Z)/(top-BASE_Z))
        if t > .00002:
            curve = 1-t**CURVE_POWER
            new_rx = .00131*SNUG_SCALE + (rx-.00131*SNUG_SCALE)*curve
            new_ry = .00153*SNUG_SCALE + (ry-.00153*SNUG_SCALE)*curve
            # Convex lower arc supplies skull room without a step/flare.
            lower_arc = LOWER_CURVE*t*(1-t)**5
            new_rx += lower_arc
            new_ry += lower_arc*ry/rx
        else:
            new_rx, new_ry = rx, ry
        new_z = vertices[0].co.z + TIP_LIFT*t
        record = {'z': new_z, 'rx': new_rx, 'ry': new_ry, 'cy': old_cy}
        if z > BASE_Z+.00002:
            before.append({'z': z, 'rx': old_rx, 'ry': old_ry, 'cy': old_cy})
            after.append(record)
        for vertex in vertices:
            vertex.co.x *= new_rx/old_rx
            vertex.co.y = old_cy+(vertex.co.y-old_cy)*new_ry/old_ry
            vertex.co.z = new_z
    obj.data.update()
    assert all(list(obj.data.vertices[i].co) == original[i] for i in range(len(original)) if i not in selected)
    return {'object': OBJECT, 'selected_vertices': selected, 'protected_vertices': len(original)-len(selected),
            'crown_base_local_z': BASE_Z, 'snug_iron_radial_scale': SNUG_SCALE,
            'curve_power': CURVE_POWER, 'lower_curve_coefficient_m': LOWER_CURVE,
            'crown_seam_radial_clearance_m': SEAM_CLEARANCE,
            'profile_equation': 'r(t)=r_tip+(r_base-r_tip)*(1-t**1.8)+0.040*t*(1-t)**5; depth arc scaled by base aspect; negative second derivative for 0<t<=1',
            'tip_raise_m': TIP_LIFT, 'rings_before': before, 'rings_after': after,
            'base_ring': {'z': BASE_Z, 'rx': rx, 'ry': ry, 'cy': cy},
            'mail_uvs_materials_parent_and_topology_unchanged': True,
            'brow_height_unchanged': True}

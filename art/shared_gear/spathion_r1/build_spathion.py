"""Build a reviewable, low-poly 12th-century-informed Byzantine spathion.

Run with Blender 4.4: blender -b --python build_spathion.py
The two root empties define the grip and scabbard-mouth attachment frames.
All geometry remains local to its root; presentation offsets only move roots.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


OUT = Path(__file__).resolve().parent
REVIEW = OUT / "review"
REVIEW.mkdir(exist_ok=True)

# Metres. The reference photographs guide the fittings, not an exact antique replica.
BLADE_BASE = 0.095
BLADE_TIP = 0.875
BLADE_WIDTH = 0.060
BLADE_CURVE_START = 0.760
BLADE_CURVE_HALF_WIDTH = 0.0235
GUARD_Z = 0.075
GRIP_BOTTOM = -0.082
POMMEL_BOTTOM = -0.159
SCABBARD_MOUTH = 0.096
SCABBARD_TIP = 0.898
SCABBARD_STATIONS = [(.094,.035,.010), (.19,.0335,.010),
                     (.32,.0310,.0095), (.50,.0290,.0085),
                     (.67,.0275,.007), (.78,.0260,.0065),
                     (.795,.0255,.006), (.82,.0215,.0055),
                     (.84,.016,.0048), (.86,.0085,.004),
                     (.89,.004,.0025)]


def material(name, color, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = roughness
    return mat


steel = material("01_Polished_steel", (0.46, 0.51, 0.56), 0.92, 0.18)
steel_edge = material("02_Bright_edge", (0.62, 0.66, 0.69), 0.92, 0.16)
brass = material("03_Aged_gilt_brass", (0.48, 0.37, 0.22), 0.88, 0.20)
brass_highlight = material("04_Burnished_brass", (0.60, 0.47, 0.30), 0.88, 0.18)
wood = material("05_Dark_wood_grip", (0.070, 0.022, 0.010), 0.0, 0.61)
leather = material("06_Wine_brown_leather", (0.078, 0.020, 0.024), 0.0, 0.75)
dark_leather = material("07_Suspension_leather", (0.125, 0.052, 0.040), 0.0, 0.72)
blackened_iron = material("08_Blackened_iron_pins", (0.055, 0.055, 0.055), 0.70, 0.46)

# Longitudinal wood figure and minute grain relief. This affects only the grip
# shader; the main silhouette is defined by mesh cross-sections below.
wn = wood.node_tree.nodes
wl = wood.node_tree.links
wc = wn.new("ShaderNodeTexCoord")
wv = wn.new("ShaderNodeVectorMath")
wv.operation = "MULTIPLY"
wv.inputs[1].default_value = (17.0, 17.0, 2.6)
wt = wn.new("ShaderNodeTexNoise")
wt.inputs["Scale"].default_value = 1.0
wt.inputs["Detail"].default_value = 2.0
wr = wn.new("ShaderNodeValToRGB")
wr.color_ramp.elements[0].position = .28
wr.color_ramp.elements[0].color = (.052, .017, .008, 1)
wr.color_ramp.elements[1].position = .72
wr.color_ramp.elements[1].color = (.088, .030, .014, 1)
wb = wn.new("ShaderNodeBump")
wb.inputs["Strength"].default_value = .12
wb.inputs["Distance"].default_value = .0008
wl.new(wc.outputs["Generated"], wv.inputs[0])
wl.new(wv.outputs["Vector"], wt.inputs["Vector"])
wl.new(wt.outputs["Fac"], wr.inputs["Fac"])
wl.new(wr.outputs["Color"], wn.get("Principled BSDF").inputs["Base Color"])
wl.new(wt.outputs["Fac"], wb.inputs["Height"])
wl.new(wb.outputs["Normal"], wn.get("Principled BSDF").inputs["Normal"])

# Slight cast-metal surface variation keeps the fittings from reading as flat
# yellow plastic at close-up. It is too fine to affect the sprite silhouette.
for metal_mat in (brass, brass_highlight):
    mn = metal_mat.node_tree.nodes
    ml = metal_mat.node_tree.links
    mt = mn.new("ShaderNodeTexNoise")
    mt.inputs["Scale"].default_value = 72.0
    mt.inputs["Detail"].default_value = 2.0
    mb = mn.new("ShaderNodeBump")
    mb.inputs["Strength"].default_value = .055
    mb.inputs["Distance"].default_value = .00018
    ml.new(mt.outputs["Fac"], mb.inputs["Height"])
    ml.new(mb.outputs["Normal"], mn.get("Principled BSDF").inputs["Normal"])


def new_mesh(name, verts, faces, mat, parent=None, bevel=0):
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.parent = parent
    if bevel:
        mod = ob.modifiers.new("Small_hand_finished_edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.affect = "EDGES"
        ob.modifiers.new("Weighted_normals", "WEIGHTED_NORMAL")
    return ob


def loft(name, sections, mat, parent=None, smooth=False):
    """Loft polygon rings in XY with explicit height for a smooth controlled taper."""
    count = len(sections[0][1])
    verts = [(x, y, z) for z, ring in sections for x, y in ring]
    faces = [tuple(range(count - 1, -1, -1))]
    for i in range(len(sections) - 1):
        for j in range(count):
            k = (j + 1) % count
            faces.append((i * count + j, i * count + k,
                          (i + 1) * count + k, (i + 1) * count + j))
    faces.append(tuple((len(sections) - 1) * count + j for j in range(count)))
    ob = new_mesh(name, verts, faces, mat, parent)
    if smooth:
        for polygon in ob.data.polygons:
            polygon.use_smooth = len(polygon.vertices) == 4
    return ob


def flat_oval(w, d):
    # Narrow-depth ellipse: smooth outside but still flattened like a wood-core
    # sheath rather than a round tube.
    return [(w*math.cos(2*math.pi*i/16), d*math.sin(2*math.pi*i/16))
            for i in range(16)]


def rounded_oval(w, d, sides=12):
    return [(w * math.cos(2*math.pi*i/sides),
             d * math.sin(2*math.pi*i/sides)) for i in range(sides)]


def softened_rectangle(w, d, sides=16, exponent=3.8):
    """Rounded-rectangle ring: exponent 2 is an ellipse; 4 is softly squared."""
    def signed_power(value):
        return math.copysign(abs(value)**(2/exponent), value)
    return [(w*signed_power(math.cos(2*math.pi*i/sides)),
             d*signed_power(math.sin(2*math.pi*i/sides)))
            for i in range(sides)]


def cubic_hermite(a, b, da, db, distance, t):
    """C1 interpolation for a profile radius with derivatives per metre."""
    h00 = 2*t**3 - 3*t**2 + 1
    h10 = t**3 - 2*t**2 + t
    h01 = -2*t**3 + 3*t**2
    h11 = t**3 - t**2
    return h00*a + h10*distance*da + h01*b + h11*distance*db


def smooth_profile(control, steps=3):
    """Sample a rounded longitudinal profile without angular ring transitions."""
    def slope(i, coordinate):
        before = control[max(i-1, 0)]
        after = control[min(i+1, len(control)-1)]
        return ((after[coordinate] - before[coordinate]) /
                (after[0] - before[0]))
    result = []
    for i in range(len(control)-1):
        a, b = control[i], control[i+1]
        distance = b[0]-a[0]
        for k in range(steps):
            t = k/steps
            z = a[0] + distance*t
            w = cubic_hermite(a[1], b[1], slope(i,1), slope(i+1,1), distance,t)
            d = cubic_hermite(a[2], b[2], slope(i,2), slope(i+1,2), distance,t)
            result.append((z,w,d))
    result.append(control[-1])
    return result


def blade_half_width_at(z):
    """Continuous outline: gentle triangular sides, then a late curved point."""
    slope = (BLADE_CURVE_HALF_WIDTH-BLADE_WIDTH/2) / (BLADE_CURVE_START-BLADE_BASE)
    if z <= BLADE_CURVE_START:
        return BLADE_WIDTH/2 + slope*(z-BLADE_BASE)
    distance = BLADE_TIP-BLADE_CURVE_START
    t = (z-BLADE_CURVE_START)/distance
    return cubic_hermite(BLADE_CURVE_HALF_WIDTH,.00035,slope,-.35,distance,t)


def sheath_half_width_at(z):
    for (az,aw,_),(bz,bw,_) in zip(SCABBARD_STATIONS,SCABBARD_STATIONS[1:]):
        if z <= bz:
            t = (z-az)/(bz-az)
            return aw+(bw-aw)*t
    return SCABBARD_STATIONS[-1][1]


def continuous_hilt(parent, prefix):
    """One continuous mesh: softly squared tapered pommel, convex oval palm."""
    controls = [
        # Broad rounded-square butt and stepped lip, then a tapering riveted sleeve.
        (-.159,.0215,.0140), (-.157,.0232,.0150),
        (-.153,.0238,.0155), (-.149,.0236,.0153),
        (-.145,.0216,.0140), (-.141,.0228,.0148),
        (-.137,.0222,.0145), (-.123,.0218,.0142),
        (-.104,.0215,.0139), (-.082,.0220,.0141),
        # Convex wood grip: full in the palm and still substantial by the guard.
        (-.061,.0235,.0150), (-.020,.0250,.0158), (.013,.0246,.0157),
        (.041,.0235,.0150), (.053,.0234,.0149),
        (.062,.0232,.0148), (.069,.0230,.0146),
        (.076,.0228,.0144)
    ]
    assert max(w for z,w,_ in controls if -.082 <= z < .053) > \
           max(w for z,w,_ in controls if z < -.082)
    assert max(w for z,w,_ in controls if z <= -.149) > \
           max(w for z,w,_ in controls if -.123 <= z <= -.082)
    profile = smooth_profile(controls)
    sides = 16
    def ring(z,w,d):
        # Transition from the pommel's softened square to the palm's oval;
        # one shared mesh avoids any disconnected collar or grip seam.
        t = min(1.0,max(0.0,(z+.090)/.030))
        return softened_rectangle(w,d,sides,3.8+(2.15-3.8)*t)
    verts = [(x,y,z) for z,w,d in profile for x,y in ring(z,w,d)]
    faces = [tuple(range(sides-1,-1,-1))]
    material_indices = [1]
    for i in range(len(profile)-1):
        zmid = (profile[i][0]+profile[i+1][0])/2
        mat = 1 if zmid < -.082 or zmid >= .069 else 0
        for j in range(sides):
            faces.append((i*sides+j, i*sides+(j+1)%sides,
                          (i+1)*sides+(j+1)%sides, (i+1)*sides+j))
            material_indices.append(mat)
    faces.append(tuple((len(profile)-1)*sides+j for j in range(sides)))
    material_indices.append(1)
    mesh = bpy.data.meshes.new(prefix + "_continuous_hilt_mesh")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mesh.materials.append(wood)
    mesh.materials.append(brass_highlight)
    for face,mat in zip(mesh.polygons,material_indices):
        face.material_index = mat
        face.use_smooth = len(face.vertices) == 4
    ob = bpy.data.objects.new(prefix + "_Continuous_rounded_grip_and_pommel",mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    for n,z in enumerate((-.108,-.132), start=1):
        for face in (-1,1):
            sphere(prefix + f"_Pommel_rivet_{n}_{face}", .0024,
                   (0,face*.0131,z), blackened_iron, parent)
    return ob


def cube(name, scale, loc, mat, parent, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    ob.parent = parent
    if bevel:
        mod = ob.modifiers.new("Hand_finished_edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        ob.modifiers.new("Weighted_normals", "WEIGHTED_NORMAL")
    return ob


def cylinder(name, radius, depth, loc, mat, parent, vertices=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(mat)
    ob.parent = parent
    return ob


def sphere(name, radius, loc, mat, parent):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6,
                                         radius=radius, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(mat)
    ob.parent = parent
    return ob


def torus(name, major, minor, loc, mat, parent, rotation=None):
    bpy.ops.mesh.primitive_torus_add(major_segments=16, minor_segments=6,
                                    location=loc, major_radius=major,
                                    minor_radius=minor)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(mat)
    ob.parent = parent
    if rotation:
        ob.rotation_euler = rotation
    return ob


def root(name, location):
    ob = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(ob)
    ob.location = location
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = .06
    return ob


def blade(root_ob, prefix):
    # Four vertices per station: each face rises uninterrupted from a cutting
    # edge to the centre ridge. The front and back are exact mirror bevels,
    # with no broad planar strip down the middle of either face.
    sections = []
    # A gentle triangular taper retains width through most of the blade.
    # Only the final 115 mm curves inward more strongly to a sharp fighting tip;
    # the photographed replica's slightly blunt point is not copied.
    for k in range(9):
        t = k/8
        z = BLADE_BASE + (BLADE_CURVE_START-BLADE_BASE)*t
        half_width = blade_half_width_at(z)
        thickness = .0042 + (.0017-.0042)*t
        sections.append((z, [(-half_width, 0), (0, -thickness),
                             (half_width, 0), (0, thickness)]))
    tip_distance = BLADE_TIP-BLADE_CURVE_START
    for k in range(1,7):
        t = k/6
        z = BLADE_CURVE_START + tip_distance*t
        half_width = blade_half_width_at(z)
        thickness = cubic_hermite(.0017,.00010,-.0018,-.012,tip_distance,t)
        sections.append((z, [(-half_width, 0), (0, -thickness),
                             (half_width, 0), (0, thickness)]))
    return loft(prefix + "_Straight_double_edged_blade", sections, steel, root_ob)


def guard_and_hilt(parent, prefix):
    # Compact and straight in silhouette. The cast bar has an oval section,
    # mild distal taper, and tiny stepped finials inspired by the close-up.
    quillon_stations = [(-.075,.075,.0045),(-.058,.075,.0056),
                        (-.032,.075,.0072),(0,.075,.008),
                        (.032,.075,.0072),(.058,.075,.0056),(.075,.075,.0045)]
    vertices = []
    for x, zc, radius in quillon_stations:
        for k in range(8):
            a = 2 * math.pi * k / 8
            vertices.append((x, math.cos(a)*radius*.82,
                             zc + math.sin(a)*radius*.88))
    faces = [tuple(range(7,-1,-1))]
    for i in range(len(quillon_stations)-1):
        for k in range(8):
            faces.append((i*8+k,i*8+(k+1)%8,(i+1)*8+(k+1)%8,(i+1)*8+k))
    faces.append(tuple((len(quillon_stations)-1)*8+k for k in range(8)))
    guard = new_mesh(prefix + "_Short_straight_quillons", vertices, faces, brass, parent)
    for side in (-1, 1):
        finial = cylinder(prefix + ("_Left" if side < 0 else "_Right") + "_quillon_finial",
                          .0053, .012, (side*.078,0,.075), brass_highlight, parent, 12)
        finial.rotation_euler[1] = math.pi/2
        collar = cylinder(prefix + ("_Left" if side < 0 else "_Right") + "_finial_collar",
                          .0061, .0025, (side*.070,0,.075), brass_highlight, parent, 12)
        collar.rotation_euler[1] = math.pi/2
    # The blade-mounted cuff overhangs the scabbard mouth like a fitted lid.
    # Its lower rim touches the guard; its upper rim overlaps blade and sheath.
    loft(prefix + "_Blade_base_cuff", [
        (.077, rounded_oval(.036,.0105,20)),
        (.085, rounded_oval(.040,.0130,20)),
        (.098, rounded_oval(.040,.0130,20)),
        (.102, rounded_oval(.038,.0115,20))
    ], brass_highlight, parent, smooth=True)
    continuous_hilt(parent,prefix)
    return guard


def scabbard(parent, prefix):
    # Cross-sections account for the steel and thin wood/leather walls; near-tip
    # taper preserves a snug fit and an oval mouth rather than a round tube.
    loft(prefix + "_Leather_over_wood_core",
         [(z, flat_oval(w,d)) for z,w,d in SCABBARD_STATIONS],
         leather, parent, smooth=True)
    # No metal mouth cap on the sheath: the sword's broader cuff closes it.
    loft(prefix + "_Brass_chape", [
        (.858, flat_oval(.010,.005)), (.883, flat_oval(.007,.004)),
        (.898, flat_oval(.004,.0028))
    ], brass, parent, smooth=True)
    # Two modest suspension mounts; the upper one carries the baldric loop.
    for label, z, width in [("Upper", .183, .032), ("Lower", .596, .026)]:
        loft(prefix + f"_{label}_brass_suspension_band", [
            (z-.011, flat_oval(width + .002,.012)),
            (z+.011, flat_oval(width + .002,.012))
        ], brass, parent, smooth=True)
        torus(prefix + f"_{label}_suspension_ring", .014, .003,
              (.042, 0, z), brass_highlight, parent,
              rotation=(1.57079632679,0,0))
    # Small leather hanger from the upper locket; may be removed for unit belts.
    cube(prefix + "_Upper_leather_hanger", (.009,.004,.052),
         (.041,0,.153), dark_leather, parent, .001)


def area(name, location, power, color, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = color
    data.shape = "DISK"
    data.size = size
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    ob.location = location
    ob.rotation_euler = (Vector((0, 0, .36)) - ob.location).to_track_quat("-Z", "Y").to_euler()


def camera(name, loc, target, ortho):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho
    return cam


def render(name, loc, target, ortho=1.29, resolution=(1200,1200), samples=48,
           hidden_parent=None):
    cam = camera("Camera_" + name, loc, target, ortho)
    hidden = [(ob, ob.hide_render) for ob in bpy.data.objects
              if ob.parent == hidden_parent] if hidden_parent else []
    for ob, _ in hidden:
        ob.hide_render = True
    scene = bpy.context.scene
    bpy.context.scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.render.filepath = str(REVIEW / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    for ob, was_hidden in hidden:
        ob.hide_render = was_hidden
    bpy.data.objects.remove(cam, do_unlink=True)


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    # The real exported asset roots remain at the grip origin in their own frame;
    # scene positions just make the unsheathed/sheath pairing reviewable.
    drawn = root("SPATHION_DRAWN__grip_origin", (-.20, 0, 0))
    sheathed = root("SPATHION_SHEATHED__mouth_grip_origin", (.20, 0, 0))
    blade(drawn, "Drawn")
    guard_and_hilt(drawn, "Drawn")
    guard_and_hilt(sheathed, "Sheathed")
    scabbard(sheathed, "Sheathed")
    bpy.context.scene.render.engine = "CYCLES"
    bpy.context.scene.cycles.device = "CPU"
    bpy.context.scene.render.image_settings.file_format = "PNG"
    bpy.context.scene.render.film_transparent = True
    bpy.context.scene.render.image_settings.color_mode = "RGBA"
    bpy.context.scene.view_settings.view_transform = "AgX"
    bpy.context.scene.view_settings.look = "AgX - Medium High Contrast"
    bpy.context.scene.world.color = (.33,.33,.33)
    area("Large_softbox_key", (-1.1,-1.7,1.5), 120, (1,.93,.82), 1.5)
    area("Cool_edge_fill", (1.3,.9,1.1), 85, (.78,.87,1), 1.3)
    area("Front_bounce", (0,-2.1,.1), 40, (1,1,1), 1.7)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "byzantine_spathion_r1.blend"))
    render("front", (0,-3,.34), (0,0,.34))
    render("three_quarter", (1.6,-2.8,.65), (0,0,.36))
    render("profile", (3,-.01,.34), (0,0,.34))
    render("drawn_side_90", (3,0,.34), (-.20,0,.34), hidden_parent=sheathed)
    render("drawn_side_hilt_90", (1.6,0,-.005), (-.20,0,-.005), .43,
           resolution=(1000,1200), samples=64, hidden_parent=sheathed)
    render("tip_front_closeup", (-.20,-1.8,.78), (-.20,0,.78), .22,
           resolution=(1000,1200), samples=64, hidden_parent=sheathed)
    render("hilt_and_cuff", (.18,-1.6,.05), (-.20,0,-.005), .43,
           resolution=(1000,1200), samples=64)
    render("grip_pommel_oblique", (.9,-1.1,-.07), (-.20,0,-.065), .29,
           resolution=(1000,1200), samples=64, hidden_parent=sheathed)
    render("sheathed_lid", (.58,-1.6,.09), (.20,0,.045), .46,
           resolution=(1000,1200), samples=64)
    render("sprite_readability", (1.5,-2.7,.6), (0,0,.36), 1.30,
           resolution=(180,180), samples=80)
    joins = {
        "hilt_into_guard_m": .076 - (.075 - .008*.88),
        "lid_into_guard_m": (.075 + .008*.88) - .077,
        "lid_over_sheath_m": .102 - .094,
        "lid_overhang_each_side_m": .040 - .035,
    }
    assert all(value > 0 for value in joins.values()), joins
    sheath_clearance = min(sheath_half_width_at(BLADE_BASE+k*.001)-
                          blade_half_width_at(BLADE_BASE+k*.001)
                          for k in range(781))
    assert sheath_clearance >= .0015, sheath_clearance
    report = {
        "units": "metres", "axis": "+Z blade/tip, +Y cutting edge",
        "root_frames": [drawn.name, sheathed.name],
        "overall_length_m": BLADE_TIP - POMMEL_BOTTOM,
        "blade_exposed_length_m": BLADE_TIP - BLADE_BASE,
        "blade_base_width_m": BLADE_WIDTH,
        "blade_curve_start_m": BLADE_CURVE_START,
        "blade_curve_length_m": BLADE_TIP-BLADE_CURVE_START,
        "guard_span_m": .158,
        "scabbard_length_m": SCABBARD_TIP - SCABBARD_MOUTH,
        "object_count": len([o for o in bpy.data.objects if o.type == "MESH"]),
        "triangle_count": sum(len(p.vertices)-2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons),
        "measured_join_overlaps": joins,
        "minimum_sampled_sheath_side_clearance_m": sheath_clearance,
        "review_state": "CANDIDATE; author 3D review pending; not installed"
    }
    (OUT / "dimensions.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("SPATHION_RESULT " + json.dumps(report))


if __name__ == "__main__":
    main()

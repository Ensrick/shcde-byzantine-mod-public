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
GUARD_Z = 0.075
GRIP_BOTTOM = -0.082
POMMEL_BOTTOM = -0.155
SCABBARD_MOUTH = 0.096
SCABBARD_TIP = 0.898


def material(name, color, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = roughness
    return mat


steel = material("01_Polished_steel", (0.67, 0.72, 0.75), 0.92, 0.24)
steel_edge = material("02_Bright_edge", (0.79, 0.83, 0.84), 0.92, 0.20)
brass = material("03_Aged_gilt_brass", (0.29, 0.18, 0.055), 0.77, 0.34)
brass_highlight = material("04_Burnished_brass", (0.39, 0.25, 0.085), 0.74, 0.34)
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


def loft(name, sections, mat, parent=None):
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
    return new_mesh(name, verts, faces, mat, parent)


def flat_oval(w, d):
    # A flattened eight-sided oval reads like a wooden-core scabbard, not a pipe.
    return [(-w * .66, -d), (-w, -d * .5), (-w, d * .5),
            (-w * .66, d), (w * .66, d), (w, d * .5),
            (w, -d * .5), (w * .66, -d)]


def rounded_oval(w, d, sides=12):
    return [(w * math.cos(2*math.pi*i/sides),
             d * math.sin(2*math.pi*i/sides)) for i in range(sides)]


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
    for z, half_width, thickness in [
        (BLADE_BASE, .030, .0042), (.17, .028, .0040),
        (.32, .026, .0037), (.50, .0225, .00325),
        (.67, .0175, .00265), (.75, .0135, .00215),
        (.82, .0085, .00155), (.858, .0045, .0009),
        (BLADE_TIP, .0015, .0003)
    ]:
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
    # A narrow flat blade-base cuff; the broad triangular block/yoke is gone.
    loft(prefix + "_Blade_base_cuff", [
        (.085, flat_oval(.030, .006)),
        (.100, flat_oval(.029, .006))
    ], brass_highlight, parent)
    # Hand-sized ovoid grip, slightly swollen through the palm; reddish-brown
    # wood with the long grain seen in the photographic close-up.
    loft(prefix + "_Oval_wood_grip", [
        (GRIP_BOTTOM, rounded_oval(.0160, .0115)),
        (-.055, rounded_oval(.0170, .0125)),
        (.005, rounded_oval(.0180, .0130)),
        (.041, rounded_oval(.0160, .0115)),
        (.053, rounded_oval(.0150, .0105))
    ], wood, parent)
    loft(prefix + "_Grip_top_ferrule", [
        (.051, rounded_oval(.0175, .0125)),
        (.068, rounded_oval(.0175, .0125))
    ], brass, parent)
    # A slim but substantial riveted terminal sleeve, flattened rectangular in
    # front rather than the former flared cone or spherical pommel.
    loft(prefix + "_Riveted_metal_pommel_sleeve", [
        (-.149, flat_oval(.0200, .012)),
        (-.137, flat_oval(.0200, .012)),
        (-.103, flat_oval(.0170, .011)),
        (-.081, flat_oval(.0165, .011))
    ], brass_highlight, parent)
    cube(prefix + "_Flat_butt_cap", (.043,.026,.009),
         (0,0,-.151), brass_highlight, parent, .002)
    for n,z in enumerate((-.108,-.132), start=1):
        sphere(prefix + f"_Pommel_rivet_{n}", .0028,
               (0,-.0126,z), blackened_iron, parent)
    return guard


def scabbard(parent, prefix):
    # Cross-sections account for the steel and thin wood/leather walls; near-tip
    # taper preserves a snug fit and an oval mouth rather than a round tube.
    stations = [(.094,.034,.010), (.19,.032,.010), (.32,.029,.0095),
                (.50,.025,.0085), (.67,.020,.007), (.77,.016,.006),
                (.86,.008,.004), (.89,.004,.0025)]
    loft(prefix + "_Leather_over_wood_core",
         [(z, flat_oval(w,d)) for z,w,d in stations], leather, parent)
    # A narrow, nearly flush scabbard mouth cuff and a separate end chape.
    loft(prefix + "_Brass_mouth_cuff_locket", [
        (.087, flat_oval(.034,.011)), (.107, flat_oval(.034,.011))
    ], brass_highlight, parent)
    loft(prefix + "_Brass_chape", [
        (.858, flat_oval(.010,.005)), (.883, flat_oval(.007,.004)),
        (.898, flat_oval(.004,.0028))
    ], brass, parent)
    # Two modest suspension mounts; the upper one carries the baldric loop.
    for label, z, width in [("Upper", .183, .032), ("Lower", .596, .022)]:
        loft(prefix + f"_{label}_brass_suspension_band", [
            (z-.011, flat_oval(width + .002,.012)),
            (z+.011, flat_oval(width + .002,.012))
        ], brass, parent)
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


def render(name, loc, target, ortho=1.29, resolution=(1200,1200), samples=48):
    cam = camera("Camera_" + name, loc, target, ortho)
    scene = bpy.context.scene
    bpy.context.scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.render.filepath = str(REVIEW / (name + ".png"))
    bpy.ops.render.render(write_still=True)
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
    render("hilt_and_cuff", (.18,-1.6,.05), (-.20,0,-.005), .43,
           resolution=(1000,1200), samples=64)
    render("sprite_readability", (1.5,-2.7,.6), (0,0,.36), 1.30,
           resolution=(180,180), samples=80)
    report = {
        "units": "metres", "axis": "+Z blade/tip, +Y cutting edge",
        "root_frames": [drawn.name, sheathed.name],
        "overall_length_m": BLADE_TIP - POMMEL_BOTTOM,
        "blade_exposed_length_m": BLADE_TIP - BLADE_BASE,
        "blade_base_width_m": BLADE_WIDTH,
        "guard_span_m": .158,
        "scabbard_length_m": SCABBARD_TIP - SCABBARD_MOUTH,
        "object_count": len([o for o in bpy.data.objects if o.type == "MESH"]),
        "triangle_count": sum(len(p.vertices)-2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons),
        "review_state": "CANDIDATE; author 3D review pending; not installed"
    }
    (OUT / "dimensions.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("SPATHION_RESULT " + json.dumps(report))


if __name__ == "__main__":
    main()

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
BLADE_WIDTH = 0.054
GUARD_Z = 0.075
GRIP_BOTTOM = -0.082
POMMEL_BOTTOM = -0.147
SCABBARD_MOUTH = 0.096
SCABBARD_TIP = 0.894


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
brass_highlight = material("04_Burnished_brass", (0.46, 0.29, 0.09), 0.77, 0.28)
wood = material("05_Dark_wood_grip", (0.10, 0.040, 0.018), 0.0, 0.62)
leather = material("06_Wine_brown_leather", (0.078, 0.020, 0.024), 0.0, 0.75)
dark_leather = material("07_Suspension_leather", (0.125, 0.052, 0.040), 0.0, 0.72)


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
    # Six vertices per station: sharp edges, subtly convex/lenticular face and
    # a narrow centre. No excessive fuller geometry at game sprite size.
    sections = []
    for z, half_width, thickness in [
        (BLADE_BASE, .027, .0042), (.17, .027, .0041),
        (.50, .026, .0036), (.75, .023, .0028),
        (.825, .017, .0022), (.858, .010, .0015),
        (BLADE_TIP, .0035, .0007)
    ]:
        sections.append((z, [(-half_width, 0), (-half_width * .32, -thickness),
                             (half_width * .32, -thickness), (half_width, 0),
                             (half_width * .32, thickness),
                             (-half_width * .32, thickness)]))
    return loft(prefix + "_Straight_double_edged_blade", sections, steel, root_ob)


def guard_and_hilt(parent, prefix):
    # Low cruciform quillons are better attested for the late 11th/12th century
    # than the much longer earlier Byzantine cast sleeve guards. The collar here
    # is a restrained visual adaptation of the provided reference.
    # Quillons sweep gently toward the blade and taper toward capped finials.
    # Four-sided controls give an intentional forged, not ruler-straight, profile.
    quillon_stations = [(-.092,.101,.0045),(-.075,.088,.0055),
                        (-.045,.075,.0075),(0,.074,.011),
                        (.045,.075,.0075),(.075,.088,.0055),(.092,.101,.0045)]
    vertices = []
    for x, zc, radius in quillon_stations:
        for k in range(8):
            a = 2 * math.pi * k / 8
            vertices.append((x, math.cos(a)*radius*1.15,
                             zc + math.sin(a)*radius))
    faces = [tuple(range(7,-1,-1))]
    for i in range(len(quillon_stations)-1):
        for k in range(8):
            faces.append((i*8+k,i*8+(k+1)%8,(i+1)*8+(k+1)%8,(i+1)*8+k))
    faces.append(tuple((len(quillon_stations)-1)*8+k for k in range(8)))
    guard = new_mesh(prefix + "_Short_swept_quillons", vertices, faces, brass, parent)
    for side in (-1, 1):
        cylinder(prefix + ("_Left" if side < 0 else "_Right") + "_quillon_finial",
                 .0055, .010, (side*.096,0,.103), brass_highlight, parent, 10)
    # A shallow brass cuff shelters the blade's shoulders and seats the mouth.
    loft(prefix + "_Blade_base_cuff", [
        (.083, flat_oval(.026, .0075)),
        (.105, flat_oval(.025, .007)),
        (.118, flat_oval(.020, .005))
    ], brass_highlight, parent)
    for y in (-.012,.012):
        new_mesh(prefix + ("_Front" if y < 0 else "_Back") + "_guard_yoke",
                 [(-.021,y,.071),(.021,y,.071),(0,y,.045)],
                 [(0,1,2)], brass, parent)
    # Rigid one-hand wooden grip, 11.5 cm, oval rather than cylindrical.
    loft(prefix + "_Oval_wood_grip", [
        (GRIP_BOTTOM, flat_oval(.012, .010)),
        (-.055, flat_oval(.013, .010)),
        (.032, flat_oval(.012, .010)),
        (.053, flat_oval(.011, .009))
    ], wood, parent)
    cylinder(prefix + "_Grip_top_ferrule", .014, .011, (0,0,.049), brass, parent)
    cylinder(prefix + "_Grip_lower_ferrule", .014, .011, (0,0,-.083), brass, parent)
    # Reference has a long, slim brass end sleeve with a flattened butt cap.
    loft(prefix + "_Three_lobed_pommel", [
        (-.144, flat_oval(.020, .011)),
        (-.138, flat_oval(.020, .012)),
        (-.122, flat_oval(.018, .012)),
        (-.091, flat_oval(.014, .010))
    ], brass_highlight, parent)
    cube(prefix + "_Flat_butt_cap", (.042,.025,.009),
         (0,0,-.144), brass_highlight, parent, .002)
    cylinder(prefix + "_Pommel_peen", .006, .004, (0,0,-.148), brass, parent)
    return guard


def scabbard(parent, prefix):
    # Cross-sections account for the steel and thin wood/leather walls; near-tip
    # taper preserves a snug fit and an oval mouth rather than a round tube.
    stations = [(.094,.032,.010), (.19,.032,.010), (.50,.029,.009),
                (.77,.022,.007), (.86,.015,.005), (.89,.009,.004)]
    loft(prefix + "_Leather_over_wood_core",
         [(z, flat_oval(w,d)) for z,w,d in stations], leather, parent)
    # Locket and chape are real encircling caps, not decal strips.
    loft(prefix + "_Brass_mouth_cuff_locket", [
        (.086, flat_oval(.035,.012)), (.098, flat_oval(.035,.012)),
        (.140, flat_oval(.034,.011))
    ], brass_highlight, parent)
    loft(prefix + "_Brass_chape", [
        (.858, flat_oval(.017,.007)), (.883, flat_oval(.012,.005)),
        (.898, flat_oval(.007,.004))
    ], brass, parent)
    # Two modest suspension mounts; the upper one carries the baldric loop.
    for label, z, width in [("Upper", .183, .033), ("Lower", .596, .027)]:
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
    # The two loose S-appliques are visible on the photographic scabbard. Keep
    # them separate so an individual unit can omit them at low sprite resolution.
    for n, (z0,z1) in enumerate(((.236,.520),(.625,.818)), start=1):
        crv = bpy.data.curves.new(f"{prefix}_Optional_S_applique_{n}_curve", "CURVE")
        crv.dimensions = "3D"
        crv.resolution_u = 8
        crv.bevel_resolution = 2
        crv.bevel_depth = .0017
        path = crv.splines.new("BEZIER")
        # Start with a lower open hook, cross the centre, finish with an upper
        # counter-curled hook, following the reference's two opposing volutes.
        controls = [(-.011,.085),(-.015,.050),(-.007,.020),
                    (.010,.021),(.015,.048),(.004,.100),
                    (-.013,.53),(-.015,.70),(.006,.96),
                    (.014,.97),(.014,.88)]
        path.bezier_points.add(len(controls)-1)
        for pt, (x,t) in zip(path.bezier_points, controls):
            pt.co = (x, -.0115, z0 + (z1-z0)*t)
            pt.handle_left_type = "AUTO"
            pt.handle_right_type = "AUTO"
        obj = bpy.data.objects.new(f"{prefix}_Optional_S_applique_{n}", crv)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(brass)
        obj.parent = parent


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
    render("hilt_and_cuff", (.48,-1.6,.10), (0,0,.05), .48,
           resolution=(1200,850), samples=64)
    render("sprite_readability", (1.5,-2.7,.6), (0,0,.36), 1.30,
           resolution=(180,180), samples=80)
    report = {
        "units": "metres", "axis": "+Z blade/tip, +Y cutting edge",
        "root_frames": [drawn.name, sheathed.name],
        "overall_length_m": BLADE_TIP - POMMEL_BOTTOM,
        "blade_exposed_length_m": BLADE_TIP - BLADE_BASE,
        "blade_base_width_m": BLADE_WIDTH,
        "guard_span_m": .192,
        "scabbard_length_m": SCABBARD_TIP - SCABBARD_MOUTH,
        "object_count": len([o for o in bpy.data.objects if o.type == "MESH"]),
        "triangle_count": sum(len(p.vertices)-2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons),
        "review_state": "CANDIDATE; author 3D review pending; not installed"
    }
    (OUT / "dimensions.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("SPATHION_RESULT " + json.dumps(report))


if __name__ == "__main__":
    main()

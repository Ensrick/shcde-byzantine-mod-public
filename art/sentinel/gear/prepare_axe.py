"""Sentinel gear: frame the author's hand axe, "Basic Medieval Axe" by iedalton (Sketchfab, CC BY 4.0; gear/NOTES.md), as
Sol's hand axe (art/sentinel/build_sentinel.hand_axe), and save it as one mesh to
art/sentinel/gear/_source/prepared/basic_medieval_axe.blend with its measurements in basic_medieval_axe.json. Nothing
written here is committed (the download stays out of git, as the other downloaded models do).

Run from the repository root, in an empty scene (the download's COLLADA is imported here, once per run):
  pwsh -File art/sentinel/gear/run_blender.ps1 -Script art/sentinel/gear/prepare_axe.py -Tag prepare_axe

The download (basic-medieval-axe.zip, extracted to gear/_source/axe/) holds source/model.zip with model/model.dae, three
parts: the haft (wood), a leather grip wrap over its lower third, and the steel (the head, its four rivets and the butt
knob), in a box 2.0 units tall.

- Scale: uniform, to 0.80 m from the butt knob to the head's top (the horn), Sol's hand axe's length.
- Frame, as Sol's hand axe's: the fist's grip point at the origin, 0.14 m above the butt, on the haft's axis; +Z along
  the haft to the head; +X toward the edge, in the blade's plane.
- Grip: the leather wrap made round, 31 mm across, over its whole length (the size on which the B3 power grip passes
  art/tools/grip_enclosure.py's gate), the wood core inside it in proportion; above the wrap the haft eases back to
  its own section over GRIP["ease"]. The butt knob and the head are not changed.
- Materials: flat colours, the medians of the download's own albedo textures (Workbench shows no texture maps at
  sprite scale); the steel metallic 0.9, roughness 0.35, for the atlas's Cycles renders.
"""

import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

GEAR = Path(__file__).resolve().parent
SRC = GEAR / "_source" / "axe" / "source" / "model" / "model" / "model.dae"
OUT = GEAR / "_source" / "prepared"
KEY = "basic_medieval_axe"
SOURCE = {"title": "Basic Medieval Axe", "author": "iedalton",
          "url": "https://sketchfab.com/3d-models/basic-medieval-axe-70cb38e6c10d492896218f0886dcd263",
          "designer": "https://sketchfab.com/iedalton", "licence": "CC BY 4.0",
          "licence_url": "http://creativecommons.org/licenses/by/4.0/", "file": "basic-medieval-axe.zip"}
LENGTH = 0.80              # m, butt to the head's top: Sol's hand axe (-0.14 to 0.66)
GRIP_Z = 0.14              # m above the butt: Sol's fist
GRIP = {"radius": 0.0155, "ease": 0.08}
# the download's albedo textures' median sRGB colours (the texels they cover)
COLOURS = {"Wood": (0.616, 0.408, 0.278), "Steel": (0.396, 0.412, 0.427), "Leather": (0.416, 0.314, 0.255)}
SHINE = {"Wood": (0.0, 0.7), "Steel": (0.9, 0.35), "Leather": (0.0, 0.75)}     # metallic, roughness


def srgb_to_linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def co(me):
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def material_vertices(me, name):
    index = [m.name for m in me.materials].index(name)
    return np.unique([v for p in me.polygons if p.material_index == index for v in p.vertices]).astype(np.int64)


def flat_material(part):
    mat = bpy.data.materials.new(f"sentinel_axe_{part.lower()}")
    lin = srgb_to_linear(COLOURS[part])
    metallic, roughness = SHINE[part]
    mat.diffuse_color = (*lin, 1.0)
    mat.metallic, mat.roughness = metallic, roughness
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    mat["gear_model"] = KEY
    return mat


def joined():
    """The download's three parts as one mesh in world space, a material slot each (Wood, Steel, Leather)."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.collada_import(filepath=str(SRC))
    parts = [o for o in bpy.data.objects if o.type == "MESH"]
    names = ["Wood", "Steel", "Leather"]
    me = bpy.data.meshes.new("Sentinel_Gear_Hand_Axe_Mesh")
    verts, faces, mids = [], [], []
    for o in parts:
        name = o.data.materials[0].name
        base = len(verts)
        verts += [tuple(o.matrix_world @ v.co) for v in o.data.vertices]
        for p in o.data.polygons:
            faces.append([base + i for i in p.vertices])
            mids.append(names.index(name))
    me.from_pydata(verts, [], faces)
    me.update()
    for n in names:
        me.materials.append(flat_material(n))
    me.polygons.foreach_set("material_index", np.array(mids, dtype=np.int32))
    for o in parts:
        bpy.data.objects.remove(o, do_unlink=True)
    return me, len(faces)


def main():
    me, n_faces = joined()
    P = co(me)
    wood, leather, steel = (P[material_vertices(me, f"sentinel_axe_{n}")] for n in ("wood", "leather", "steel"))
    # the haft's axis: the middle of the wood's section, which runs straight along the model's Z
    lower = wood[(wood[:, 2] > wood[:, 2].min() + 0.1) & (wood[:, 2] < 0.4)]
    axis = np.array([(lower[:, 0].min() + lower[:, 0].max()) / 2, (lower[:, 1].min() + lower[:, 1].max()) / 2])
    z_butt, z_top = float(P[:, 2].min()), float(P[:, 2].max())
    s = LENGTH / (z_top - z_butt)
    grip_z = z_butt + GRIP_Z / s
    # the edge: the steel furthest from the haft (the model's -Y), turned to +X
    turn = Matrix.Rotation(np.pi / 2 if steel[np.argmax(np.abs(steel[:, 1] - axis[1])), 1] < axis[1] else -np.pi / 2, 4, "Z")
    to_sol = turn @ Matrix.Scale(s, 4) @ Matrix.Translation((-axis[0], -axis[1], -grip_z))
    me.transform(to_sol)
    P = co(me)
    before = {}
    # the grip: the leather made round about the axis (z along the haft, the fist at 0); the wood inside it with it,
    # and the haft above the wrap easing back to its own section
    ids_l = material_vertices(me, "sentinel_axe_leather")
    ids_w = material_vertices(me, "sentinel_axe_wood")
    L = P[ids_l]
    z_lo, z_hi = float(L[:, 2].min()), float(L[:, 2].max())
    outer = [tuple(p.vertices) for p in me.polygons
             if me.materials[p.material_index].name in ("sentinel_axe_leather", "sentinel_axe_wood")
             and np.dot(np.array(p.center)[:2], np.array(p.normal)[:2]) > 0.0]
    tree = BVHTree.FromPolygons(P.tolist(), outer)

    def section(pts, ids, z):
        """The width across x and y (mm) where the plane at z cuts the edges among the vertices `ids`."""
        e = np.empty(len(me.edges) * 2, dtype=np.int64)
        me.edges.foreach_get("vertices", e)
        e = e.reshape(-1, 2)
        e = e[np.isin(e, ids).all(axis=1)]
        a, b = pts[e[:, 0]], pts[e[:, 1]]
        cut = (a[:, 2] - z) * (b[:, 2] - z) < 0
        t = ((a[cut, 2] - z) / (a[cut, 2] - b[cut, 2]))[:, None]
        ring = a[cut] + t * (b[cut] - a[cut])
        return [round(float(np.ptp(ring[:, 0])) * 1000, 1), round(float(np.ptp(ring[:, 1])) * 1000, 1)]

    before = {"grip_at_fist_mm_x_y": section(P, ids_l, 0.001),
              "haft_above_wrap_mm_x_y": section(P, ids_w, z_hi + 0.10)}
    new = P.copy()
    for i in np.concatenate([ids_l, ids_w]):
        v = P[i]
        z = v[2]
        if z < z_lo or z > z_hi + GRIP["ease"]:
            continue
        t = 0.0 if z <= z_hi else (z - z_hi) / GRIP["ease"]
        w = 1.0 - t * t * (3.0 - 2.0 * t)
        rho = float(np.linalg.norm(v[:2]))
        if rho < 1e-7:
            continue
        u = v[:2] / rho
        hit = tree.ray_cast(Vector((*(u * 0.1), z)), Vector((-u[0], -u[1], 0.0)), 0.2)
        if hit[0] is None:
            continue
        r_out = 0.1 - hit[3]
        new[i, :2] = u * rho * ((1.0 - w) + w * GRIP["radius"] / r_out)
    moved = float(np.linalg.norm(new - P, axis=1).max())
    me.vertices.foreach_set("co", new.reshape(-1))
    me.update()
    P = co(me)
    S = P[material_vertices(me, "sentinel_axe_steel")]
    head = S[S[:, 2] > 0.2]
    edge = head[head[:, 0] > 0.7 * head[:, 0].max()]
    horn, beard = edge[edge[:, 2].argmax()], edge[edge[:, 2].argmin()]
    knob = S[S[:, 2] < -0.05]
    report = {
        "key": KEY, "source": SOURCE, "blend": f"{KEY}.blend", "mesh": me.name, "faces": n_faces,
        "vertices": len(me.vertices), "scale": round(s, 5),
        "source_size_units": {"height": round(z_top - z_butt, 4), "haft_axis_xy": [round(float(v), 4) for v in axis]},
        "frame": "the fist's grip point at the origin, +Z along the haft to the head, +X toward the edge",
        "length_m": round(float(np.ptp(P[:, 2])), 4), "butt_z_m": round(float(P[:, 2].min()), 4),
        "top_z_m": round(float(P[:, 2].max()), 4),
        "grip": {"radius_m": GRIP["radius"], "leather_z_m": [round(z_lo, 4), round(z_hi, 4)], "ease_m": GRIP["ease"],
                 "before": before, "after_at_fist_mm_x_y": section(P, ids_l, 0.001),
                 "largest_move_mm": round(moved * 1000, 2)},
        "head": {"z_m": [round(float(head[:, 2].min()), 4), round(float(head[:, 2].max()), 4)],
                 "edge_reach_x_m": round(float(head[:, 0].max()), 4), "poll_x_m": round(float(head[:, 0].min()), 4),
                 "thickness_y_m": round(float(np.ptp(head[:, 1])), 4),
                 "horn_xyz_m": [round(float(v), 4) for v in horn], "beard_xyz_m": [round(float(v), 4) for v in beard],
                 "edge_length_m": round(float(np.linalg.norm(horn - beard)), 4)},
        "butt_knob_mm_x_y": [round(float(np.ptp(knob[:, 0])) * 1000, 1), round(float(np.ptp(knob[:, 1])) * 1000, 1)],
        "colours_srgb": COLOURS, "metallic_roughness": SHINE,
    }
    me["gear_model"] = KEY
    me["gear_part"] = "hand_axe"
    me["gear_source"] = f"{SOURCE['title']} by {SOURCE['author']}, {SOURCE['url']}"
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{KEY}.blend"
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))
    bpy.data.libraries.write(str(path), {me}, fake_user=True, compress=True)
    (OUT / f"{KEY}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)
    for k, v in report.items():
        print(f"## {k}: {json.dumps(v)}")


main()

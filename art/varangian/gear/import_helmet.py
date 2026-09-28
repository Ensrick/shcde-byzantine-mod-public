"""mayconcorreia67's "Medieval Helmet" (CGTrader, helmet.blend; gear/NOTES.md) reduced for the sprites and written to
_source/mayconcorreia_helmet/model.blend beside it, for prepare_helmet.py. The download is only read, never saved.

It is a studio sculpt, 1.7 units across: a bowl ("fundo"), its bands ("argola") and brow band ("beirada") with
multires relief, a gilt spectacle guard ("mask"), two relief details ("detail 1", "detail 2"), 123 rivets
(collection instances of "Cubo.001"), a draped coif ("chain") and 3,651 modelled mail rings over it (three shared
meshes of 3,072 faces: 11.2 million faces). Written here, in its own units and turn (front -Y, up +Z), smooth
shaded:
  - PARTS: each part at its multires or subsurf level LEVELS (multires 2 keeps the bands' interlace relief), the
    multires parts decimated to about FACES faces each, the rivets realised, joined by material: Helmet_Steel
    ("metal": bowl, rivets), Helmet_Silver ("metal prata": bands, brow band, detail 1), Helmet_Gold ("metal
    dourado": guard, detail 2) and Helmet_Coif ("couro");
  - Helmet_Mail: each ring rebuilt as a torus of RING segments (around, across) at its own place and turn, in the
    plane of its own mesh (its thinnest axis the ring's axis), with the radii measured from that mesh;
  - on each object, its source material's values (the BSDF's and its ColorRamp's stops), for prepare_helmet.py.
Freestyle, on in the download, is left off (it needs some 18 GB for this scene).

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/gear/_source/mayconcorreia_helmet/helmet.blend \
       -Script art/varangian/gear/import_helmet.py -Tag import_helmet
"""

import json
from pathlib import Path

import bmesh
import bpy
import numpy as np

OUT = Path(bpy.data.filepath).parent / "model.blend"
PARTS = {"Helmet_Steel": ("fundo", "Cubo.001"), "Helmet_Silver": ("argola", "beirada", "detail 1"),
         "Helmet_Gold": ("mask", "detail 2"), "Helmet_Coif": ("chain",)}
LEVELS = {"MULTIRES": 2, "SUBSURF": 2}
FACES = 45000
RING = (12, 4)


def material_values(mat):
    out = {"name": mat.name}
    if mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                out["base"] = list(n.inputs["Base Color"].default_value)
                out["metallic"] = n.inputs["Metallic"].default_value
                out["roughness"] = n.inputs["Roughness"].default_value
            elif n.type == "VALTORGB":
                out["ramp"] = [[e.position, list(e.color)] for e in n.color_ramp.elements]
            elif n.type == "AMBIENT_OCCLUSION":
                out["ao_distance"] = n.inputs["Distance"].default_value
    return out


def evaluated(obj, matrix):
    """The object's mesh with its modifiers, in the scene's space (matrix: where this copy of it sits)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    me.transform(matrix)
    return me


def decimated(me, ratio):
    tmp = bpy.data.objects.new("tmp_decimate", me)
    bpy.context.scene.collection.objects.link(tmp)
    mod = tmp.modifiers.new("Decimate", "DECIMATE")
    mod.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    return out


def ring_mesh(rings):
    """Every ring as a torus of RING segments, at its own place and turn."""
    around, across = RING
    u = np.linspace(0, 2 * np.pi, around, endpoint=False)
    v = np.linspace(0, 2 * np.pi, across, endpoint=False)
    uu, vv = np.meshgrid(u, v, indexing="ij")
    verts, faces = [], []
    for k, obj in enumerate(rings):
        co = np.empty(len(obj.data.vertices) * 3)
        obj.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        c = co.mean(0)
        axes = np.argsort(co.max(0) - co.min(0))                          # the thinnest first: the ring's axis
        d = (co - c)[:, [axes[1], axes[2], axes[0]]]                      # into the ring's own plane, axis last
        r = (d[:, 2].max() - d[:, 2].min()) / 2                           # the wire's radius
        big = np.linalg.norm(d[:, :2], axis=1).max() - r                  # the ring's radius to the wire's middle
        ring = np.stack([(big + r * np.cos(vv)) * np.cos(uu), (big + r * np.cos(vv)) * np.sin(uu), r * np.sin(vv)],
                        axis=-1).reshape(-1, 3)
        local = np.empty_like(ring)
        local[:, [axes[1], axes[2], axes[0]]] = ring
        local += c
        m = np.array(obj.matrix_world)
        verts.append(local @ m[:3, :3].T + m[:3, 3])
        base = k * around * across
        for i in range(around):
            for j in range(across):
                a = base + i * across + j
                b = base + ((i + 1) % around) * across + j
                c = base + ((i + 1) % around) * across + (j + 1) % across
                d = base + i * across + (j + 1) % across
                faces.append((a, b, c, d))
    me = bpy.data.meshes.new("Helmet_Mail_Mesh")
    me.from_pydata(np.vstack(verts).tolist(), [], faces)
    me.update()
    return me


def main():
    bpy.context.scene.render.use_freestyle = False
    for obj in bpy.data.objects:
        for m in obj.modifiers:
            if m.type == "MULTIRES":
                m.levels = m.render_levels = LEVELS["MULTIRES"]
            elif m.type == "SUBSURF":
                m.levels = m.render_levels = min(m.render_levels, LEVELS["SUBSURF"])
    dg = bpy.context.evaluated_depsgraph_get()
    rivets = [inst.matrix_world.copy() for inst in dg.object_instances
              if inst.is_instance and inst.object.original.name == "Cubo.001"]
    out, report = [], {"source": bpy.data.filepath, "levels": LEVELS, "faces_per_multires_part": FACES,
                       "ring_segments": RING, "objects": {}}
    for name, parts in PARTS.items():
        bm = bmesh.new()
        mats = []
        for part in parts:
            src = bpy.data.objects[part]
            copies = rivets if part == "Cubo.001" else [src.matrix_world.copy()]
            for m in copies:
                me = evaluated(src, m)
                if any(md.type == "MULTIRES" for md in src.modifiers) and len(me.polygons) > FACES:
                    low = decimated(me, FACES / len(me.polygons))
                    bpy.data.meshes.remove(me)
                    me = low
                bm.from_mesh(me)
                bpy.data.meshes.remove(me)
            mats.append(material_values(src.material_slots[0].material))
        me = bpy.data.meshes.new(f"{name}_Mesh")
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        obj["source_parts"] = json.dumps(list(parts))
        obj["source_materials"] = json.dumps(mats)
        out.append(obj)
    rings = [o for o in bpy.data.objects if o.name.startswith("Tor") and o.type == "MESH"]
    mail = bpy.data.objects.new("Helmet_Mail", ring_mesh(rings))
    mail["source_parts"] = json.dumps(["%d rings" % len(rings)])
    mail["ring_vertices"] = RING[0] * RING[1]                            # each ring's vertices, in ring order
    mail["source_materials"] = json.dumps([material_values(rings[0].material_slots[0].material)]
                                          if rings[0].material_slots and rings[0].material_slots[0].material else [])
    out.append(mail)
    for obj in out:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        co = np.empty(len(obj.data.vertices) * 3)
        obj.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        report["objects"][obj.name] = {"vertices": len(obj.data.vertices), "faces": len(obj.data.polygons),
                                       "min": np.round(co.min(0), 4).tolist(), "max": np.round(co.max(0), 4).tolist(),
                                       "materials": json.loads(obj["source_materials"])}
        print(f"## {obj.name}: {report['objects'][obj.name]['faces']} faces, "
              f"{report['objects'][obj.name]['min']}..{report['objects'][obj.name]['max']}", flush=True)
    bpy.data.libraries.write(str(OUT), set(out), fake_user=True, compress=True)
    (OUT.parent / "model.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", OUT, flush=True)


main()

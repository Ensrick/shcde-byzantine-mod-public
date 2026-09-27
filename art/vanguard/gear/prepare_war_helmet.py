"""The author's candidate helmet for the Vanguard ("War helmet" by PolyNex, CGTrader, Royalty Free License, No AI)
prepared as one mesh, written to art/vanguard/gear/_source/prepared/war_helmet.blend with its measurements in
war_helmet.json (the folder is git-ignored: the licence forbids passing the model on; NOTES.md). The author
(2026-09-27): "I downloaded a helmet OBJ that might be useful for the Vanguard". Opt-in only: war_helmet.py puts it
on for its own review; nothing else loads it.

  - Units and frame: the OBJ says centimetres; it is read as that (x0.01 to metres) and fitted to his head by
    war_helmet.py (FIT's scale). The frame is the model's own after Blender's OBJ import: +Z up, the front (the
    pointed brow) toward -Y, +X across; the origin at the centre of the brim band (the riveted band round the
    bowl's rim).
  - Parts left out (the author, 2026-09-27, as the lead relays it: "keep the pointed front, remove the chin tab
    and the thin wire too"): the thin wire crest (the part no wider than THIN across X), and the visor plate that
    hangs from the brim over his nose, mouth and chin (the largest part in front, below the brim) with the small
    parts it carries or that hold it (its centre tab, its rivets, the straps to the cheek plates: the parts under
    SMALL vertices whose bounds meet the visor's). The pointed bowl and its brim band, the cheek plates and the
    neck guard stay, so his face shows under the brim.
  - Materials: the model has one plain white material and no textures. Its shells (the bowl, the cheek plates
    and the neck guard: the loose parts with more than SHELL vertices but the brim band) become bright steel,
    its fittings (the brim band and its rivets, the brow clasp, the hinges and straps) darker steel, the
    colours of the Vanguard's own Vanguard_Weapon_Steel and Vanguard_Dark_Steel; metallic and roughness are
    set on both the Principled node (Cycles) and the viewport values (Workbench) from war_helmet.STEEL, which
    war_helmet.py sets again, with its tone, when it puts the helmet on.

Run once after unpacking helmet.obj.rar into art/vanguard/gear/_source/war_helmet/ (NOTES.md), from the
repository root (Blender 4.4, headless):
  blender --background -t 2 --factory-startup --python-exit-code 1 --python art/vanguard/gear/prepare_war_helmet.py
"""

import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SOURCE = HERE / "_source" / "war_helmet" / "helmet.obj"
OUT = HERE / "_source" / "prepared"
KEY = "war_helmet"
CREDIT = {"title": "War helmet", "author": "PolyNex", "site": "CGTrader",
          "url": "https://www.cgtrader.com/free-3d-models/military/other/war-helmet-b73c121d-1831-4347-81ea-12df9e6a1b84",
          "item": 2558312, "licence": "CGTrader Royalty Free License (No AI)",
          "file": "helmet.obj.rar (helmet.obj, helmet.mtl)"}
UNIT = 0.01                    # m per model unit (the OBJ's own note: centimetres)
SHELL = 2000                   # vertices: the larger loose parts are the helmet's shells
THIN = 1.0                     # model units: a part no wider than this across X, and over 10 tall, is the wire crest
SMALL = 1000                   # vertices: the visor's fittings are smaller than this
REACH = 0.2                    # model units: how near the visor's bounds a fitting's bounds come
BRIGHT = (0.64, 0.69, 0.73, 1.0)      # Vanguard_Weapon_Steel's colour
DARK = (0.33, 0.37, 0.41, 1.0)        # Vanguard_Dark_Steel's colour


def backup(path):
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))


def material(name, colour, steel):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = steel
    mat.diffuse_color = colour
    mat.metallic, mat.roughness = steel                      # what the Workbench renderer reads
    mat["gear_model"] = KEY
    return mat


def loose_parts(bm):
    seen, parts = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            x = stack.pop()
            comp.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index)
                    stack.append(y)
        parts.append(comp)
    return parts


def main():
    import war_helmet
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.wm.obj_import(filepath=str(SOURCE))
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert len(objs) == 1, [o.name for o in objs]
    src = objs[0]
    me = src.data.copy()
    me.name = "War_Helmet_Model"
    me.transform(src.matrix_world)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    co = np.array([tuple(v.co) for v in bm.verts])
    parts = sorted(loose_parts(bm), key=len, reverse=True)
    # the brim band: the widest, flattest large part (the bowl's rim with its rivet row)
    band = max(parts[:6], key=lambda p: np.ptp(co[p][:, 0]) / max(np.ptp(co[p][:, 2]), 1e-6))
    origin = co[band].mean(axis=0)
    origin[0] = 0.0
    # left out: the wire crest, the visor and its fittings (the module's notes)
    crest = [p for p in parts if np.ptp(co[p][:, 0]) <= THIN and np.ptp(co[p][:, 2]) > 10.0]
    front = [p for p in parts if len(p) > SHELL and co[p][:, 1].mean() < origin[1] - 4.0
             and co[p][:, 2].mean() < origin[2] - 3.0 and np.ptp(co[p][:, 0]) > 8.0]
    visor = front[0]
    lo, hi = co[visor].min(axis=0) - REACH, co[visor].max(axis=0) + REACH
    fittings = [p for p in parts if len(p) < SMALL and np.all(co[p].max(axis=0) >= lo) and np.all(co[p].min(axis=0) <= hi)]
    gone = {id(p) for p in crest + [visor] + fittings}
    drop = [v for p in parts if id(p) in gone for v in p]
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in drop], context="VERTS")
    parts = [p for p in parts if id(p) not in gone]
    removed = {"crest": [len(p) for p in crest], "visor": len(visor), "visor_fittings": sorted(len(p) for p in fittings)}
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    co = np.array([tuple(v.co) for v in bm.verts])
    parts = sorted(loose_parts(bm), key=len, reverse=True)
    band = max(parts[:6], key=lambda p: np.ptp(co[p][:, 0]) / max(np.ptp(co[p][:, 2]), 1e-6))
    bm.transform(Matrix.Scale(UNIT, 4) @ Matrix.Translation(-origin))
    bright = material("War_Helmet_Steel", BRIGHT, war_helmet.STEEL)
    dark = material("War_Helmet_Dark_Steel", DARK, war_helmet.STEEL)
    me.materials.clear()
    me.materials.append(bright)
    me.materials.append(dark)
    shell = np.zeros(len(co), bool)
    shells = [p for p in parts if len(p) > SHELL and p is not band]
    for p in shells:
        shell[p] = True
    for f in bm.faces:
        f.material_index = 0 if all(shell[v.index] for v in f.verts) else 1
        f.smooth = True
    bm.to_mesh(me)
    bm.free()
    me.update()
    me["gear_model"] = KEY
    me["gear_source"] = f"{CREDIT['title']} by {CREDIT['author']} ({CREDIT['site']}, {CREDIT['licence']}), {CREDIT['url']}"
    m = np.array([tuple(v.co) for v in me.vertices])
    report = {
        "key": KEY, "source": CREDIT, "unit_m": UNIT,
        "frame": "+Z up, the front (the pointed brow) toward -Y, the origin at the brim band's centre (metres at the OBJ's centimetres)",
        "size_m": {"x": round(float(np.ptp(m[:, 0])), 4), "y": round(float(np.ptp(m[:, 1])), 4),
                   "z": round(float(np.ptp(m[:, 2])), 4)},
        "z_m": [round(float(m[:, 2].min()), 4), round(float(m[:, 2].max()), 4)],
        "loose_parts": len(parts), "shell_parts": len(shells), "left_out_vertices": removed,
        "vertices": len(me.vertices), "faces": len(me.polygons),
        "materials": {"War_Helmet_Steel": "the shells", "War_Helmet_Dark_Steel": "the fittings"},
        "steel": list(war_helmet.STEEL)}
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{KEY}.blend"
    backup(path)
    bpy.data.libraries.write(str(path), {me, bright, dark}, fake_user=True, compress=True)
    js = OUT / f"{KEY}.json"
    backup(js)
    js.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)
    print("## report", json.dumps(report))


main()

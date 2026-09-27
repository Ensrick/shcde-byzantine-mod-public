"""The Sentinel's metal (sentinel_gear.metal_look and the helmet's steel) checked the way the in-game atlas renders it:
Cycles with the sprite rig (art/hoplite/sprites/sprite_config.json: its camera at 57.37 px/m, its lights and
samples), all eight facings of the idle's guard, walk phase 4 and melee phases 5 and 11 (the axe), before (the
materials' own values) and after (METAL); and Workbench as the reviews render it (specular on), after. Per part (the
helmet, Sol's steel on the shields and the quiver, the axe, the mail and buckle, the arrowheads) it counts the pixels
at 250 or more in any channel and the largest cluster of them: the metal standard (art/NIGHT_2026-09-27.md) allows a
few single-pixel glints, no white blocks. The parts are found by a flat-colour mask render of the same view
(the Vanguard's art/vanguard/gear/metal_check.py, the same method). "sweep" measures SWEEP's candidates for Sol's
steel and the axe instead, in Cycles only.

Writes art/sentinel/_work/metal_check/ and metal_check.json (or metal_sweep.json) there. Read only: the .blend is
never saved.

  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/metal_check.py -Tag metal_check [-ScriptArgs sweep]

"helmet2" (with SENTINEL_LOOK=2) is look 2's helmet, Faolan's, its steel on its own maps (faolan_helmet.STEEL): it
renders the idle's guard and walk phase 4 at all eight facings for each of HELMET2's candidates (the metallic map's
factor, the roughness map's range, the colour's tone) and counts the helmet's blown pixels on its own mask; writes
metal_helmet2.json.
"""

import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "hoplite" / "sprites"))
sys.path.insert(0, str(ART / "tools"))
import sentinel_gear as sg  # noqa: E402
import render_sprites as rs  # noqa: E402
import anim_cookbook as ac  # noqa: E402

WORK = HERE.parent / "_work" / "metal_check"
CFG = json.loads((ART / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
BLOWN = 250
CARRY = ("Sentinel_Bow_Carry", "Sentinel_Bowstring_Carry", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver")
LOW = ("Sentinel_Bow_Low_Carry", "Sentinel_Bowstring_Low_Carry", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver")
MELEE = ("Sentinel_Shield_Held_Melee", "Sentinel_Hand_Axe", "Sentinel_Hip_Quiver")
# (label, rig action, frame, props shown, (prop, its path action) or None): unit_sentinel.py's blocks
POSES = (("idle01", "Sentinel_Idle_Shared", 1, CARRY, None), ("walk04", "Sentinel_Walk", 9, LOW, None),
         ("melee05", "Sentinel_Melee", 5, MELEE, ("Sentinel_Shield_Held_Melee", "Sentinel_Shield_Held_Melee_Path")),
         ("melee11", "Sentinel_Melee", 11, MELEE, ("Sentinel_Shield_Held_Melee", "Sentinel_Shield_Held_Melee_Path")))
PARTS = {"helmet": ((1.0, 0.0, 0.0), ("Sentinel_Helmet_Steel",)),
         "look 2 helmet": ((0.0, 1.0, 1.0), ("faolan_helmet_steel",)),     # (pure colours: the mask is sRGB)
         "shield and quiver steel": ((0.0, 1.0, 0.0), ("Sentinel_Steel",)),
         "axe": ((0.0, 0.0, 1.0), ("sentinel_axe_steel",)),
         "mail and buckle": ((1.0, 1.0, 1.0), ("mail", "mail.001", "Plain pewter buckle")),
         "arrowheads": ((1.0, 0.0, 1.0), ("recurve_bow_arrow_metal",))}
# "sweep": the after look with each candidate for Sol's steel and the axe (metallic, roughness, tone); the others as
# METAL. None: every material's own values. (Roughness alone made Sol's steel worse: 146 blown pixels, clusters of
# 20, at 0.3; 186, clusters of 34, at 0.55. A rougher surface spreads its highlight; the tone dims it.)
# A first sweep: own values 143 blown, clusters of 20 (the shields' rims, a streak along the band facing the key
# light); (0.9, 0.3, 0.5) 87/18; (0.9, 0.3, 0.4) 74/18; (0.9, 0.45, 0.5) 60/18; (0.9, 0.45, 0.4) 33/17;
# (0.8, 0.45, 0.5) 55/18. The axe: its own 0.9 / 0.35, 7/5; 0.9 / 0.5 and 0.9 / 0.4 tone 0.6, none.
SWEEP = [{"Sentinel_Steel": (0.6, 0.5, 0.4), "sentinel_axe_steel": (0.9, 0.5, None)},
         {"Sentinel_Steel": (0.9, 0.55, 0.3), "sentinel_axe_steel": (0.9, 0.5, None)},
         {"Sentinel_Steel": (0.8, 0.5, 0.35), "sentinel_axe_steel": (0.9, 0.5, None)},
         {"Sentinel_Steel": (0.9, 0.6, 0.35), "sentinel_axe_steel": (0.9, 0.5, None)},
         {"Sentinel_Steel": (0.7, 0.55, 0.3), "sentinel_axe_steel": (0.9, 0.5, None)}]


# Faolan's helmet (look 2): candidates for faolan_helmet.STEEL. Its own maps as they come are a polish: metallic about
# 0.97, roughness 0.23 on average, a light grey (0.53 sRGB).
HELMET2 = [{"metal": 1.0, "rough": (0.0, 1.0), "tone": 1.0},        # its own maps, unchanged
           {"metal": 0.93, "rough": (0.30, 0.80), "tone": 1.0},
           {"metal": 0.93, "rough": (0.45, 0.90), "tone": 1.0},
           {"metal": 0.93, "rough": (0.45, 0.90), "tone": 0.8},
           {"metal": 0.93, "rough": (0.55, 0.95), "tone": 1.0}]


def pixels(path):
    img = bpy.data.images.load(str(path), check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return path


def review_setup():
    """render_core.py's Workbench (the reviews), specular on."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.render_aa = "8"
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "TEXTURE"
    sh.show_shadows, sh.show_cavity, sh.show_object_outline, sh.show_specular_highlight = True, False, False, True
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    scene.render.film_transparent = True


def mask(path):
    """Each part's pixels in its colour, all else black: Workbench, flat material colours, no antialiasing."""
    scene = bpy.context.scene
    kept = {m.name: tuple(m.diffuse_color) for m in bpy.data.materials}
    for m in bpy.data.materials:
        m.diffuse_color = (0.0, 0.0, 0.0, 1.0)
        for colour, names in PARTS.values():
            if m.name in names:
                m.diffuse_color = colour + (1.0,)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.render_aa = "OFF"
    sh = scene.display.shading
    sh.light, sh.color_type = "FLAT", "MATERIAL"
    sh.show_shadows = sh.show_specular_highlight = False
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = True
    try:
        return render(path)
    finally:
        for m in bpy.data.materials:
            m.diffuse_color = kept[m.name]


def clusters(blown):
    """Sizes of the 8-connected clusters of True pixels, largest first."""
    seen = np.zeros_like(blown)
    sizes = []
    for y, x in zip(*np.nonzero(blown)):
        if seen[y, x]:
            continue
        stack, n = [(y, x)], 0
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            n += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < blown.shape[0] and 0 <= nx < blown.shape[1] and blown[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        sizes.append(n)
    return sorted(sizes, reverse=True)


def measure(beauty, part_mask):
    img, m = pixels(beauty), pixels(part_mask)
    out = {}
    for part, (colour, _names) in PARTS.items():
        sel = np.all(np.abs(m[..., :3] - np.array(colour)) < 0.2, axis=2) & (m[..., 3] > 0.5)
        if not sel.any():
            continue
        vals = img[..., :3].max(axis=2)
        blown = sel & (vals >= BLOWN / 255.0) & (img[..., 3] > 0.5)
        sizes = clusters(blown)
        out[part] = {"pixels": int(sel.sum()), "blown": int(blown.sum()), "largest_cluster": sizes[0] if sizes else 0,
                     "brightest": round(float(vals[sel].max()) * 255)}
    return out


def views():
    """Each pose and facing posed in turn, with the sprite camera; yields its tag."""
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    root = bpy.data.objects["Shared_Humanoid_Height"]
    cam = rs.Camera(CFG)
    for label, action, frame, shows, path in POSES:
        for o in bpy.data.objects:
            if o.type == "MESH" and o.name.startswith("Sentinel_"):
                o.hide_render = o.name not in shows
        ac.play(rig, bpy.data.actions[action])
        if path:
            ac.play(bpy.data.objects[path[0]], bpy.data.actions[path[1]])
        scene.frame_set(frame)
        for facing in range(8):
            root.rotation_euler.z = math.radians((3 - facing) * 45)
            bpy.context.view_layer.update()
            scene.camera = cam.cam
            cam.cam.data.ortho_scale = max(cam.W, cam.H) / cam.ppm
            cam.cam.location = cam.loc
            scene.render.resolution_x, scene.render.resolution_y = cam.W, cam.H
            yield f"{label}_f{facing}", label, facing
    root.rotation_euler.z = 0.0


def summary(rows):
    parts = {}
    for part in PARTS:
        sel = [r[part] for r in rows if part in r]
        parts[part] = {"blown_total": sum(p["blown"] for p in sel),
                       "largest_cluster": max((p["largest_cluster"] for p in sel), default=0),
                       "brightest": max((p["brightest"] for p in sel), default=0), "views": len(sel)}
    return parts


def main():
    t0 = time.time()
    WORK.mkdir(parents=True, exist_ok=True)
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    sg.dress()                                         # the kit, the helmet's steel and METAL
    rs.setup_lights(CFG, CFG["lighting"]["preset"])
    if "helmet2" in sys.argv:                          # look 2: Faolan's helmet's steel
        import faolan_helmet as fh
        assert sg.LOOK == "2", "helmet2 needs SENTINEL_LOOK=2"
        mat = bpy.data.materials["faolan_helmet_steel"]
        out, masks = [], {}
        for k, cand in enumerate(HELMET2):
            fh.STEEL.clear()
            fh.STEEL.update(cand)
            fh.steel(mat)
            rows = []
            for tag, label, _facing in views():
                if label not in ("idle01", "walk04"):
                    continue
                if tag not in masks:
                    masks[tag] = mask(WORK / f"parts2_{tag}.png")
                rs.setup_render(CFG, CFG["render"]["samples"])
                rows.append(measure(render(WORK / f"helmet2_{k}_{tag}.png"), masks[tag]))
            h = summary(rows)["look 2 helmet"]
            px = [r["look 2 helmet"]["pixels"] for r in rows if "look 2 helmet" in r]
            out.append({"candidate": {n: (list(v) if isinstance(v, tuple) else v) for n, v in cand.items()},
                        "helmet": h, "helmet_pixels_per_view": [min(px), max(px)] if px else None})
            print(f"## helmet2 {k} {cand}: {h['blown_total']} blown over {h['views']} views, largest cluster "
                  f"{h['largest_cluster']}, brightest {h['brightest']}", flush=True)
        (WORK / "metal_helmet2.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        return
    if "sweep" in sys.argv:
        out = []
        for k, candidate in enumerate(SWEEP):
            sg.plain_look()
            if candidate is not None:
                sg.METAL.update(candidate)
                sg.metal_look()
            rows = []
            for tag, _label, _facing in views():
                m = WORK / f"parts_{tag}.png"
                if not m.exists():
                    mask(m)
                rs.setup_render(CFG, CFG["render"]["samples"])
                rows.append(measure(render(WORK / f"sweep{k}_{tag}.png"), m))
            parts = summary(rows)
            out.append({"candidate": {n: list(v) for n, v in candidate.items()} if candidate else "own values",
                        "parts": parts})
            print(f"## sweep {k} {candidate}: " + "; ".join(f"{p} {v['blown_total']}/{v['largest_cluster']}"
                                                            for p, v in parts.items()), flush=True)
        (WORK / "metal_sweep.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        return
    rows = []
    for tag, label, facing in views():
        m = mask(WORK / f"parts_{tag}.png")
        for look in ("before", "after"):
            if look == "before":
                sg.plain_look()
            else:
                sg.metal_look()
            rs.setup_render(CFG, CFG["render"]["samples"])
            shot = render(WORK / f"cycles_{tag}_{look}.png")
            rows.append({"pose": label, "facing": facing, "engine": "cycles", "look": look, "parts": measure(shot, m)})
        review_setup()
        shot = render(WORK / f"workbench_{tag}_after.png")
        rows.append({"pose": label, "facing": facing, "engine": "workbench", "look": "after", "parts": measure(shot, m)})
        print(f"## {tag} ({time.time() - t0:.0f} s)", flush=True)
    report = {"metal": {n: list(v) for n, v in sg.METAL.items()}, "helmet": sg.STEEL, "blown_at": BLOWN, "summary": {}}
    for engine, look in (("cycles", "before"), ("cycles", "after"), ("workbench", "after")):
        s = summary([r["parts"] for r in rows if r["engine"] == engine and r["look"] == look])
        report["summary"][f"{engine} {look}"] = s
        print(f"## {engine} {look}: " + "; ".join(f"{p} {v['blown_total']} blown, largest {v['largest_cluster']}, "
                                                    f"brightest {v['brightest']}" for p, v in s.items()), flush=True)
    report["views"] = rows
    (WORK / "metal_check.json").write_text(json.dumps(report, indent=1), encoding="utf-8")


main()

"""The Vanguard's metal (vanguard_gear.metal_look) checked the way the in-game atlas renders it: Cycles with the
sprite rig (art/hoplite/sprites/sprite_config.json: its camera at 57.37 px/m, its lights and samples), all eight
facings of the idle's first pose and walk phase 4 in the 3-javelin kit and the idle in the sword kit, before (Sol's
own values, the models' prepared ones) and after; and Workbench as the reviews render it, after. Per part (the
helmet, Sol's lamellar plates, his shoulder guards, the shield's rim and boss, the javelins' iron, the Magpie, the
mail and buckle) it counts the pixels at 250 or more in any channel and the largest cluster of them: the metal
standard (art/NIGHT_2026-09-27.md) allows a few single-pixel glints, no white blocks. The parts are found by a
flat-colour mask render of the same view. The helmet is also rendered close up (640 px/m) in Cycles, before and
after. "-- sweep" measures the SWEEP candidates instead (metal_sweep.json), which chose vanguard_gear.SHEEN.

Writes gear/metal_check.json and the renders compose_kits.py lays out as review/helmet_steel_closeup.png.
Vanguard_Actions.blend is opened read only, never saved.

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/metal_check.py
  py -3 art/vanguard/gear/compose_kits.py helmet
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "art" / "hoplite" / "sprites"))
import core_common as c  # noqa: E402
import gear_kit as gk  # noqa: E402
import render_sprites as rs  # noqa: E402
import vanguard_gear  # noqa: E402

WORK = HERE.parent / "_work" / "metal_check"
OUT = HERE / "metal_check.json"
CFG = json.loads((REPO / "art" / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
BLOWN = 250
CLOSE_PPM = 640.0
# (label, action, frame, javelins): the javelin kit shows the javelins' iron, the sword kit the Magpie
POSES = (("idle A01", "Vanguard_Idle_Javelin", 1, 3), ("walk 04", "Vanguard_Walk_Javelin", 9, 3),
         ("swordidle A01", "Vanguard_Idle_Sword", 1, 0))
PARTS = {"helmet": ((1.0, 0.0, 0.0), ("Sol_Vanguard_Helmet",)),
         "lamellar": ((0.0, 1.0, 0.0), ("Sol_Lamellar_Light", "Sol_Lamellar_Dark")),
         "shoulders": ((0.0, 0.0, 1.0), ("Sol_Vanguard_Shoulder_L", "Sol_Vanguard_Shoulder_R")),
         "shield metal": ((1.0, 1.0, 0.0), ("Kite_Shield_Rim", "Kite_Shield_Boss")),
         "javelin iron": ((1.0, 0.0, 1.0), ("Vanguard_Weapon_Steel", "Vanguard_Dark_Steel")),
         "sword": ((0.0, 1.0, 1.0), ("Magpie_Sword",)),
         "mail and buckle": ((1.0, 1.0, 1.0), ("mail", "mail.001", "Plain pewter buckle"))}
# "-- sweep": Cycles only, the after look with each candidate in turn (a material's (metallic, roughness, tone)),
# every part measured, to pick SHEEN (vanguard_gear); the materials not named keep their own values
SWEEP = [
    {"Sol_Lamellar_Light": (0.6, 0.5, 0.4), "Sol_Lamellar_Dark": (0.6, 0.5, 0.4),
     "Vanguard_Weapon_Steel": (0.8, 0.45, 0.5), "Vanguard_Dark_Steel": (0.75, 0.5, 0.5), "Magpie_Sword": (0.6, 0.45, None)},
    {"Sol_Lamellar_Light": (0.6, 0.5, 0.35), "Sol_Lamellar_Dark": (0.6, 0.5, 0.35),
     "Vanguard_Weapon_Steel": (0.8, 0.5, 0.5), "Vanguard_Dark_Steel": (0.75, 0.55, 0.5), "Magpie_Sword": (0.6, 0.5, None)},
    {"Sol_Lamellar_Light": (0.6, 0.45, 0.4), "Sol_Lamellar_Dark": (0.6, 0.45, 0.4),
     "Vanguard_Weapon_Steel": (0.8, 0.5, 0.4), "Vanguard_Dark_Steel": (0.75, 0.55, 0.4), "Magpie_Sword": (0.6, 0.55, None)}]
# the helmet and the shield's steel stay at the metal standard in every candidate
for _c in SWEEP:
    _c.update({"Sol_Vanguard_Helmet": (0.9, 0.3, None), "Kite_Shield_Rim": (0.9, 0.3, None),
               "Kite_Shield_Boss": (0.9, 0.3, None)})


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
    """render_core.py's Workbench (the reviews)."""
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


def sweep(cam, sprite):
    """Cycles only: the 16 views with each SWEEP candidate; per candidate and part, the blown pixels and the
    largest cluster."""
    scene = bpy.context.scene
    import kits
    out = []
    for k, candidate in enumerate(SWEEP):
        vanguard_gear.metal_look(False)
        vanguard_gear.SHEEN = candidate
        vanguard_gear.metal_look(True)
        rows = []
        for label, action, frame, count in POSES:
            c.ac.play(c.RIG, bpy.data.actions[action])
            if count:
                c.ac.play(c.JAVELIN, bpy.data.actions[action + "_Javelin_Path"])
            kits.show(count)
            scene.frame_set(frame)
            for facing in range(8):
                c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
                bpy.context.view_layer.update()
                scene.camera = cam.cam
                cam.cam.location, cam.cam.data.ortho_scale = sprite
                tag = f"{label.split()[0]}_f{facing}"
                m = WORK / f"parts_{tag}.png"
                if not m.exists():
                    mask(m)
                rs.setup_render(CFG, CFG["render"]["samples"])
                scene.camera = cam.cam
                rows.append(measure(render(WORK / f"sweep{k}_{tag}.png"), m))
        parts = {}
        for part in PARTS:
            sel = [r[part] for r in rows if part in r]
            parts[part] = {"blown_total": sum(p["blown"] for p in sel),
                           "largest_cluster": max((p["largest_cluster"] for p in sel), default=0),
                           "brightest": max((p["brightest"] for p in sel), default=0), "views": len(sel)}
        out.append({"candidate": {n: list(v) for n, v in candidate.items()}, "parts": parts})
        print(f"## sweep {k}: " + "; ".join(f"{p} {v['blown_total']}/{v['largest_cluster']}" for p, v in parts.items()),
              flush=True)
    (HERE / "metal_sweep.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def main():
    t0 = time.time()
    WORK.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    installed = vanguard_gear.install("neutral")
    import kits
    after = installed["metal"]
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    cam = rs.Camera(CFG)
    lights = rs.setup_lights(CFG, CFG["lighting"]["preset"])
    sprite = (cam.cam.location.copy(), cam.cam.data.ortho_scale)
    if "sweep" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []):
        return sweep(cam, sprite)
    rows = []
    for label, action, frame, count in POSES:
        c.ac.play(c.RIG, bpy.data.actions[action])
        if count:
            c.ac.play(c.JAVELIN, bpy.data.actions[action + "_Javelin_Path"])
        kits.show(count)
        scene.frame_set(frame)
        for facing in range(8):
            c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
            bpy.context.view_layer.update()
            scene.camera = cam.cam
            cam.cam.location, cam.cam.data.ortho_scale = sprite
            tag = f"{label.split()[0]}_f{facing}"
            m = mask(WORK / f"parts_{tag}.png")
            for look in ("before", "after"):
                vanguard_gear.metal_look(look == "after")
                rs.setup_render(CFG, CFG["render"]["samples"])
                scene.camera = cam.cam
                shot = render(WORK / f"cycles_{tag}_{look}.png")
                rows.append({"pose": label, "facing": facing, "engine": "cycles", "look": look, "path": str(shot),
                             "mask": str(m), "parts": measure(shot, m)})
            review_setup()
            shot = render(WORK / f"workbench_{tag}_after.png")
            rows.append({"pose": label, "facing": facing, "engine": "workbench", "look": "after", "path": str(shot),
                         "mask": str(m), "parts": measure(shot, m)})
            print(f"## {tag} ({time.time() - t0:.0f} s)", flush=True)
    # the helmet close up, Cycles, facing 3 (the idle)
    c.ac.play(c.RIG, bpy.data.actions["Vanguard_Idle_Javelin"])
    scene.frame_set(1)
    c.ROOT.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    co, _tr = gk.world_mesh(bpy.data.objects["Byzantine_Fitted_Helmet"])
    centre = (co.min(axis=0) + co.max(axis=0)) / 2
    cam.cam.data.ortho_scale = max(cam.W, cam.H) / CLOSE_PPM
    cam.cam.location = type(cam.cam.location)(centre) - cam.d * CFG["camera"]["distance_m"]
    close = {}
    for look in ("before", "after"):
        vanguard_gear.metal_look(look == "after")
        rs.setup_render(CFG, CFG["render"]["samples"])
        scene.camera = cam.cam
        close[look] = str(render(WORK / f"cycles_close_{look}.png"))
    cam.cam.location, cam.cam.data.ortho_scale = sprite
    vanguard_gear.metal_look(True)

    def worst(engine, look, part):
        sel = [r["parts"][part] for r in rows if r["engine"] == engine and r["look"] == look and part in r["parts"]]
        return {"blown_total": sum(p["blown"] for p in sel), "largest_cluster": max((p["largest_cluster"] for p in sel), default=0),
                "brightest": max((p["brightest"] for p in sel), default=0), "renders": len(sel)}

    summary = {f"{engine} {look}": {part: worst(engine, look, part) for part in PARTS}
               for engine, look in (("cycles", "before"), ("cycles", "after"), ("workbench", "after"))}
    report = {"sheen": {k: list(v) for k, v in vanguard_gear.SHEEN.items()}, "applied": after,
              "blown_at": BLOWN, "samples": CFG["render"]["samples"], "sprite_lighting": lights,
              "summary": summary, "close_up": close, "per_render": rows}
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    for key, parts in summary.items():
        print(f"## {key}: " + "; ".join(f"{p} {v['blown_total']} blown, cluster {v['largest_cluster']}, max {v['brightest']}"
                                        for p, v in parts.items()))
    print(f"## wrote {OUT} ({time.time() - t0:.0f} s)")


main()

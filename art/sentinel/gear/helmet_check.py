"""The Sentinel's helmet before and after its steel (sentinel_gear.STEEL), rendered as the in-game atlas renders: Cycles,
the sprite rig's lights and world (art/hoplite/sprites/sprite_config.json, preset hoplite-b) and its camera at
57.37 px/m, plus a close-up of the head through the same camera direction. The idle's first phase (the guard), facings
3 (front) and 1 (right), in the rest of the kit as the atlas shows it (sentinel_gear.dress). Also measures the helmet's
brightest pixels in the game-scale frames (a highlight is blown out when a pixel reaches 255 in every channel) and
records the iron's own values. Read only: the .blend is never saved. Writes
art/sentinel/_work/helmet/ (frames and helmet.json); compose_helmet.py (system Python) makes the review image.

  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/helmet_check.py -Tag helmet_check
"""

import json
import math
import sys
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

OUT = HERE.parent / "_work" / "helmet"
CLOSE_PPM = 600.0
SAMPLES = 64


def pixels(path):
    img = bpy.data.images.load(str(path))
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((ART / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    root = bpy.data.objects["Shared_Humanoid_Height"]
    # the idle's guard with its carry props, as the atlas shows the idle block
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("Sentinel_"):
            o.hide_render = o.name not in ("Sentinel_Bow_Carry", "Sentinel_Bowstring_Carry", "Sentinel_Shield_Back",
                                           "Sentinel_Hip_Quiver")
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    sg.dress(helmet=False)                             # the rest of the kit as the atlas shows it
    helmet = bpy.data.objects[sg.HELMET]
    sol = {}                                           # the helmet's own iron, as saved
    for slot in helmet.material_slots:
        if slot.material is not None and slot.material.name.startswith(sg.HELMET_SLOT):
            inputs = next(n for n in slot.material.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs
            sol[slot.material.name] = {k: (round(inputs[k].default_value, 3) if not inputs[k].is_linked else "linked")
                                       for k in ("Metallic", "Roughness")}
            sol[slot.material.name]["base_colour"] = ("texture" if inputs["Base Color"].is_linked else
                                                      [round(v, 3) for v in inputs["Base Color"].default_value[:3]])
    ac.play(rig, bpy.data.actions["Sentinel_Idle_Shared"])
    scene.frame_set(1)
    rs.setup_render(cfg, SAMPLES)
    lights = rs.setup_lights(cfg, cfg["lighting"]["preset"])
    cam = rs.Camera(cfg)
    report = {"lights": lights["preset"], "px_per_m": cam.ppm, "close_px_per_m": CLOSE_PPM, "sol_iron": sol, "frames": {}}

    def shoot(label):
        for facing in ((3, 1, 0, 2, 4, 5, 6, 7) if label in ("before", "after") else (3, 1)):
            root.rotation_euler.z = math.radians((3 - facing) * 45)
            bpy.context.view_layer.update()
            # the game view
            cam.cam.data.ortho_scale = max(cam.W, cam.H) / cam.ppm
            cam.cam.location = cam.loc
            scene.render.resolution_x, scene.render.resolution_y = cam.W, cam.H
            path = OUT / f"{label}_f{facing}_game.png"
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            # the helmet's own pixels: the same frame with every other mesh a holdout, so only where the frame shows
            # the helmet (not where the shield's rim or a hand stands in front of it)
            keep = {o: o.is_holdout for o in bpy.data.objects if o.type == "MESH"}
            for o in keep:
                o.is_holdout = o != helmet
            mpath = OUT / f"{label}_f{facing}_game_mask.png"
            scene.render.filepath = str(mpath)
            bpy.ops.render.render(write_still=True)
            for o, h in keep.items():
                o.is_holdout = h
            px, mask = pixels(path), pixels(mpath)[:, :, 3] > 0.5
            rgb = px[:, :, :3][mask]
            rgb8 = np.round(rgb * 255)
            lum = rgb @ np.array([0.2126, 0.7152, 0.0722])
            report["frames"][f"{label}_f{facing}"] = {
                "helmet_px": int(mask.sum()), "max_rgb8": [int(v) for v in rgb8.max(axis=0)],
                "p99_luminance8": round(float(np.percentile(lum, 99)) * 255, 1),
                "mean_luminance8": round(float(lum.mean()) * 255, 1),
                "clipped_px": int(np.all(rgb8 >= 255, axis=1).sum()),
                "near_white_px": int(np.all(rgb8 >= 240, axis=1).sum())}
            if facing not in (3, 1):
                continue
            # the close-up: the same direction, centred on the helmet (its skinned mesh's middle)
            cam.cam.data.ortho_scale = 0.5
            centre = ac.world_mesh(helmet)[0].mean(axis=0)
            cam.cam.location = tuple(np.array(centre) - np.array(cam.d) * cfg["camera"]["distance_m"])
            scene.render.resolution_x = scene.render.resolution_y = int(0.5 * CLOSE_PPM)
            scene.render.filepath = str(OUT / f"{label}_f{facing}_close.png")
            bpy.ops.render.render(write_still=True)
        root.rotation_euler.z = 0.0

    if "sweep" in sys.argv:                            # candidate steels: (linear base grey, roughness)
        sg.steel_helmet()
        mat = bpy.data.materials["Sentinel_Helmet_Steel"]
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        sweep = [tuple(float(v) for v in c.split("/")) for c in sys.argv[sys.argv.index("sweep") + 1:]] or [
            (0.40, 0.30), (0.30, 0.30), (0.22, 0.30), (0.30, 0.35), (0.22, 0.35), (0.16, 0.35), (0.26, 0.40), (0.20, 0.40)]
        for base, rough in sweep:
            bsdf.inputs["Base Color"].default_value = (base, base * 1.05, base * 1.12, 1.0)
            bsdf.inputs["Roughness"].default_value = rough
            shoot(f"sweep_{base:.2f}_{rough:.2f}")
        (OUT / "sweep.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        for k, v in report["frames"].items():
            print("##", k, v["max_rgb8"], "clipped", v["clipped_px"], "p99", v["p99_luminance8"], "mean", v["mean_luminance8"])
        return
    shoot("before")
    sg.steel_helmet()
    shoot("after")
    report["steel"] = sg.STEEL
    (OUT / "helmet.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    for k, v in report["frames"].items():
        print("##", k, json.dumps(v))


main()

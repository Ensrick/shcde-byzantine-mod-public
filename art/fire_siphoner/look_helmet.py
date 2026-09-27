"""Fire Siphoner metal look check (the author, 2026-09-27: "All the troops helmets should look metallic"): his brass
helmet, plates and shoulder guards before and after fs_look.metal_look, at the rest's phase 16.

  - Before: the reviews as they were made (Workbench, studio light, specular lighting on) and the in-game
    sprites (Cycles with the sprite rig's key, fill and world: art/hoplite/sprites/sprite_config.json), both
    with the blend's materials.
  - After: the metal look, rendered as the sprites are, which the reviews now are too (fs_look.review_render).
Each close up (450 px/m) and at the game scale (57.37 px/m, facings 1 and 3). At the game scale the helmet's
pixels (a helmet-only pass) are counted for blown-out highlights: white (every channel 250 or more) and
clipped (any channel 254 or more).

Run from the repository root, then compose review/helmet_look.png:
  blender --background -t 2 --factory-startup --python-exit-code 1 art/fire_siphoner/Fire_Siphoner_Actions.blend \
      --python art/fire_siphoner/look_helmet.py
  py -3 art/fire_siphoner/compose_look.py
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools"))
import fs_look  # noqa: E402
import anim_cookbook as ac  # noqa: E402

OUT = HERE / "_work" / "helmet"
POSE = ("Fire_Siphoner_Rest", 16)
TURN = {1: 90.0, 3: 0.0}                     # the turntable per game facing, as the review scripts turn it
CLOSE = {"ppm": 450.0, "size": (360, 300), "from": Vector((-1.0, -1.6, 0.55))}   # his front right, above
GAME = {"ppm": 57.37, "size": (130, 160), "target": (0.0, -0.2, 1.0),
        "dir": (0.0, math.cos(math.radians(30)), -math.sin(math.radians(30)))}


def snapshot():
    """The metal parts' materials as they are now: node metallic and roughness, display values and colour."""
    out = {}
    for obj_name, names in fs_look.METAL_PARTS.items():
        for s in bpy.data.objects[obj_name].material_slots:
            m = s.material
            if m and m.name in names:
                bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                out[m.name] = (bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value,
                               m.metallic, m.roughness, tuple(m.diffuse_color))
    return out


def restore(snap):
    for name, (metallic, rough, vm, vr, colour) in snap.items():
        m = bpy.data.materials[name]
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metallic, rough
        m.metallic, m.roughness, m.diffuse_color = vm, vr, colour


def workbench(scene):
    """The review scripts' render settings as they were (before fs_look)."""
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.render_aa = "8"
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "TEXTURE"
    sh.show_shadows, sh.show_cavity, sh.show_object_outline, sh.show_specular_highlight = True, False, False, True
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    scene.render.film_transparent = True


def camera(scene, target, direction, ppm, size):
    cam = bpy.data.objects.get("FS_Look_Camera")
    if cam is None:
        cam = bpy.data.objects.new("FS_Look_Camera", bpy.data.cameras.new("FS_Look_Camera"))
        scene.collection.objects.link(cam)
    d = Vector(direction).normalized()
    cam.data.type, cam.data.ortho_scale = "ORTHO", max(size) / ppm
    cam.data.clip_start, cam.data.clip_end = 0.1, 60.0
    cam.location = Vector(target) - d * 20.0
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    bpy.context.view_layer.update()


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return str(path)


def main():
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    root = bpy.data.objects["Shared_Humanoid_Height"]
    ac.play(rig, bpy.data.actions[POSE[0]])
    scene.frame_set(POSE[1])
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    helmet = bpy.data.objects["Byzantine_Fitted_Helmet"]
    head = rig.matrix_world @ rig.pose.bones["Head"].head + Vector((0.0, 0.0, 0.06))
    before = snapshot()
    fs_look.metal_look()
    after = snapshot()
    OUT.mkdir(parents=True, exist_ok=True)

    def look(tag):
        root.rotation_euler.z = 0.0
        camera(scene, head, -CLOSE["from"], CLOSE["ppm"], CLOSE["size"])
        paths = {"close": render(scene, OUT / f"{tag}_close.png")}
        for f, turn in TURN.items():
            root.rotation_euler.z = math.radians(turn)
            camera(scene, GAME["target"], GAME["dir"], GAME["ppm"], GAME["size"])
            paths[f"g{f}"] = render(scene, OUT / f"{tag}_g{f}.png")
        root.rotation_euler.z = 0.0
        bpy.context.view_layer.update()
        return paths

    shots = {}
    for key, snap, setup in (("review before", before, workbench),
                             ("sprite before", before, lambda s: fs_look.review_render(s, transparent=True)),
                             ("after", after, lambda s: fs_look.review_render(s, transparent=True))):
        restore(snap)
        setup(scene)
        shots[key] = look(key.replace(" ", "_"))

    workbench(scene)                                         # the helmet alone, for its pixels at the game scale
    hidden = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and o is not helmet]
    for o in hidden:
        o.hide_render = True
    masks = {}
    for f, turn in TURN.items():
        root.rotation_euler.z = math.radians(turn)
        camera(scene, GAME["target"], GAME["dir"], GAME["ppm"], GAME["size"])
        masks[f"g{f}"] = render(scene, OUT / f"mask_g{f}.png")
    root.rotation_euler.z = 0.0
    for o in hidden:
        o.hide_render = False

    def pixels(path):
        img = bpy.data.images.load(path)
        a = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)
        bpy.data.images.remove(img)
        return np.round(a * 255.0)

    counts = {}
    for key, paths in shots.items():
        c = {"helmet_px": 0, "white_px": 0, "clipped_px": 0, "brightest": 0}
        for view, mask_path in masks.items():
            m = pixels(mask_path)[..., 3] > 127
            px = pixels(paths[view])[..., :3][m]
            c["helmet_px"] += int(m.sum())
            c["white_px"] += int((px >= 250).all(axis=1).sum())
            c["clipped_px"] += int((px >= 254).any(axis=1).sum())
            c["brightest"] = max(c["brightest"], int(px.max()))
        counts[key] = c
        print(f"## {key}: the helmet at 57.37 px/m (facings 1 and 3):", c)

    names = {"review before": ["before: reviews", "(Workbench)"], "sprite before": ["before: in game", "(Cycles)"],
             "after": ["after: reviews", "and in game", "(Cycles)"]}
    close_rows = [{"label": names[k], "paths": [p["close"]], "labels": ["450 px/m"]} for k, p in shots.items()]
    game_rows = [{"label": names[k], "paths": [p[f"g{f}"] for f in TURN], "labels": [f"facing {f}" for f in TURN],
                  "scale": 3, "bg": "game"} for k, p in shots.items()]
    old = {k: (round(v[0], 2), round(v[1], 2)) for k, v in before.items()}
    notes = [f"Before: the reviews were rendered in Workbench, which reads none of the metal in the blend's materials "
             f"(metallic, roughness: {old}); the in-game sprites (Cycles, the sprite rig) read it.",
             f"After: helmet, plates and shoulder guards metallic {fs_look.METAL['metallic']}, roughness "
             f"{fs_look.METAL['roughness']}, their brass colour kept (fs_look.metal_look), and the reviews rendered as "
             f"the sprites are (fs_look.review_render), so they show what the game will.",
             "The helmet at 57.37 px/m, facings 1 and 3 together (white: every channel 250 or more; clipped: any "
             "channel 254 or more): " + "; ".join(f"{k} {v['white_px']} white and {v['clipped_px']} clipped of "
                                                f"{v['helmet_px']} px" for k, v in counts.items()) + "."]
    path = OUT / "look.json"
    path.write_text(json.dumps({"blocks": [{"heading": "Close up", "custom_rows": close_rows},
                                           {"heading": "At the game scale, 57.37 px/m, enlarged 3x",
                                            "custom_rows": game_rows}],
                                "title": "Fire Siphoner: metal look, before and after", "notes": notes}, indent=1), encoding="utf-8")
    print("## wrote", path)


if __name__ == "__main__":
    main()

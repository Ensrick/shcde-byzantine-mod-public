"""Fire Siphoner metal look check (the author, 2026-09-27: "All the troops helmets should look metallic"): his brass
helmet, coat plates and shoulder guards before and after fs_look.metal_look, at the rest's phase 16.

  - Before: the reviews as they were made (Workbench, studio light, specular lighting on) and the in-game
    sprites (Cycles with the sprite rig's key, fill and world: art/hoplite/sprites/sprite_config.json), both
    with the blend's materials.
  - After: the metal look, rendered as the sprites are, which the reviews now are too (fs_look.review_render).
Close up (450 px/m), and through the atlas camera (render_sprites.Camera: 57.37 px/m, 30 deg down) in the 8
facings. There, the helmet's and the coat's pixels (a flat-colour pass, one colour per part) are counted for
blown-out highlights: white (every channel 250 or more, and its largest patch) and clipped (any channel 254 or
more; on brass mostly the red channel of a bright gold).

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
sys.path.insert(0, str(HERE.parent / "hoplite" / "sprites"))
import fs_look  # noqa: E402
import anim_cookbook as ac  # noqa: E402
import render_sprites as rs  # noqa: E402

OUT = HERE / "_work" / "helmet"
POSE = ("Fire_Siphoner_Rest", 16)
CLOSE = {"ppm": 450.0, "size": (360, 300), "from": Vector((-1.0, -1.6, 0.55))}   # his front right, above
PARTS = {"helmet": (1.0, 0.0, 0.0, 1.0), "coat": (0.0, 1.0, 0.0, 1.0)}           # flat-pass colours
CFG = json.loads((HERE.parent / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))


def snapshot():
    """The metal parts' materials as they are now: node metallic and roughness, display values and colour."""
    out = {}
    for obj_name, (_part, names) in fs_look.METAL_PARTS.items():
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


def workbench(scene, transparent=True):
    """The review scripts' render settings as they were (before fs_look)."""
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.render_aa = "8"
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "TEXTURE"
    sh.show_shadows, sh.show_cavity, sh.show_object_outline, sh.show_specular_highlight = True, False, False, True
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    scene.render.film_transparent = transparent


def close_camera(scene, target):
    cam = bpy.data.objects.get("FS_Look_Camera")
    if cam is None:
        cam = bpy.data.objects.new("FS_Look_Camera", bpy.data.cameras.new("FS_Look_Camera"))
        scene.collection.objects.link(cam)
    d = -CLOSE["from"].normalized()
    cam.data.type, cam.data.ortho_scale = "ORTHO", max(CLOSE["size"]) / CLOSE["ppm"]
    cam.data.clip_start, cam.data.clip_end = 0.1, 60.0
    cam.location = Vector(target) - d * 20.0
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = CLOSE["size"]
    scene.render.resolution_percentage = 100
    bpy.context.view_layer.update()


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return str(path)


def pixels(path):
    img = bpy.data.images.load(str(path))
    a = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)
    bpy.data.images.remove(img)
    return np.round(a * 255.0)


def patches(mask):
    """The sizes of the 4-connected patches of a boolean image, largest first."""
    seen, sizes = np.zeros_like(mask), []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        stack, n = [(y, x)], 0
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            n += 1
            for yy, xx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    stack.append((yy, xx))
        sizes.append(n)
    return sorted(sizes, reverse=True)


def crop_all(paths, tag):
    """The 8 facings cropped to the figure's box over all of them (the atlas canvas is mostly empty)."""
    imgs = [bpy.data.images.load(p) for p in paths]
    arrays = [np.array(i.pixels[:]).reshape(i.size[1], i.size[0], 4) for i in imgs]
    alpha = np.max([a[..., 3] for a in arrays], axis=0) > 0.01
    ys, xs = np.nonzero(alpha)
    y0, y1, x0, x1 = max(0, ys.min() - 2), ys.max() + 3, max(0, xs.min() - 2), xs.max() + 3
    out = []
    for img, a, p in zip(imgs, arrays, paths):
        sub = a[y0:y1, x0:x1].copy()
        new = bpy.data.images.new(f"crop_{tag}", sub.shape[1], sub.shape[0], alpha=True)
        new.pixels[:] = sub.ravel()
        path = OUT / (Path(p).stem + "_crop.png")
        new.filepath_raw, new.file_format = str(path), "PNG"
        new.save()
        bpy.data.images.remove(new)
        bpy.data.images.remove(img)
        out.append(str(path))
    return out


def main():
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    root = bpy.data.objects["Shared_Humanoid_Height"]
    ac.play(rig, bpy.data.actions[POSE[0]])
    scene.frame_set(POSE[1])
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    head = rig.matrix_world @ rig.pose.bones["Head"].head + Vector((0.0, 0.0, 0.06))
    before = snapshot()
    fs_look.metal_look()
    after = snapshot()
    OUT.mkdir(parents=True, exist_ok=True)
    facings = range(8)

    def atlas_views(tag):
        """The atlas camera in the 8 facings (the turntable turned by (3 - facing) x 45 deg)."""
        rs.Camera(CFG)
        paths = []
        for f in facings:
            root.rotation_euler.z = math.radians((3 - f) * 45.0)
            bpy.context.view_layer.update()
            paths.append(render(scene, OUT / f"{tag}_f{f}.png"))
        root.rotation_euler.z = 0.0
        bpy.context.view_layer.update()
        return paths

    shots = {}
    for key, snap, setup in (("review before", before, workbench),
                             ("sprite before", before, lambda s: fs_look.review_render(s, transparent=True)),
                             ("after", after, lambda s: fs_look.review_render(s, transparent=True))):
        restore(snap)
        setup(scene)
        tag = key.replace(" ", "_")
        close_camera(scene, head)
        shots[key] = {"close": render(scene, OUT / f"{tag}_close.png"), "atlas": atlas_views(tag)}

    # the flat pass: the helmet's brass red, the coat's green, everything else black, no antialiasing
    workbench(scene)
    scene.display.render_aa = "OFF"
    scene.display.shading.light, scene.display.shading.color_type = "FLAT", "MATERIAL"
    scene.display.shading.show_shadows = scene.display.shading.show_specular_highlight = False
    colours = {m.name: tuple(m.diffuse_color) for m in bpy.data.materials}
    for m in bpy.data.materials:
        m.diffuse_color = (0.0, 0.0, 0.0, 1.0)
    for _obj, (part, names) in fs_look.METAL_PARTS.items():
        for n in names:
            bpy.data.materials[n].diffuse_color = PARTS[part]
    masks = atlas_views("mask")
    for m in bpy.data.materials:
        m.diffuse_color = colours[m.name]

    counts = {}
    for key in ("sprite before", "after"):
        c = {}
        for part, col in PARTS.items():
            px = white = clipped = 0
            biggest = []
            for mask_path, path in zip(masks, shots[key]["atlas"]):
                mask = pixels(mask_path)
                sel = (mask[..., 3] > 127) & np.all(np.abs(mask[..., :3] - np.array(col[:3]) * 255.0) < 60, axis=2)
                rgb = pixels(path)[..., :3]
                w = sel & (rgb >= 250).all(axis=2)
                px += int(sel.sum())
                white += int(w.sum())
                clipped += int((sel & (rgb >= 254).any(axis=2)).sum())
                biggest += patches(w)[:1]
            c[part] = {"px": px, "white": white, "largest_white_patch": max(biggest, default=0), "clipped": clipped}
        counts[key] = c
        print(f"## {key}: at 57.37 px/m, 8 facings:", c)

    names = {"review before": ["before: reviews", "(Workbench)"], "sprite before": ["before: in game", "(Cycles)"],
             "after": ["after: reviews", "and in game", "(Cycles)"]}
    close_rows = [{"label": names[k], "paths": [s["close"]], "labels": ["450 px/m"]} for k, s in shots.items()]
    game_rows = [{"label": names[k], "paths": crop_all(s["atlas"], k.replace(" ", "_")),
                  "labels": [f"facing {f}" for f in facings], "scale": 3, "bg": "game"} for k, s in shots.items()]
    old = {k: (round(v[0], 2), round(v[1], 2)) for k, v in before.items()}
    (hm, hr), (cm, cr) = fs_look.METAL["helmet"], fs_look.METAL["coat"]

    def say(c):
        return "; ".join(f"{part} {v['white']} white (largest patch {v['largest_white_patch']} px), {v['clipped']} "
                         f"clipped, of {v['px']} px" for part, v in c.items())
    notes = [f"Before: the reviews were rendered in Workbench, which reads none of the metal in the blend's materials "
             f"(metallic, roughness: {old}); the in-game sprites (Cycles, the sprite rig) read it.",
             f"After (fs_look.metal_look): the helmet metallic {hm}, roughness {hr}; the coat's plates and shoulder "
             f"guards {cm} and {cr}, softer, as Sol's lamellar is on every unit; their brass colour kept. The reviews "
             f"render as the sprites do (fs_look.review_render), so they show what the game will.",
             f"At 57.37 px/m, the 8 facings together (white: every channel 250 or more; clipped: any channel 254 or "
             f"more, on brass mostly the red of a bright gold): in game before: {say(counts['sprite before'])}. "
             f"After: {say(counts['after'])}. The shoulder guards do not show (under the coat)."]
    path = OUT / "look.json"
    path.write_text(json.dumps({"blocks": [{"heading": "Close up", "custom_rows": close_rows},
                                           {"heading": "The atlas camera, 57.37 px/m, the 8 facings, enlarged 3x",
                                            "custom_rows": game_rows}],
                                "title": "Fire Siphoner: metal look, before and after", "notes": notes}, indent=1),
                    encoding="utf-8")
    print("## wrote", path)


if __name__ == "__main__":
    main()

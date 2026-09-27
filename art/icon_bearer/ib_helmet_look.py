"""Icon Bearer metal look check (the author, 2026-09-27: "All the troops helmets should look metallic"): his brass
helmet, plates and shoulder guards before and after ib_common.metal_look, at the idle's phase 1.

  - Before: the reviews as they were made (b1's Workbench) and the in-game sprites (Cycles with the sprite rig's
    key, fill and world: art/hoplite/sprites/sprite_config.json), both with the blend's materials.
  - After: the metal look, rendered as the sprites are, which the reviews now are too (ib_common.setup_render).
Each close up (450 px/m) and at the game scale (57.37 px/m, facings 1 and 3). At the game scale the helmet's
pixels (a helmet-only pass) are counted for blown-out highlights: white (every channel 250 or more) and
clipped (any channel 254 or more).

Run from the repository root, then compose review/helmet_look.png:
  blender --background -t 2 --factory-startup --python-exit-code 1 art/icon_bearer/outfit_icon_bearer_brass.blend \
      --python art/icon_bearer/ib_helmet_look.py
  py -3 art/icon_bearer/ib_sheet.py helmet look
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ib_common as ib  # noqa: E402
from ib_common import b1, vc, uvec  # noqa: E402

NAME = "helmet"
OUT = ib.WORK / NAME
CLOSE = {"ppm": 450.0, "size": (360, 300), "from": uvec(fwd=1.6, right=1.0, up=0.55)}   # his front right, above
GAME = {"ppm": vc.PPM_GAME, "size": (120, 150), "target": (0.0, 0.0, 0.95), "facings": (1, 3)}


def snapshot():
    """The metal parts' materials as they are now: node metallic and roughness, display metallic, roughness
    and colour."""
    out = {}
    for obj_name, names in ib.METAL_PARTS.items():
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


def camera(scene, target, direction, ppm, size):
    cam = bpy.data.objects.get("IB_Look_Camera")
    if cam is None:
        cam = bpy.data.objects.new("IB_Look_Camera", bpy.data.cameras.new("IB_Look_Camera"))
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
    ctx = b1.Ctx()
    assert ctx.uniform and Path(bpy.data.filepath).name == ib.OUTFIT.name, f"open {ib.OUTFIT}"
    scene = ctx.scene
    refs = b1.references(ctx)
    body = vc.Body(ctx, refs)
    before = snapshot()
    ib.setup(ctx)                                            # the hands, and metal_look
    after = snapshot()
    b1.apply_pose(ctx, body.base)
    ib.attach_sword(ctx)
    icon = ib.build_icon(ctx)
    idle = json.loads((ib.DATA / "idle.json").read_text(encoding="utf-8"))["actions"]["Icon_Bearer_Idle_Phases"]
    pose = {n: (Quaternion(idle["rotation_quaternion"][n][0]),
                Vector(idle["location"][n][0]) if n in idle["location"] else Vector()) for n in b1.BODY}
    b1.apply_pose(ctx, pose)
    icon.matrix_world = ctx.rig.matrix_world @ Matrix(idle["props_armature_space"]["icon"][0])
    if ctx.ground:
        ctx.ground.hide_render = True
    helmet = bpy.data.objects["Byzantine_Fitted_Helmet"]
    head = ctx.rig.matrix_world @ ctx.rig.pose.bones["Head"].head + Vector((0.0, 0.0, 0.06))
    OUT.mkdir(parents=True, exist_ok=True)

    def look(tag):
        paths = {"close": (camera(scene, head, -CLOSE["from"], CLOSE["ppm"], CLOSE["size"]),
                           render(scene, OUT / f"{tag}_close.png"))[1]}
        for f in GAME["facings"]:
            ctx.turntable.rotation_euler.z = b1.facing_turn(f)
            camera(scene, GAME["target"], b1.GAME_DIR, GAME["ppm"], GAME["size"])
            paths[f"g{f}"] = render(scene, OUT / f"{tag}_g{f}.png")
        ctx.turntable.rotation_euler.z = 0.0
        bpy.context.view_layer.update()
        return paths

    shots = {}
    for key, snap, setup in (("review before", before, ib._B1_SETUP_RENDER),     # b1's Workbench
                             ("sprite before", before, ib.setup_render),         # Cycles, the sprite rig
                             ("after", after, ib.setup_render)):
        restore(snap)
        setup(ctx, True)
        shots[key] = look(key.replace(" ", "_"))

    # the helmet alone, for its pixels at the game scale
    ib._B1_SETUP_RENDER(ctx, True)
    hidden = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and o is not helmet]
    for o in hidden:
        o.hide_render = True
    masks = {}
    for f in GAME["facings"]:
        ctx.turntable.rotation_euler.z = b1.facing_turn(f)
        camera(scene, GAME["target"], b1.GAME_DIR, GAME["ppm"], GAME["size"])
        masks[f"g{f}"] = render(scene, OUT / f"mask_g{f}.png")
    ctx.turntable.rotation_euler.z = 0.0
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
    game_rows = [{"label": names[k], "paths": [p[f"g{f}"] for f in GAME["facings"]],
                  "labels": [f"facing {f}" for f in GAME["facings"]], "scale": 3, "bg": "game"} for k, p in shots.items()]
    blocks = [{"heading": "Close up", "custom_rows": close_rows},
              {"heading": "At the game scale, 57.37 px/m, enlarged 3x", "custom_rows": game_rows}]
    old = {k: (round(v[0], 2), round(v[1], 2)) for k, v in before.items()}
    notes = [f"Before: the reviews were rendered in Workbench, which reads none of the metal in the blend's materials "
             f"(metallic, roughness: {old}) and showed the brass as flat yellow; the in-game sprites (Cycles, the sprite "
             f"rig) read it.",
             f"After: helmet, plates and shoulder guards metallic {ib.METAL['metallic']}, roughness "
             f"{ib.METAL['roughness']}, their brass colour kept (ib_common.metal_look, in setup() for every state), and "
             f"the reviews rendered as the sprites are (ib_common.setup_render), so they show what the game will.",
             "The helmet at 57.37 px/m, facings 1 and 3 together (white: every channel 250 or more; clipped: any "
             "channel 254 or more): " + "; ".join(f"{k} {v['white_px']} white and {v['clipped_px']} clipped of "
                                                f"{v['helmet_px']} px" for k, v in counts.items()) + "."]
    path = OUT / "look.json"
    path.write_text(json.dumps({"state": NAME, "blocks": blocks, "title": "Icon Bearer: metal look, before and after", "notes": notes, "per_row": 4},
                               indent=1), encoding="utf-8")
    print("## wrote", path)


if __name__ == "__main__":
    main()

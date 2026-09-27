"""Look 2's review renders (NOTES.md, "Look 2"), in Cycles with the sprite rig's lights and samples, for the look the
run is in: VANGUARD_LOOK=1 renders "now", VANGUARD_LOOK=2 "new", into art/vanguard/_work/look2/<now|new>/ with
<now|new>.json listing them. All his gear on, the shield in palette 1 ("sample"); nothing is saved.

  - game scale (the sprite camera, 57.37 px/m): the idle's guard (A01) from his right, the front and his left; the
    walk (phase 4); every phase of the throw from the front and from his right, with where the javelin's grip and
    point fall in each frame (<now|new>.json "javelin"); the sword thrust (12); the backward death (14) in the
    3-javelin kit; the idle front in the 2-javelin kit (one spare), the 1-javelin kit (none) and the sword kit;
  - close up, on a camera of its own (the same lights): the waist (the lamellar's new edge, the belt and the
    skirt) front, side and back, the javelins, spares and shield hidden; his right arm and leg (the sleeves and
    trousers) and his lower legs (the trousers and boots), the javelin hidden; the shield hand's grip seen from
    his body's side of the shield, everything but his arms, the shield and the spares hidden; his left hip from
    behind and to the left, sheathed (javelin kit) and empty (sword kit).

  set VANGUARD_LOOK=2
  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/look2_review.py
"""
import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "art" / "hoplite" / "sprites"))
import core_common as c  # noqa: E402
import gear_kit as gk  # noqa: E402
import render_sprites as rs  # noqa: E402
import vanguard_gear  # noqa: E402

LOOK = vanguard_gear.LOOK
NAME = {"1": "now", "2": "new"}[LOOK]
WORK = HERE.parent / "_work" / "look2" / NAME
CFG = json.loads((REPO / "art" / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
# (tag, action, frame, javelins (3, 2, 1; 0 the sword kit), facing)
GAME = (("idle_front", "Vanguard_Idle_Javelin", 1, 3, 3), ("idle_side", "Vanguard_Idle_Javelin", 1, 3, 1),
        ("idle_left", "Vanguard_Idle_Javelin", 1, 3, 5), ("walk_04", "Vanguard_Walk_Javelin", 9, 3, 3),
        ("thrust_12", "Vanguard_Sword_Thrust", 12, 0, 3), ("death_back_14", "death:back", 14, 3, 3),
        ("kit2_idle", "Vanguard_Idle_Javelin", 1, 2, 3), ("kit1_idle", "Vanguard_Idle_Javelin", 1, 1, 3),
        ("sword_idle", "Vanguard_Idle_Sword", 1, 0, 3)) + tuple(
    (f"throw_{p:02d}_f{f}", "Vanguard_Throw", p, 3, f) for f in (3, 1) for p in range(1, 33))
SIZE = 480                                   # px, the close-ups' square


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return Path(path).relative_to(REPO).as_posix()


def pose(action, frame, javelins):
    """The frame posed with its props as the Vanguard's render scripts show them (war_helmet_review.pose)."""
    import kits
    melee = bpy.data.objects["Vanguard_Kite_Shield_Melee"]
    copies = [o for o in bpy.data.objects if o.name.startswith("Vanguard_Death_") and o.type == "MESH"]
    for o in copies:
        o.hide_render = True
    melee.hide_render = True
    if action.startswith("death:"):
        spec = kits.death(action.split(":")[1], "javelin3" if javelins else "sword")
        c.ac.play(c.RIG, bpy.data.actions[spec["action"]])
        kits.show(javelins)
        for o in (c.SHIELD, c.SWORD, c.JAVELIN, *c.SPARES):
            o.hide_render = True
        for key, name in spec["props"].items():
            copy = bpy.data.objects["Vanguard_Death_" + key.capitalize()]
            c.ac.play(copy, bpy.data.actions[name])
            copy.hide_render = False
    elif action == "Vanguard_Sword_Thrust":
        c.ac.play(c.RIG, bpy.data.actions[action])
        kits.show(0)
        c.SHIELD.hide_render = True                  # the rebuilt attacks' own shield, on its own path
        melee.hide_render = False
        c.ac.play(melee, bpy.data.actions["Vanguard_Kite_Shield_Melee_Path"])
    else:
        c.ac.play(c.RIG, bpy.data.actions[action])
        path = "Vanguard_Throw_Javelin_Path" if action == "Vanguard_Throw" else action + "_Javelin_Path"
        if bpy.data.actions.get(path):
            c.ac.play(c.JAVELIN, bpy.data.actions[path])
        kits.show(javelins)
        if action == "Vanguard_Throw":               # gone from the release, as in the atlas and the stock frames
            c.JAVELIN.hide_render = not kits.javelin_shown(frame)
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    worn = vanguard_gear.install("sample")
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    cam = rs.Camera(CFG)
    rs.setup_lights(CFG, CFG["lighting"]["preset"])
    rs.setup_render(CFG, CFG["render"]["samples"])
    sprite = (cam.cam.location.copy(), cam.cam.rotation_euler.copy(), cam.cam.data.ortho_scale)
    out = {"look": LOOK, "game": {}, "close": {}}

    def game(tag, facing):
        c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
        bpy.context.view_layer.update()
        cam.cam.location, cam.cam.rotation_euler, cam.cam.data.ortho_scale = sprite
        scene.render.resolution_x, scene.render.resolution_y = cam.W, cam.H
        scene.camera = cam.cam
        return render(WORK / f"{tag}.png")

    out["javelin"] = {}
    for tag, action, frame, javelins, facing in GAME:
        pose(action, frame, javelins)
        out["game"][tag] = game(tag, facing)
        if tag.startswith("throw_"):                 # where the javelin lies in the frame: its grip and its point
            m = c.JAVELIN.matrix_world
            ends = {}
            for end, z in (("grip", 0.0), ("point", 0.95)):
                u, v, _depth = world_to_camera_view(scene, cam.cam, m @ Vector((0.0, 0.0, z)))
                ends[end] = [round(u * cam.W, 1), round((1.0 - v) * cam.H, 1)]
            out["javelin"][tag] = ends
    # close-ups on a camera of their own, square, the same lights
    close = gk.ensure_camera("Look2_Close_Cam")
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.camera = close

    def shot(tag, target, direction, ortho, clip_start=29.0, hide=()):
        kept = [(o, o.hide_render) for o in hide]
        for o in hide:
            o.hide_render = True
        close.data.clip_start, close.data.clip_end = clip_start, 60.0
        gk.aim_camera(close, target, direction, ortho)
        out["close"][tag] = render(WORK / f"close_{tag}.png")
        for o, h in kept:
            o.hide_render = h

    c.ROOT.rotation_euler.z = 0.0
    pose("Vanguard_Idle_Javelin", 1, 3)
    props = [c.SHIELD, c.JAVELIN, *c.SPARES]
    for view, d in (("front", (0, 1, -0.12)), ("side", (-1, 0, -0.12)), ("back", (0, -1, -0.12))):
        shot(f"waist_{view}", Vector((0, 0, 0.95)), d, 0.5, hide=props)
    shot("arm_and_leg", Vector((0.05, 0, 0.85)), (0.55, 1, -0.1), 1.5, hide=[c.JAVELIN])
    shot("lower_legs", Vector((0, 0, 0.35)), (0.2, 1, -0.05), 0.75, hide=props)
    # the grip, from his body's side of the shield, with everything but his arms, the shield and the spares hidden
    S = c.SHIELD.matrix_world
    normal = S.to_3x3().col[1].normalized()
    fist = c.RIG.matrix_world @ c.RIG.pose.bones["hand_l"].matrix @ Vector((0.03, 0.09, 0.0))
    keep = {"Male_Peasant_Arms", "Byzantine_Padded_Sleeve_L", c.SHIELD.name, *(s.name for s in c.SPARES)}
    others = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and o.name not in keep]
    shot("grip_behind_shield", fist, tuple(normal), 0.9, hide=others)
    # the hip from behind and to his left, sheathed and empty
    for tag, action, javelins in (("hip_sheathed", "Vanguard_Idle_Javelin", 3), ("hip_empty", "Vanguard_Idle_Sword", 0)):
        pose(action, 1, javelins)
        pelvis = c.RIG.matrix_world @ c.RIG.pose.bones["pelvis"].head
        shot(tag, pelvis + Vector((0.2, 0.05, -0.2)), (-0.75, -0.66, -0.12), 1.0, hide=[c.SHIELD, *c.SPARES])
    c.ROOT.rotation_euler.z = 0.0
    out["worn"] = {k: v for k, v in worn.items() if k in ("look", "helmet", "scabbard", "team")}
    (WORK.parent / f"{NAME}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("## look2 review", NAME, len(out["game"]), "game frames,", len(out["close"]), "close-ups")


main()

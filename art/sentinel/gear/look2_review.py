"""Look 2's review renders (the hip quiver, hip_quiver.py; Faolan's helmet with its leather skirt, faolan_helmet.py),
lit and framed as the in-game atlas renders (Cycles, the sprite rig's camera at 57.37 px/m, its lights and samples;
art/hoplite/sprites/sprite_config.json), for the look the run has (SENTINEL_LOOK "1", now, or "2", with
SENTINEL_SKIRT "curtain" or "lappets"; run it once for each):
  - the idle's guard (phase 1) and walk phase 4 at facings 1, 3, 5 and 7;
  - the level shot's draw 1 and 2 (an arrow from the quiver), full draw (draw 6) and release 8 (the hand back to the
    quiver), facings 1 and 3;
  - the hip close up (200 px/m, the walk, from his front right);
  - the helmet close up (600 px/m, walk phase 4, the sprite camera's own view and light): from the front (facing 3),
    three-quarter (2), side (1) and back (7);
  - full draw (draw 8) close up (500 px/m, the sprite camera's view and light), his body turned so it is seen from
    his front and from his left;
  - the celebrate's phases 9-12 (the raised bow arm), facings 1 and 3.
Read only: the .blend is never saved. Writes art/sentinel/_work/look2_review/<look>/ (look1, look2_curtain,
look2_lappets); compose_look2.py (system Python) makes the review sheet.

  set SENTINEL_LOOK=2
  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/look2_review.py -Tag look2_review
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "hoplite" / "sprites"))
sys.path.insert(0, str(ART / "tools"))
import sentinel_gear as sg  # noqa: E402
import faolan_helmet as fh  # noqa: E402
import render_sprites as rs  # noqa: E402
import anim_cookbook as ac  # noqa: E402
import gear_kit as gk  # noqa: E402

LOOK = "look1" if sg.LOOK == "1" else f"look2_{fh.SKIRT_KIND}"
OUT = HERE.parent / "_work" / "look2_review" / LOOK
CFG = json.loads((ART / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
LOW = ("Sentinel_Bow_Low_Carry", "Sentinel_Bowstring_Low_Carry", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver")
CARRY = ("Sentinel_Bow_Carry", "Sentinel_Bowstring_Carry", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver")
FACINGS = (1, 3, 5, 7)
CLOSE_PPM = 200.0
HEAD_PPM = 600.0
HEAD_VIEWS = (("front", 3), ("three_quarter", 2), ("side", 1), ("back", 7))
SHOT = ("draw 1", "draw 2", "draw 6", "release 8")
DRAW_PPM = 500.0
CELEBRATE = ("Sentinel_Bow_Celebrate", "Sentinel_Bowstring_Celebrate", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver")


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def game_view(cam, turntable, facing):
    scene = bpy.context.scene
    turntable.rotation_euler.z = math.radians((3 - facing) * 45)
    bpy.context.view_layer.update()
    scene.camera = cam.cam
    cam.cam.data.ortho_scale = max(cam.W, cam.H) / cam.ppm
    cam.cam.location = cam.loc
    scene.render.resolution_x, scene.render.resolution_y = cam.W, cam.H


def head_view(cam, turntable, facing, size=0.46):
    """The sprite camera's direction and light, centred on his head, `size` m square at HEAD_PPM."""
    scene = bpy.context.scene
    rig = bpy.data.objects[fh.RIG]
    turntable.rotation_euler.z = math.radians((3 - facing) * 45)
    bpy.context.view_layer.update()
    centre = fh.head_frame(rig) @ Vector((0.0, 0.01, 0.03))
    scene.camera = cam.cam
    cam.cam.data.ortho_scale = size
    cam.cam.location = tuple(np.array(centre) - np.array(cam.d) * CFG["camera"]["distance_m"])
    scene.render.resolution_x = scene.render.resolution_y = int(size * HEAD_PPM)


def turned_view(cam, turntable, rig, toward, centre, size):
    """The sprite camera's direction and light on `centre` (armature space), the turntable turned so that the
    horizontal direction `toward` (armature space, as posed now with the turntable at rest) faces the camera."""
    scene = bpy.context.scene
    turntable.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    W = rig.matrix_world
    v = W.to_3x3() @ Vector(toward)
    v.z = 0.0
    c = -Vector(cam.d)
    c.z = 0.0
    turntable.rotation_euler.z = math.atan2(v.x * c.y - v.y * c.x, v.x * c.x + v.y * c.y)
    bpy.context.view_layer.update()
    world = rig.matrix_world @ Vector(centre)
    scene.camera = cam.cam
    cam.cam.data.ortho_scale = size
    cam.cam.location = tuple(np.array(world) - np.array(cam.d) * CFG["camera"]["distance_m"])
    scene.render.resolution_x = scene.render.resolution_y = int(size * DRAW_PPM)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    sg.dress()
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    root = bpy.data.objects["Shared_Humanoid_Height"]
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    rs.setup_render(CFG, CFG["render"]["samples"])
    rs.setup_lights(CFG, CFG["lighting"]["preset"])
    cam = rs.Camera(CFG)
    for label, action, frame, shows in (("idle", "Sentinel_Idle_Shared", 1, CARRY), ("walk", "Sentinel_Walk", 9, LOW)):
        for o in bpy.data.objects:
            if o.type == "MESH" and o.name.startswith("Sentinel_"):
                o.hide_render = o.name not in shows
        ac.play(rig, bpy.data.actions[action])
        scene.frame_set(frame)
        for facing in FACINGS:
            game_view(cam, root, facing)
            render(OUT / f"{label}_f{facing}.png")
        if label == "walk":
            for name, facing in HEAD_VIEWS:                # the helmet close up
                head_view(cam, root, facing)
                render(OUT / f"head_{name}.png")
            root.rotation_euler.z = 0.0                    # the hip close up, from his front right
            bpy.context.view_layer.update()
            close = gk.three_quarter_camera(name="Quiver_Review_Close")
            gk.aim_camera(close, (-0.18, -0.02, 1.02), (3.0, 2.2, -1.0), 0.9)
            scene.camera = close
            scene.render.resolution_x = scene.render.resolution_y = int(0.9 * CLOSE_PPM)
            render(OUT / "hip_close.png")
    root.rotation_euler.z = 0.0
    # the celebrate's raised bow arm
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("Sentinel_"):
            o.hide_render = o.name not in CELEBRATE
    ac.play(rig, bpy.data.actions["Sentinel_Celebrate"])
    ac.play(bpy.data.objects["Sentinel_Bow_Celebrate"], bpy.data.actions["Sentinel_Bow_Celebrate_Path"])
    for phase in (9, 10, 11, 12):
        scene.frame_set(phase)
        for facing in (1, 3):
            game_view(cam, root, facing)
            render(OUT / f"celebrate_p{phase:02d}_f{facing}.png")
    root.rotation_euler.z = 0.0
    # the shot, solved as build_shot.py solves it (its Sentinel: dressed again, which changes nothing more)
    sys.path.insert(0, str(HERE.parent / "b3"))
    import build_shot as bs
    bpy.context.view_layer.update()
    sen = bs.Sentinel()
    base = bs.shot_phases("level")
    prm = sen.search_grip(base, [sen.body_pose(s, pt)[0] for _b, _p, s, pt in base])
    frames, _rest = sen.solve("level", prm)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("Sentinel_"):
            o.hide_render = o not in (sen.bow, sen.arrow, sen.quiver, sen.shield, sen.string)
    rs.setup_render(CFG, CFG["render"]["samples"])
    for label in SHOT:
        f = next(fr for fr in frames if f"{fr['block']} {fr['phase']}" == label)
        sen.show(f)
        for facing in (1, 3):
            game_view(cam, sen.tt, facing)
            render(OUT / f"shot_{label.replace(' ', '')}_f{facing}.png")
    # full draw close up: his body turned to show him from his front (the chest's) and from his left (the target's)
    f = next(fr for fr in frames if (fr["block"], fr["phase"]) == ("draw", 8))
    sen.show(f)
    chest = f["pose"].m["spine_03"].to_3x3() @ f["pose"].rest["spine_03"].to_3x3().inverted()
    centre = (f["pose"].head("Head") + (f["pose"].m["hand_r"] @ sen.sock_r).translation) * 0.5
    for name, toward in (("front", chest @ Vector((0.0, -1.0, 0.0))), ("left", chest @ Vector((1.0, 0.0, 0.0)))):
        turned_view(cam, sen.tt, rig, toward, centre, 0.62)
        render(OUT / f"draw8_{name}.png")
    sen.tt.rotation_euler.z = 0.0
    print("## look", LOOK, "renders in", OUT)


main()

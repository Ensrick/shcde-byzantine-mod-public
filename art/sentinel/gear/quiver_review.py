"""The hip quiver's review renders, lit and framed as the in-game atlas renders (Cycles, the sprite rig's camera at
57.37 px/m, its lights and samples; art/hoplite/sprites/sprite_config.json), for the look the run has
(SENTINEL_LOOK "1", Sol's place, or "2", the hip quiver; run it once for each):
  - the idle's guard (phase 1) and walk phase 4 at facings 1, 3, 5 and 7;
  - the level shot's draw 1 and 2 (an arrow from the quiver) and release 8 (the hand back to it), facings 1 and 3;
  - the hip close up (200 px/m, the walk, from his front right).
Read only: the .blend is never saved. Writes art/sentinel/_work/quiver_review/look<look>/; compose_quiver.py (system
Python) makes the review sheet.

  set SENTINEL_LOOK=2
  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/quiver_review.py -Tag quiver_review
"""

import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "hoplite" / "sprites"))
sys.path.insert(0, str(ART / "tools"))
import sentinel_gear as sg  # noqa: E402
import render_sprites as rs  # noqa: E402
import anim_cookbook as ac  # noqa: E402
import gear_kit as gk  # noqa: E402

OUT = HERE.parent / "_work" / "quiver_review" / f"look{sg.LOOK}"
CFG = json.loads((ART / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
LOW = ("Sentinel_Bow_Low_Carry", "Sentinel_Bowstring_Low_Carry", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver")
CARRY = ("Sentinel_Bow_Carry", "Sentinel_Bowstring_Carry", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver")
FACINGS = (1, 3, 5, 7)
CLOSE_PPM = 200.0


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
        if label == "walk":                              # the hip close up, from his front right
            root.rotation_euler.z = 0.0
            bpy.context.view_layer.update()
            close = gk.three_quarter_camera(name="Quiver_Review_Close")
            gk.aim_camera(close, (-0.18, -0.02, 1.02), (3.0, 2.2, -1.0), 0.9)
            scene.camera = close
            scene.render.resolution_x = scene.render.resolution_y = int(0.9 * CLOSE_PPM)
            render(OUT / "hip_close.png")
    root.rotation_euler.z = 0.0
    # the shot, solved as build_shot.py solves it (its Sentinel: dressed again, which changes nothing more)
    sys.path.insert(0, str(HERE.parent / "b3"))
    import build_shot as bs
    root.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    sen = bs.Sentinel()
    base = bs.shot_phases("level")
    prm = sen.search_grip(base, [sen.body_pose(s, pt)[0] for _b, _p, s, pt in base])
    frames, _rest = sen.solve("level", prm)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("Sentinel_"):
            o.hide_render = o not in (sen.bow, sen.arrow, sen.quiver, sen.shield, sen.string)
    rs.setup_render(CFG, CFG["render"]["samples"])
    for label in ("draw 1", "draw 2", "release 8"):
        f = next(fr for fr in frames if f"{fr['block']} {fr['phase']}" == label)
        sen.show(f)
        for facing in (1, 3):
            game_view(cam, sen.tt, facing)
            render(OUT / f"shot_{label.replace(' ', '')}_f{facing}.png")
    sen.tt.rotation_euler.z = 0.0
    print("## look", sg.LOOK, "renders in", OUT)


main()

"""Varangian armour review (the author's stop gate before any re-render): nordwar's armour without its helmet and
mayconcorreia67's helmet worn (gear/armour.py) on all three loadouts, rendered in Cycles with the sprite rig's lights
and camera, as the in-game atlas renders them.

  - each loadout's idle guard (phase 1) at game facings 3 (front), 1 (his right side) and 7 (back), 57.37 px/m,
    and the front as he looks now (his outfit, before the armour) beside it;
  - motion: the melee contact, the celebrate's peak and a death's end, one per loadout, 57.37 px/m;
  - a close-up of the sword-and-shield loadout's guard at 400 px/m, front and back;
  - his face under the helmet: a close-up at FACE_PPM, front and three-quarter (game facing 2), with the helmet's
    mail aventail and without it, and at game scale (each loadout's guard, front and three-quarter), with its pixel
    place for the sheet's crop;
  - his weapon hand and wrist at the vambrace's end, each loadout's guard from his right side, at HAND_PPM;
  - the Danish axe's grips (b3/var_danish_grips.py's build in b3/_work/danish_grips, its axe with the longer round
    grip): the idle guard now and new at facings 3, 1 and 7, both fists close at HAND_PPM, and the chop's and the
    cut's key frames now and new (DANISH);
  - for every armour frame at game scale a mask (the helmet's metal red, the armour's torso green, its boots,
    splints and vambraces blue, all else black; Workbench, flat colours, no antialiasing) for
    armour_review_sheet.py's blown-pixel count.
Writes the renders and armour_review.json to art/varangian/_work/core/armour_review/; Varangian_Core.blend is
opened read only, never saved.

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend \
       -Script art/varangian/gear/armour_review.py -Tag armour_review
  py -3 art/varangian/gear/armour_review_sheet.py
  py -3 art/varangian/varangian_core_sheet.py armour_review
"""

import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "runtime" / "preview" / "tools"))
sys.path.insert(0, str(REPO / "art" / "hoplite" / "sprites"))
import varangian_core_common as core  # noqa: E402
import unit_varangian as uv  # noqa: E402
import render_sprites as rs  # noqa: E402
import armour  # noqa: E402

b1 = core.b1
OUT = core.WORK / "armour_review"
LOADOUTS = ("danish_axe", "sword_shield", "one_hand_axe")
VIEWS = {"front": 3, "side": 1, "back": 7}
MOTION = {"danish_axe": [("melee0", 7, 1), ("celebrate", 9, 3), ("deathA", 24, 3)],
          "sword_shield": [("melee1", 7, 1), ("celebrate", 9, 1), ("deathC", 24, 1)],
          "one_hand_axe": [("melee0", 7, 3), ("celebrate", 9, 5), ("deathB", 24, 3)]}
CLOSE = ("sword_shield_idle", 1, {"front": 3, "back": 7}, 400.0)
FACE_PPM, FACE_VIEWS = 900.0, {"front": 3, "three-quarter": 2}
HAND_PPM, HAND = 600.0, ("hand_r", 1)
MASK_COLOURS = {**{f"varangian_helmet_{p}": (1.0, 0.0, 0.0, 1.0) for p in ("steel", "silver", "gold", "mail")},
                "varangian_armour_torso": (0.0, 1.0, 0.0, 1.0), "varangian_armour_bg": (0.0, 0.0, 1.0, 1.0)}
# the Danish axe's new grips: the scratch build and its axe; the idle's facings; the chop's and the cut's keys
DANISH = {"dir": REPO / "art" / "varangian" / "b3" / "_work" / "danish_grips", "facings": VIEWS,
          "keys": [("melee0", 4, "chop loaded"), ("melee0", 7, "chop contact"), ("melee0", 9, "chop's end"),
                   ("melee1", 4, "cut wound up"), ("melee1", 7, "cut contact"), ("melee1", 9, "cut's end")],
          "key_facing": 1}
CFG = json.loads((REPO / "art" / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    assert path.is_file(), path
    return str(path)


def render_mask(scene, path):
    mats = {m.name: tuple(m.diffuse_color) for m in bpy.data.materials}
    sh, disp = scene.display.shading, scene.display
    kept = (scene.render.engine, sh.light, sh.color_type, disp.render_aa, sh.show_specular_highlight,
            sh.show_shadows, sh.show_cavity, sh.show_object_outline, scene.render.film_transparent)
    for m in bpy.data.materials:
        m.diffuse_color = MASK_COLOURS.get(m.name, (0.0, 0.0, 0.0, 1.0))
    scene.render.engine, sh.light, sh.color_type, disp.render_aa = "BLENDER_WORKBENCH", "FLAT", "MATERIAL", "OFF"
    sh.show_specular_highlight = sh.show_shadows = sh.show_cavity = sh.show_object_outline = False
    scene.render.film_transparent = True
    try:
        return render(scene, path)
    finally:
        for m in bpy.data.materials:
            m.diffuse_color = mats[m.name]
        (scene.render.engine, sh.light, sh.color_type, disp.render_aa, sh.show_specular_highlight, sh.show_shadows,
         sh.show_cavity, sh.show_object_outline, scene.render.film_transparent) = kept


def centre(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        m = np.array(ev.matrix_world)
        pts.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        ev.to_mesh_clear()
    p = np.vstack(pts)
    return Vector(((p.min(0) + p.max(0)) / 2).tolist())


def eye_centre():
    """His eyes' centre in the current pose (world)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = bpy.data.objects["CC0_Eyes"].evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    m = np.array(ev.matrix_world)
    p = (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]).mean(0)
    ev.to_mesh_clear()
    return p


def danish_block(posing, scene, cam, sprite, rig, renders):
    """The Danish axe's grips (DANISH), now and new: the idle guard (new: the B3 guard, which the idle takes as its
    phase 1), both fists close from his right side, and the chop's and the cut's keys. The new ones pose from the
    scratch build's B3 data and hold its axe (the round grip up to under the head)."""
    new_b3 = json.loads((DANISH["dir"] / "data" / "danish_axe.json").read_text(encoding="utf-8"))
    old_b3 = posing.b3["danish_axe"]
    weapon = posing.kit["danish_axe"]["weapon"]
    old_mesh = weapon.data
    with bpy.data.libraries.load(str(DANISH["dir"] / "danish_axe.blend"), link=False) as (src, dst):
        dst.meshes = list(src.meshes)
    new_mesh = dst.meshes[0]

    def shot(row, label, block, phase, facing, stem, target=None, ppm=None):
        posing.pose(block, phase, False)
        posing.face(block, facing)
        bpy.context.view_layer.update()
        if target is not None:
            cam.cam.data.ortho_scale = max(cam.W, cam.H) / ppm
            cam.cam.location = target() - cam.d * CFG["camera"]["distance_m"]
            bpy.context.view_layer.update()
        rs.setup_render(CFG, CFG["render"]["samples"])
        scene.camera = cam.cam
        renders.append({"row": row, "label": label, "block": block, "phase": phase, "facing": facing,
                        "path": render(scene, OUT / f"{stem}.png"), "mask": None, "px_per_m": ppm or CFG["px_per_m"]})
        cam.cam.location, cam.cam.data.ortho_scale = sprite["loc"], sprite["ortho"]

    def fists():
        pb, mw = rig.pose.bones, rig.matrix_world
        return (mw @ pb["hand_l"].head + mw @ pb["hand_r"].head) / 2

    try:
        for which in ("now", "new"):
            posing.b3["danish_axe"] = new_b3 if which == "new" else old_b3
            weapon.data = new_mesh if which == "new" else old_mesh
            guard = ("danish_axe_idle", 1) if which == "now" else ("danish_axe_melee0", 1)
            for view, facing in DANISH["facings"].items():
                shot("danish_guard", f"{which}, {view}", *guard, facing, f"danish_{which}_guard_f{facing}")
            shot("danish_hands", which, *guard, 1, f"danish_{which}_fists_f1", fists, HAND_PPM)
            for state, phase, name in DANISH["keys"]:
                shot("danish_keys", f"{which}, {name}", f"danish_axe_{state}", phase, DANISH["key_facing"],
                     f"danish_{which}_{state}_p{phase:02d}_f{DANISH['key_facing']}")
    finally:
        posing.b3["danish_axe"] = old_b3
        weapon.data = old_mesh


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    b1.Ctx()
    posing = uv.Posing()                          # the downloaded weapons and shields, as the atlas wears them
    scene = bpy.context.scene
    rs.setup_render(CFG, CFG["render"]["samples"])
    scene.render.use_motion_blur = scene.render.use_border = False
    bpy.context.view_layer.material_override = None
    cam = rs.Camera(CFG)
    lights = rs.setup_lights(CFG, CFG["lighting"]["preset"])
    if bpy.data.objects.get("Ground"):
        bpy.data.objects["Ground"].hide_render = True
    sprite = {"loc": cam.cam.location.copy(), "ortho": cam.cam.data.ortho_scale}
    renders = []
    for loadout in LOADOUTS:                      # as he looks now, before the armour
        posing.pose(f"{loadout}_idle", 1, False)
        posing.face(f"{loadout}_idle", VIEWS["front"])
        bpy.context.view_layer.update()
        stem = f"now_{loadout}_idle_p01_f{VIEWS['front']}"
        renders.append({"row": loadout, "label": "now", "block": f"{loadout}_idle", "phase": 1,
                        "facing": VIEWS["front"], "path": render(scene, OUT / f"{stem}.png"), "mask": None,
                        "px_per_m": CFG["px_per_m"]})
    objs = armour.wear_armour()
    shots = []
    for loadout in LOADOUTS:
        for view, facing in VIEWS.items():
            shots.append({"row": loadout, "label": view, "block": f"{loadout}_idle", "phase": 1, "facing": facing})
        shots.append({"row": "face_game", "label": f"{loadout} three-quarter", "block": f"{loadout}_idle", "phase": 1,
                      "facing": FACE_VIEWS["three-quarter"]})
        for state, phase, facing in MOTION[loadout]:
            shots.append({"row": "motion", "label": f"{loadout} {state} {phase}", "block": f"{loadout}_{state}",
                          "phase": phase, "facing": facing})
    for s in shots:
        posing.pose(s["block"], s["phase"], False)
        posing.face(s["block"], s["facing"])
        bpy.context.view_layer.update()
        rs.setup_render(CFG, CFG["render"]["samples"])
        scene.camera = cam.cam
        stem = f"{s['block']}_p{s['phase']:02d}_f{s['facing']}"
        mask = render_mask(scene, OUT / f"mask_{stem}.png")
        face = cam.to_px(eye_centre()[None, :])[0]
        renders.append(dict(s, path=render(scene, OUT / f"{stem}.png"), mask=mask, px_per_m=CFG["px_per_m"],
                            face_px=[round(float(v), 1) for v in face]))
        print(f"## {stem} ({time.time() - t0:.0f} s)", flush=True)
    for aventail, tag in ((True, "with the mail aventail"), (False, "without the aventail")):
        for obj in armour.aventail(objs):
            obj.hide_render = not aventail
        for view, facing in FACE_VIEWS.items():            # his face under the helmet, close
            posing.pose("sword_shield_idle", 1, False)
            posing.face("sword_shield_idle", facing)
            bpy.context.view_layer.update()
            e = eye_centre()
            cam.cam.data.ortho_scale = max(cam.W, cam.H) / FACE_PPM
            cam.cam.location = Vector((e[0], e[1], e[2] - 0.03)) - cam.d * CFG["camera"]["distance_m"]
            bpy.context.view_layer.update()
            rs.setup_render(CFG, CFG["render"]["samples"])
            stem = f"face_sword_shield_idle_p01_f{facing}{'' if aventail else '_bare'}"
            renders.append({"row": "face_close", "label": f"{view}, {tag}", "block": "sword_shield_idle", "phase": 1,
                            "facing": facing, "path": render(scene, OUT / f"{stem}.png"), "mask": None,
                            "px_per_m": FACE_PPM})
            cam.cam.location, cam.cam.data.ortho_scale = sprite["loc"], sprite["ortho"]
    for obj in armour.aventail(objs):
        obj.hide_render = False
    rig = bpy.data.objects[armour.RIG]
    bone, facing = HAND
    for loadout in LOADOUTS:                            # his hand and wrist at the vambrace's end
        posing.pose(f"{loadout}_idle", 1, False)
        posing.face(f"{loadout}_idle", facing)
        bpy.context.view_layer.update()
        cam.cam.data.ortho_scale = max(cam.W, cam.H) / HAND_PPM
        cam.cam.location = rig.matrix_world @ rig.pose.bones[bone].head - cam.d * CFG["camera"]["distance_m"]
        bpy.context.view_layer.update()
        rs.setup_render(CFG, CFG["render"]["samples"])
        stem = f"hand_{loadout}_idle_p01_f{facing}"
        renders.append({"row": "hand_close", "label": loadout.replace("_", " "), "block": f"{loadout}_idle",
                        "phase": 1, "facing": facing, "path": render(scene, OUT / f"{stem}.png"), "mask": None,
                        "px_per_m": HAND_PPM})
        cam.cam.location, cam.cam.data.ortho_scale = sprite["loc"], sprite["ortho"]
    danish_block(posing, scene, cam, sprite, rig, renders)
    block, phase, facings, ppm = CLOSE
    for view, facing in facings.items():
        posing.pose(block, phase, False)
        posing.face(block, facing)
        bpy.context.view_layer.update()
        c = centre(objs)
        cam.cam.data.ortho_scale = max(cam.W, cam.H) / ppm
        cam.cam.location = Vector((c.x, c.y, 1.12)) - cam.d * CFG["camera"]["distance_m"]
        bpy.context.view_layer.update()
        rs.setup_render(CFG, CFG["render"]["samples"])
        stem = f"close_{block}_p{phase:02d}_f{facing}"
        renders.append({"row": "close", "label": view, "block": block, "phase": phase, "facing": facing,
                        "path": render(scene, OUT / f"{stem}.png"), "mask": None, "px_per_m": ppm})
        cam.cam.location, cam.cam.data.ortho_scale = sprite["loc"], sprite["ortho"]
    info = json.loads((armour.PREPARED / f"{armour.KEY}.json").read_text(encoding="utf-8"))
    helmet = json.loads((armour.PREPARED / f"{armour.HELMET}.json").read_text(encoding="utf-8"))
    grips = json.loads((DANISH["dir"] / "data" / "danish_axe.json").read_text(encoding="utf-8"))["meta"]
    report = {"renders": renders, "sprite_lighting": lights, "samples": CFG["render"]["samples"],
              "armour": {k: info[k] for k in ("source", "scale", "pieces")},
              "helmet": {k: helmet[k] for k in ("source", "fit", "aventail_blend", "parts")},
              "danish_grips": {k: grips[k] for k in ("grips_by_key_m", "keys")},
              "body_shown": armour._WORN["shown"], "throat": armour._WORN["throat_fit"]}
    (OUT / "armour_review.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", OUT / "armour_review.json", f"({time.time() - t0:.0f} s)")


main()

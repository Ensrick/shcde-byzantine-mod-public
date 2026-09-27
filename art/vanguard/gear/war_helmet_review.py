"""The PolyNex war helmet on the Vanguard, for the author's review (his candidate: it stops here until his OK).
Rendered in Cycles as the in-game atlas renders (the sprite rig: art/hoplite/sprites/sprite_config.json, its
camera at 57.37 px/m, its lights and samples), with all his gear on (vanguard_gear) and the shield in palette 1:
  - the idle's guard (A01) from the front, the side and the back (facings 3, 1 and 7), his helmet now and the
    war helmet (war_helmet.install);
  - the war helmet in the throw (phase 12, the cock, and 20, the release), the sword thrust (phase 12, the
    contact) and the backward death (phase 14), from the front;
  - his face and the helmet close up (640 px/m), front and three-quarter, now and with the war helmet;
  - the visor's lower edge close up (1280 px/m), front, three-quarter and side, with the war helmet (the javelins
    hidden for these, so they cross nothing);
  - the crown close up (1600 px/m, a level camera), front, side and three-quarter: the model's own round bowl
    (war_helmet.ROUND) beside the pointed one, the javelins hidden; and the bowl's front outline, both bowls, in
    the report for compose_war_helmet.py's profile beside the author's reference.
On every game-scale render of the war helmet it counts its pixels at 250 or more in any channel (a flat mask
of its two steels). Nothing is saved; the Vanguard's committed render inputs are not touched.

Writes the renders to art/vanguard/_work/war_helmet/ and gear/war_helmet_review.json, which
compose_war_helmet.py lays out as review/war_helmet_sheet.png.

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/war_helmet_review.py
  py -3 art/vanguard/gear/compose_war_helmet.py
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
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
import war_helmet  # noqa: E402

WORK = HERE.parent / "_work" / "war_helmet"
OUT = HERE / "war_helmet_review.json"
CFG = json.loads((REPO / "art" / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
BLOWN = 250
CLOSE_PPM = 640.0
EDGE_PPM = 1280.0
CROWN_PPM = 1600.0
IDLE = ("Vanguard_Idle_Javelin", 1, 3)                        # action, frame, javelins
FACINGS = (("front", 3), ("side", 1), ("back", 7))
ACTIONS = (("throw, phase 12 (the cock)", "Vanguard_Throw", 12, 3),
           ("throw, phase 20 (the release)", "Vanguard_Throw", 20, 3),
           ("sword thrust, phase 12 (the contact)", "Vanguard_Sword_Thrust", 12, 0),
           ("backward death, phase 14", "Vanguard_Death_Back", 14, 0))


def render(path):
    """Renders to `path`; returns it relative to the repo (as the report records it)."""
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return Path(path).relative_to(REPO).as_posix()


def pixels(path):
    img = bpy.data.images.load(str(REPO / path), check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def mask(path, helmet):
    """The war helmet's pixels red, all else black: Workbench, flat material colours, no antialiasing."""
    scene = bpy.context.scene
    kept = {m.name: tuple(m.diffuse_color) for m in bpy.data.materials}
    ours = {m.name for m in helmet.data.materials}
    for m in bpy.data.materials:
        m.diffuse_color = (1.0, 0.0, 0.0, 1.0) if m.name in ours else (0.0, 0.0, 0.0, 1.0)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.render_aa = "OFF"
    sh = scene.display.shading
    sh.light, sh.color_type = "FLAT", "MATERIAL"
    sh.show_shadows = sh.show_specular_highlight = False
    scene.render.film_transparent = True
    try:
        return render(path)
    finally:
        for m in bpy.data.materials:
            m.diffuse_color = kept[m.name]
        rs.setup_render(CFG, CFG["render"]["samples"])


def blown(shot, m):
    img, msk = pixels(shot), pixels(m)
    sel = (msk[..., 0] > 0.5) & (msk[..., 1] < 0.5) & (msk[..., 3] > 0.5)
    vals = img[..., :3].max(axis=2)
    return {"helmet_pixels": int(sel.sum()), "blown": int((sel & (vals >= BLOWN / 255.0)).sum()),
            "brightest": round(float(vals[sel].max()) * 255) if sel.any() else 0}


def silhouette(me, step=0.001):
    """The bowl's outline from the front, in the helmet's own frame (m): [z, the widest |x| at z] every `step` of z
    above the brim band (where only the bowl is), where the mesh's edges cross that height; then the apex."""
    co = np.array([tuple(v.co) for v in me.vertices])
    ed = np.array([tuple(e.vertices) for e in me.edges])
    a, b = co[ed[:, 0]], co[ed[:, 1]]
    lo, hi = np.minimum(a[:, 2], b[:, 2]), np.maximum(a[:, 2], b[:, 2])
    out = []
    for z in np.arange(0.018, co[:, 2].max(), step):
        sel = (lo <= z) & (hi >= z) & (hi > lo)
        t = (z - a[sel, 2]) / (b[sel, 2] - a[sel, 2])
        out.append([round(float(z), 4), round(float(np.abs(a[sel, 0] + t * (b[sel, 0] - a[sel, 0])).max()), 5)])
    top = co[np.argmax(co[:, 2])]
    return out + [[round(float(top[2]), 4), round(float(abs(top[0])), 5)]]


def pose(action, frame, javelins):
    """The frame posed with its props as the Vanguard's own render scripts show them (render_core.py,
    render_vanguard.py, render_melee_b3.py)."""
    import kits
    melee = bpy.data.objects["Vanguard_Kite_Shield_Melee"]
    copies = [o for o in bpy.data.objects if o.name.startswith("Vanguard_Death_") and o.type == "MESH"]
    for o in copies:
        o.hide_render = True
    melee.hide_render = True
    c.ac.play(c.RIG, bpy.data.actions[action])
    if action.startswith("Vanguard_Death"):
        spec = kits.death("back", "sword")
        for o in (c.SHIELD, c.SWORD, c.JAVELIN, *c.SPARES):
            o.hide_render = True
        for key, name in spec["props"].items():
            copy = bpy.data.objects["Vanguard_Death_" + key.capitalize()]
            c.ac.play(copy, bpy.data.actions[name])
            copy.hide_render = False
    elif action == "Vanguard_Sword_Thrust":
        kits.show(0)
        c.SHIELD.hide_render = True                  # the rebuilt attacks' own shield, on its own path
        melee.hide_render = False
        c.ac.play(melee, bpy.data.actions["Vanguard_Kite_Shield_Melee_Path"])
    else:
        path = "Vanguard_Throw_Javelin_Path" if action == "Vanguard_Throw" else action + "_Javelin_Path"
        c.ac.play(c.JAVELIN, bpy.data.actions[path])
        kits.show(javelins)
    bpy.context.scene.frame_set(frame)


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    vanguard_gear.install("sample")
    helmet = war_helmet.install()
    old = bpy.data.objects[war_helmet.HELMET]
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    cam = rs.Camera(CFG)
    rs.setup_lights(CFG, CFG["lighting"]["preset"])
    rs.setup_render(CFG, CFG["render"]["samples"])
    sprite = (cam.cam.location.copy(), cam.cam.data.ortho_scale)

    def wear(new):
        helmet.hide_render, old.hide_render = not new, new

    def game(tag, facing):
        c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
        bpy.context.view_layer.update()
        scene.camera = cam.cam
        cam.cam.location, cam.cam.data.ortho_scale = sprite
        return render(WORK / f"{tag}.png")

    rows = {"idle": {}, "actions": {}, "close": {}, "edge": {}, "crown": {}}
    pose(*IDLE)
    for name, facing in FACINGS:
        entry = {}
        for new in (False, True):
            wear(new)
            label = "war_helmet" if new else "now"
            entry[label] = game(f"idle_{name}_{label}", facing)
        wear(True)
        m = mask(WORK / f"idle_{name}_mask.png", helmet)
        entry["metal"] = blown(entry["war_helmet"], m)
        rows["idle"][name] = entry
    for label, action, frame, javelins in ACTIONS:
        pose(action, frame, javelins)
        wear(True)
        tag = action.replace("Vanguard_", "").lower() + f"_{frame:02d}"
        shot = game(tag, 3)
        rows["actions"][label] = {"path": shot, "metal": blown(shot, mask(WORK / f"{tag}_mask.png", helmet))}
    # close up: the head's centre, 640 px/m
    pose(*IDLE)
    for view, facing in (("front", 3), ("three-quarter", 2)):
        c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
        bpy.context.view_layer.update()
        co, _tr = gk.world_mesh(bpy.data.objects["CC0_Head_Only"])
        co = np.asarray(co)
        core = co[np.abs(co[:, 0] - np.median(co[:, 0])) < 0.15]
        centre = Vector(((core.min(axis=0) + core.max(axis=0)) / 2).tolist()) + Vector((0, 0, 0.03))
        cam.cam.data.ortho_scale = max(cam.W, cam.H) / CLOSE_PPM
        cam.cam.location = centre - cam.d * CFG["camera"]["distance_m"]
        scene.camera = cam.cam
        entry = {}
        for new in (False, True):
            wear(new)
            label = "war_helmet" if new else "now"
            entry[label] = render(WORK / f"close_{view}_{label}.png")
        rows["close"][view] = entry
    # the visor's lower edge, 1280 px/m: centred 3 cm above the visor's point (the lowest point of the helmet's
    # front half, in its own frame: the front is toward -Y)
    wear(True)
    shown = [o for o in (c.JAVELIN, *c.SPARES) if not o.hide_render]       # the javelins out of the way
    for o in shown:
        o.hide_render = True
    front = np.array([tuple(v.co) for v in helmet.data.vertices if v.co.y < -0.04])
    point = front[front[:, 2] < front[:, 2].min() + 0.002].mean(axis=0)
    for view, facing in (("front", 3), ("three-quarter", 2), ("side", 1)):
        c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
        bpy.context.view_layer.update()
        centre = helmet.matrix_world @ Vector(point.tolist()) + Vector((0, 0, 0.03))
        cam.cam.data.ortho_scale = max(cam.W, cam.H) / EDGE_PPM
        cam.cam.location = centre - cam.d * CFG["camera"]["distance_m"]
        scene.camera = cam.cam
        rows["edge"][view] = render(WORK / f"edge_{view}.png")
    # the crown: the model's round bowl beside the pointed one, from a level camera at CROWN_PPM, 7 cm below the apex
    pointed, rounded = helmet.data, war_helmet.model(war_helmet.ROUND)
    apex = max((v.co for v in pointed.vertices), key=lambda p: p.z).copy()
    level = Vector((0.0, 1.0, 0.0))
    cam.cam.rotation_euler = level.to_track_quat("-Z", "Y").to_euler()
    for view, facing in (("front", 3), ("side", 1), ("three-quarter", 2)):
        c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
        bpy.context.view_layer.update()
        centre = helmet.matrix_world @ apex - Vector((0.0, 0.0, 0.07))
        cam.cam.data.ortho_scale = max(cam.W, cam.H) / CROWN_PPM
        cam.cam.location = centre - level * CFG["camera"]["distance_m"]
        scene.camera = cam.cam
        entry = {}
        for label, me in (("round", rounded), ("pointed", pointed)):
            helmet.data = me
            entry[label] = render(WORK / f"crown_{view}_{label}.png")
        helmet.data = pointed
        rows["crown"][view] = entry
    cam.cam.rotation_euler = cam.d.to_track_quat("-Z", "Y").to_euler()
    for o in shown:
        o.hide_render = False
    cam.cam.location, cam.cam.data.ortho_scale = sprite
    c.ROOT.rotation_euler.z = 0.0
    fit = war_helmet.fit()
    worst = max([e["metal"]["blown"] for e in rows["idle"].values()] + [e["metal"]["blown"] for e in rows["actions"].values()])
    report = {"steel": list(war_helmet.STEEL), "tone": war_helmet.TONE,
              "fit": {k: fit[k] for k in ("scale", "offset_m", "head_clearance_mm_at_idle", "head_clearance_mm_least")},
              "blown_at": BLOWN, "blown_most_in_one_view": worst, "samples": CFG["render"]["samples"],
              "crown": json.loads(war_helmet.MODEL.with_suffix(".json").read_text(encoding="utf-8"))["crown"],
              "crown_profile": {"pointed": silhouette(pointed), "round": silhouette(rounded),
                                "note": "front view, model frame (m): [height above the brim band's centre, half-width]"},
              "renders": rows}
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## review", json.dumps({"worst_blown": worst, "idle": {k: v["metal"] for k, v in rows["idle"].items()},
                                   "actions": {k: v["metal"] for k, v in rows["actions"].items()}}))


main()

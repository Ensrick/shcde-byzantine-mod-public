"""Review renders for the Hoplite model (Blender, headless).

  blender --background -t 2 --factory-startup art/hoplite/hoplite.blend --python art/hoplite/render_review.py -- [--native DIR] [--only NAME] [--draft]

Writes to art/hoplite/review/:
  turnaround.png     hold pose, 8 facings, game-relative pixel size (see GAME_PX_PER_M)
  turnaround_4x.png  the same sheet enlarged 4x (nearest neighbour)
  closeup.png        large perspective front-3/4 view of the hold pose
  closeup_draft.png  faster 600x750 closeup with --only closeup --draft
  full_equipment.png entire spear and shield from a three-quarter orthographic view
  apose.png          rest (rigging) pose: front, side, back, orthographic
  body_anatomy.png   the reusable body without equipment: front, side, back
  side.png/back.png  extra static gear-position checks via --only side/back
  scale_compare.png  ours next to native DE Pikeman/Spearman sprites (only when --native is given;
                     contains Firefly pixels: local only, git-ignored)

Camera method follows the Ranger prototype's world-sprite pipeline: fixed orthographic camera 30
degrees above the ground looking from -Y, fixed lights, the model rotated about Z for facings.
"""
import bpy
import math
import os
import sys
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "review")
TMP = os.path.join(OUT, "_frames")

# Native-equivalent screen density: pixels per metre of orthographic screen space, before the
# atlas import-PPU step. Chosen so the standing Hoplite matches the native DE Pikeman/Spearman
# body height (about 70-76 px from boot sole to helmet top at native zoom).
GAME_PX_PER_M = 44.0
CELL = 176
CAM_ELEV = math.radians(30.0)
GRASS = (0.43, 0.52, 0.32)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NATIVE_DIR = argv[argv.index("--native") + 1] if "--native" in argv else None
ONLY = argv[argv.index("--only") + 1] if "--only" in argv else None
DRAFT = "--draft" in argv


def ensure_dirs():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)


def setup_scene():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 64
    sc.cycles.use_denoising = False
    sc.cycles.filter_width = 0.75
    sc.cycles.max_bounces = 4
    sc.render.film_transparent = True
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2

    world = bpy.data.worlds.new("ReviewWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.3, 0.3, 0.3, 1.0)
    bg.inputs["Strength"].default_value = 0.45
    sc.world = world

    col = bpy.data.collections.new("ReviewRig")
    sc.collection.children.link(col)

    def sun(name, frm, energy, angle):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        ld.angle = math.radians(angle)
        ob = bpy.data.objects.new(name, ld)
        col.objects.link(ob)
        d = (Vector((0, 0, 0)) - Vector(frm)).normalized()
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return ob
    # key from front-left-above (about 55 deg elevation), fill from the right; same directions as
    # the Ranger balanced-v6 rig, expressed as sun lamps so they are scale independent
    sun("Key", (-195, -280, 615), 3.6, 8)
    sun("Fill", (260, -80, 300), 0.9, 30)

    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
    catcher = bpy.context.active_object
    catcher.name = "ShadowCatcher"
    catcher.is_shadow_catcher = True
    for c in catcher.users_collection:
        c.objects.unlink(catcher)
    col.objects.link(catcher)

    cam_d = bpy.data.cameras.new("ReviewCam")
    cam = bpy.data.objects.new("ReviewCam", cam_d)
    col.objects.link(cam)
    sc.camera = cam

    turn = bpy.data.objects.new("Turntable", None)
    col.objects.link(turn)
    return cam, turn, catcher


def set_pose(pose, turn):
    lc = bpy.context.view_layer.layer_collection.children
    lc["Hoplite"].exclude = pose != "rest"
    lc["Hoplite_HoldPose_Preview"].exclude = pose != "hold"
    lc["Hoplite_Props"].exclude = pose != "hold"
    # Re-enable excluded collections before preserving world matrices. Without
    # this update, Blender can report stale transforms for newly visible props.
    bpy.context.view_layer.update()
    names = {"rest": "Hoplite", "hold": "Hoplite_HoldPose_Preview"}[pose]
    obs = list(bpy.data.collections[names].objects)
    if pose == "hold":
        obs += list(bpy.data.collections["Hoplite_Props"].objects)
    for ob in obs:
        if ob.parent is None:
            mw = ob.matrix_world.copy()
            ob.parent = turn
            ob.matrix_parent_inverse = turn.matrix_world.inverted()
            ob.matrix_world = mw


def aim_ortho(cam, target, ortho, rx, ry, elev=CAM_ELEV, azim=0.0, dist=20.0):
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho
    cam.data.clip_start = 0.1
    cam.data.clip_end = 100
    d = Vector((math.sin(azim) * math.cos(elev), -math.cos(azim) * math.cos(elev), math.sin(elev)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = rx, ry


def aim_persp(cam, target, lens, rx, ry, elev, azim, dist):
    cam.data.type = "PERSP"
    cam.data.lens = lens
    d = Vector((math.sin(azim) * math.cos(elev), -math.cos(azim) * math.cos(elev), math.sin(elev)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = rx, ry


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


# ------------------------------------------------------------------ image helpers (numpy, bottom-up)

def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape(h, w, 4)


def save_rgba(arr, path):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def canvas(w, h, rgb=GRASS):
    c = np.zeros((h, w, 4), dtype=np.float32)
    c[..., :3] = rgb
    c[..., 3] = 1.0
    return c


def paste(dst, src, x, y_top):
    """Alpha-composite src onto dst; x, y_top in top-left coordinates."""
    h, w = src.shape[:2]
    H = dst.shape[0]
    y0 = H - y_top - h
    region = dst[y0:y0 + h, x:x + w]
    a = src[..., 3:4]
    region[..., :3] = src[..., :3] * a + region[..., :3] * (1 - a)


def upscale(arr, k):
    return np.repeat(np.repeat(arr, k, axis=0), k, axis=1)


# ------------------------------------------------------------------ jobs

def job_turnaround(cam, turn):
    set_pose("hold", turn)
    ortho = CELL / GAME_PX_PER_M
    target = (0, 0, 1.20)
    frames = []
    for k in range(8):
        turn.rotation_euler = (0, 0, math.radians(45 * k))
        aim_ortho(cam, target, ortho, CELL, CELL)
        frames.append(render(os.path.join(TMP, f"hold_{k}.png")))
    turn.rotation_euler = (0, 0, 0)
    pad = 8
    sheet = canvas(8 * CELL + 9 * pad, CELL + 2 * pad)
    for k, f in enumerate(frames):
        paste(sheet, load_rgba(f), pad + k * (CELL + pad), pad)
    save_rgba(sheet, os.path.join(OUT, "turnaround.png"))
    save_rgba(upscale(sheet, 4), os.path.join(OUT, "turnaround_4x.png"))
    return frames


def job_closeup(cam, turn):
    set_pose("hold", turn)
    sc = bpy.context.scene
    sc.cycles.samples = 24 if DRAFT else 128
    sc.cycles.use_denoising = True
    aim_persp(cam, (0.0, -0.1, 1.15), 58, 600 if DRAFT else 1200,
              750 if DRAFT else 1500, math.radians(14), math.radians(-35), 4.0)
    stem = "closeup_draft" if DRAFT else "closeup"
    raw = render(os.path.join(TMP, stem + "_raw.png"))
    img = load_rgba(raw)
    bg = canvas(img.shape[1], img.shape[0], (0.56, 0.58, 0.61))
    paste(bg, img, 0, 0)
    save_rgba(bg, os.path.join(OUT, stem + ".png"))
    sc.cycles.samples = 64
    sc.cycles.use_denoising = False


def job_full_equipment(cam, turn):
    """A review image that includes the full 2.86 m spear, tip and butt."""
    set_pose("hold", turn)
    sc = bpy.context.scene
    sc.cycles.samples = 20 if DRAFT else 64
    sc.cycles.use_denoising = True
    aim_ortho(cam, (0.0, -0.05, 1.43), 3.35, 450 if DRAFT else 900,
              600 if DRAFT else 1200, elev=math.radians(14), azim=math.radians(-25))
    stem = "full_equipment_draft" if DRAFT else "full_equipment"
    raw = render(os.path.join(TMP, stem + "_raw.png"))
    img = load_rgba(raw)
    bg = canvas(img.shape[1], img.shape[0], (0.56, 0.58, 0.61))
    paste(bg, img, 0, 0)
    save_rgba(bg, os.path.join(OUT, stem + ".png"))
    sc.cycles.use_denoising = False


def job_equipment_angle(cam, turn, name, azim):
    """Side/back check of the left forearm, shield grip, mail, and spear."""
    set_pose("hold", turn)
    sc = bpy.context.scene
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    aim_persp(cam, (0.0, -0.18, 1.12), 58, 720, 900,
              math.radians(10), math.radians(azim), 3.2)
    raw = render(os.path.join(TMP, name + "_raw.png"))
    img = load_rgba(raw)
    bg = canvas(img.shape[1], img.shape[0], (0.56, 0.58, 0.61))
    paste(bg, img, 0, 0)
    save_rgba(bg, os.path.join(OUT, name + ".png"))
    sc.cycles.samples = 64
    sc.cycles.use_denoising = False


def job_apose(cam, turn, body_only=False):
    set_pose("rest", turn)
    hidden = {}
    if body_only:
        for ob in bpy.data.collections["Hoplite"].objects:
            hidden[ob.name] = ob.hide_render
            ob.hide_render = ob.name != "Body"
    sc = bpy.context.scene
    sc.cycles.samples = 64
    ppm = 300
    w, h = 420, 640
    outs = []
    for i, az in enumerate((0.0, 90.0, 180.0)):
        turn.rotation_euler = (0, 0, math.radians(-az))
        aim_ortho(cam, (0, 0, 0.98), h / ppm, w, h, elev=math.radians(5))
        stem = "body" if body_only else "apose"
        outs.append(render(os.path.join(TMP, f"{stem}_{i}.png")))
    turn.rotation_euler = (0, 0, 0)
    sheet = canvas(3 * w, h, (0.55, 0.57, 0.6))
    for i, f in enumerate(outs):
        paste(sheet, load_rgba(f), i * w, 0)
    save_rgba(sheet, os.path.join(OUT, "body_anatomy.png" if body_only else "apose.png"))
    for name, old in hidden.items():
        bpy.data.objects[name].hide_render = old


def job_scale(cam, turn, frames):
    """Native DE sprites (local reference only) beside ours at the same screen density."""
    natives = ["body_pikeman-3.png", "body_pikeman-4.png", "body_spearman-3.png", "body_spearman-2.png",
               "body_swordsman-3.png"]
    imgs = []
    for n in natives:
        p = os.path.join(NATIVE_DIR, n)
        if os.path.exists(p):
            imgs.append(load_rgba(p))
    ours = [load_rgba(frames[k]) for k in (0, 1, 7)]
    # crop our cells to their alpha bounds
    def crop(a):
        ys, xs = np.nonzero(a[..., 3] > 0.02)
        return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    tiles = [crop(a) for a in ours] + imgs
    pad = 10
    W = sum(t.shape[1] for t in tiles) + pad * (len(tiles) + 1)
    H = max(t.shape[0] for t in tiles) + 2 * pad
    sheet = canvas(W, H)
    x = pad
    for t in tiles:
        paste(sheet, t, x, H - pad - t.shape[0])   # bottom-aligned
        x += t.shape[1] + pad
    save_rgba(upscale(sheet, 3), os.path.join(OUT, "scale_compare.png"))


def main():
    ensure_dirs()
    cam, turn, catcher = setup_scene()
    frames = None
    if ONLY in (None, "turnaround", "scale"):
        frames = job_turnaround(cam, turn)
    if ONLY in (None, "closeup"):
        job_closeup(cam, turn)
    if ONLY in (None, "full"):
        job_full_equipment(cam, turn)
    if ONLY == "side":
        job_equipment_angle(cam, turn, "side", 90)
    if ONLY == "back":
        job_equipment_angle(cam, turn, "back", 180)
    if ONLY in (None, "apose"):
        job_apose(cam, turn)
    if ONLY == "body":
        job_apose(cam, turn, body_only=True)
    if NATIVE_DIR and frames:
        job_scale(cam, turn, frames)
    print("review renders written to", OUT)


if __name__ == "__main__":
    main()

"""The cloak's Cycles close-ups for the author's review, and its checks over every group (opt-in; cat_cloak.py,
unit_cataphract_cloak.py). Run from the repository root, one headless Blender at below-normal priority:

  blender --background -t 2 --factory-startup --python-exit-code 1 --python art/cataphract/b3/cloak/cloak_review.py -- closeups
  ... -- states       (idle, walk, gallop and melee, both families: checks only)
  ... -- deaths       (both deaths: checks only; the deaths need their own process, as in unit_cataphract)

closeups sets the scene up as render_identity_sprites.py does before it poses anything (the unit's .blend opened,
the sprite rig's render settings and light, the ground hidden), poses family A's walk, sample 0, through
unit_cataphract_cloak.Posing as the atlas does, and renders it in Cycles close up from behind (facing 7) and in the
three-quarter view, now and with the cloak, in the game's palette 1, into _work/closeups/.
states and deaths check the cloak over every frame of each group (unit_cataphract_cloak.Posing.check) into
_work/checks/; the review's own groups are checked in the render processes (CLOAK_CHECKS=1, README.md).
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path[:0] = [str(HERE), str(REPO / "art" / "hoplite" / "sprites"), str(REPO / "art" / "tools")]
import unit_cataphract_cloak as uc  # noqa: E402

MODE = (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["closeups"])[0]
GROUPS = {"states": [("idle", "A"), ("idle", "B"), ("walk", "A"), ("walk", "B"), ("gallop", "A"), ("gallop", "B"),
                     ("melee", "A"), ("melee", "B")],
          "deaths": [("death", "A"), ("death", "B")]}
WORK = HERE / "_work" / "closeups"
CLOSE_PPM = 260.0
CLOSE = (("back", 7, None), ("threequarter", 3, "3q"))     # (name, facing, direction: the game camera's or the 3q)


def block_of(state, fam):
    return f"death{fam}" if state == "death" else f"{state}_{fam}"


def closeups():
    """As render_identity_sprites.py sets up before posing; then family A's walk, sample 0, close up."""
    bpy.ops.wm.open_mainfile(filepath=str(uc.BLEND))
    import render_sprites as rs
    cfg = json.loads((REPO / "art" / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
    rs.setup_render(cfg, cfg["render"]["samples"])
    scene = bpy.context.scene
    scene.render.use_motion_blur = False
    scene.render.use_border = False
    bpy.context.view_layer.material_override = None
    rs.Camera(cfg)
    rs.setup_lights(cfg, cfg["lighting"]["preset"])
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    posing = uc.Posing()
    posing.pose("walk_A", 0, False)
    st, cloak = posing.st, posing.cloak
    cc = posing.cc
    hc = cc.hc
    sc = st.sc
    st.team_colour(cc.TEAM_SAMPLE)
    cloak.tint(cc.TEAM_SAMPLE)
    WORK.mkdir(parents=True, exist_ok=True)
    for name, facing, direc in CLOSE:
        posing.pose("walk_A", 0, False)
        sc.tt.rotation_euler.z = math.radians((3 - facing) * 45)
        bpy.context.view_layer.update()
        d = Vector(hc.THREE_Q_DIR) if direc == "3q" else Vector(hc.GAME_DIR)
        pts = np.vstack([hc.ac.world_mesh(o)[0] for o in [cloak.obj] + [o for o in st.body if not o.hide_render]])
        cam = hc.gk.aim_camera(hc.gk.ensure_camera("Cloak_Close"), (0.0, 0.0, 1.0), d, 3.0)
        bpy.context.view_layer.update()
        m = cam.matrix_world.to_3x3()
        right, up = np.array(m.col[0]), np.array(m.col[1])
        u, v = pts @ right, pts @ up
        b = [u.min() - 0.08, u.max() + 0.08, v.min() - 0.08, v.max() + 0.08]
        size = int(math.ceil(max(b[1] - b[0], b[3] - b[2]) * CLOSE_PPM / 2) * 2)
        target = Vector(right * 0.5 * (b[0] + b[1]) + up * 0.5 * (b[2] + b[3]))
        hc.gk.aim_camera(cam, target, d, size / CLOSE_PPM)
        scene.camera = cam
        scene.render.resolution_x = scene.render.resolution_y = size
        for variant, show in (("now", False), ("cloak", True)):
            for o in cloak.objects():
                o.hide_render = not show
            scene.render.filepath = str(WORK / f"close_{name}_{variant}.png")
            bpy.ops.render.render(write_still=True)
        for o in cloak.objects():
            o.hide_render = False
    print("## closeups", posing.reports[("walk", "A")], flush=True)


def checks(mode):
    uc.CHECKS = True
    posing = uc.Posing()
    t0 = time.time()
    for state, fam in GROUPS[mode]:
        keys, _p, _l = uc.group_keys(state, fam)
        posing.frame(block_of(state, fam), keys[0][2], keys[0][3])
        if (state, fam) not in posing.cloth:
            posing.simulate(state, fam)
        print(f"## checked {state} {fam} ({time.time() - t0:.0f} s)", flush=True)


if MODE == "closeups":
    closeups()
else:
    checks(MODE)
print("## done")

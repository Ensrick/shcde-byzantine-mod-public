"""Varangian arm clearance review: in the armour (gear/armour.py) his right elbow went through his chin and neck in
the overhead blows' lift and first downswing frames and in the cheers. The blows' loaded keys now hold the weapon
with the elbow out to his side (b3/var_sword_shield.py, var_one_hand_axe.py, var_danish_axe.py); this renders each
changed phase before and after, in Cycles with the sprite rig's lights, as the in-game atlas renders them:
  - the blows' phases 2-6 (the lift, the loaded or wound-up key, the first downswing frames), and the cheers'
    rising phases, at game facings 1 (his right side) and 3 (the front);
  - each at game scale (57.37 px/m) and closer, his upper body at CLOSE_PPM.
"Before" poses from the B3 and celebrate data at BEFORE (a git revision, -ScriptArgs <rev>), "after" from the
working copy. Writes the renders and arm_review.json to art/varangian/_work/core/arm_review/; Varangian_Core.blend
is opened read only, never saved.

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend \
       -Script art/varangian/gear/arm_review.py -Tag arm_review -ScriptArgs cd32bd4
  py -3 art/varangian/gear/arm_review_sheet.py
"""

import json
import subprocess
import sys
import time
from pathlib import Path

import bpy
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

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BEFORE = ARGS[0] if ARGS else "HEAD"
OUT = core.WORK / "arm_review"
FACINGS = (1, 3)
CLOSE_PPM = 300.0
SHOTS = {"sword_shield": [("melee0", p) for p in (2, 3, 4, 5, 6)] + [("celebrate", p) for p in (4, 5, 6, 7)],
         "one_hand_axe": [("melee0", p) for p in (2, 3, 4, 5, 6)] + [("celebrate", p) for p in (4, 5, 6, 7)],
         "danish_axe": [("melee0", p) for p in (2, 3, 4, 5, 6)] + [("melee1", p) for p in (2, 3, 4, 5, 6)]
                       + [("celebrate", p) for p in (2, 4, 5, 6)]}
CFG = json.loads((REPO / "art" / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))


def at_revision(rel):
    text = subprocess.run(["git", "-C", str(REPO), "show", f"{BEFORE}:{rel}"], capture_output=True, check=True).stdout
    return json.loads(text.decode("utf-8"))


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    assert path.is_file(), path
    return str(path)


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    core.b1.Ctx()
    posing = uv.Posing()
    scene = bpy.context.scene
    rs.setup_render(CFG, CFG["render"]["samples"])
    scene.render.use_motion_blur = scene.render.use_border = False
    bpy.context.view_layer.material_override = None
    cam = rs.Camera(CFG)
    rs.setup_lights(CFG, CFG["lighting"]["preset"])
    if bpy.data.objects.get("Ground"):
        bpy.data.objects["Ground"].hide_render = True
    sprite = {"loc": cam.cam.location.copy(), "ortho": cam.cam.data.ortho_scale}
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    versions = {"before": {"b3": {l: at_revision(f"art/varangian/b3/data/{l}.json") for l in uv.LOADOUTS},
                           "celebrate": at_revision("art/varangian/data/celebrate.json")},
                "after": {"b3": dict(posing.b3), "celebrate": posing.data["celebrate"]}}
    renders = []
    for loadout, shots in SHOTS.items():
        for state, phase in shots:
            block = f"{loadout}_{state}"
            for version, data in versions.items():
                posing.b3 = dict(data["b3"])
                posing.data["celebrate"] = data["celebrate"]
                for facing in FACINGS:
                    posing.pose(block, phase, False)
                    posing.face(block, facing)
                    bpy.context.view_layer.update()
                    stem = f"{block}_p{phase:02d}_f{facing}_{version}"
                    rs.setup_render(CFG, CFG["render"]["samples"])
                    scene.camera = cam.cam
                    game = render(scene, OUT / f"{stem}_game.png")
                    chest = rig.matrix_world @ rig.pose.bones["neck_01"].head
                    cam.cam.data.ortho_scale = max(cam.W, cam.H) / CLOSE_PPM
                    cam.cam.location = Vector((chest.x, chest.y, chest.z)) - cam.d * CFG["camera"]["distance_m"]
                    bpy.context.view_layer.update()
                    close = render(scene, OUT / f"{stem}_close.png")
                    cam.cam.location, cam.cam.data.ortho_scale = sprite["loc"], sprite["ortho"]
                    renders.append({"loadout": loadout, "state": state, "phase": phase, "facing": facing,
                                    "version": version, "game": game, "close": close, "px_per_m": CFG["px_per_m"],
                                    "close_px_per_m": CLOSE_PPM})
            print(f"## {block} {phase} ({time.time() - t0:.0f} s)", flush=True)
    (OUT / "arm_review.json").write_text(json.dumps({"before": BEFORE, "renders": renders}, indent=1), encoding="utf-8")
    print("## wrote", OUT / "arm_review.json", f"({time.time() - t0:.0f} s)")


main()

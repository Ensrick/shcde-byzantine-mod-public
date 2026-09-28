"""The sword attacks' review renders (melee.py): every phase of the thrust (1-16) and the swing (17-32) at game scale
in Cycles with the sprite rig (its camera at 57.37 px/m, lights and samples), at four facings (front 3, his right 1,
his left 5, back 7), in look 2 (the shield in palette 1), "now" (Sol's attacks: melee.py's taken back out after
vanguard_gear.install) or "new" (melee.py's). Nothing is saved.

Writes art/vanguard/_work/melee/<now|new>/p<phase>_f<facing>.png and <now|new>.json (the steps between phases, the
seams to the guard and, for "new", melee.py's report).

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/melee_review.py -- new
"""
import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "art" / "hoplite" / "sprites"))
import core_common as c  # noqa: E402
import render_sprites as rs  # noqa: E402
import vanguard_gear  # noqa: E402

WORK = HERE.parent / "_work" / "melee"
CFG = json.loads((REPO / "art" / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
FACINGS = (3, 1, 5, 7)


def main():
    side = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "new"
    assert side in ("now", "new") and vanguard_gear.LOOK == "2", "run in look 2 with now or new"
    scene = bpy.context.scene
    vanguard_gear.install("sample")
    import kits
    import melee
    if side == "now":
        melee.strip()                            # Sol's attacks, as look 2 had them before melee.py
    report = melee._STATE["report"] if side == "new" else {}
    ctx = kits._ctx()
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    cam = rs.Camera(CFG)
    rs.setup_lights(CFG, CFG["lighting"]["preset"])
    rs.setup_render(CFG, CFG["render"]["samples"])
    shield = bpy.data.objects[melee.SHIELD]
    out = WORK / side
    out.mkdir(parents=True, exist_ok=True)
    rep = {"side": side, "facings": list(FACINGS), "attacks": {}, "paths": {}}
    for attack, (name, first) in melee.ACTIONS.items():
        poses = c.b1.sample(ctx, bpy.data.actions[name], list(range(first, first + 16)))
        rep["attacks"][attack] = {
            "phases": [first, first + 15],
            "steps_deg": [round(c.b1.pose_angle(a, b), 1) for a, b in zip(poses[:-1], poses[1:])],
            "seam_deg": round(c.b1.pose_angle(poses[-1], poses[0]), 2),
            "melee": {str(k): v for k, v in report.get(attack, {}).items()}}
        c.ac.play(c.RIG, bpy.data.actions[name])
        c.ac.play(shield, bpy.data.actions[melee.SHIELD_PATH])
        kits.show(0)
        c.SHIELD.hide_render = True                  # the attacks' own shield, on its path
        shield.hide_render = False
        for phase in range(first, first + 16):
            scene.frame_set(phase)
            for facing in FACINGS:
                c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
                bpy.context.view_layer.update()
                scene.camera = cam.cam
                path = out / f"p{phase:02d}_f{facing}.png"
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                rep["paths"][f"{phase}_{facing}"] = path.relative_to(REPO).as_posix()
        c.ROOT.rotation_euler.z = 0.0
    (WORK / f"{side}.json").write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    print("## rendered", side, len(rep["paths"]), "frames")


main()

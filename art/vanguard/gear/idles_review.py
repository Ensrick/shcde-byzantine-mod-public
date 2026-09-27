"""The relaxed idles' review renders (idles.py): every phase of the named actions at game scale in Cycles with the
sprite rig (its camera at 57.37 px/m, lights and samples), at four facings (front 3, his right 1, his left 5, back
7), in look 2 (VANGUARD_LOOK=2; the shield and coat in palette 1). Nothing is saved.

Writes art/vanguard/_work/idles/<action>/p<phase>_f<facing>.png and <action>.json (the phases, facings and the
seams: the angle between each action's last and first poses and between its first pose and loop B's).

  set VANGUARD_LOOK=2
  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/idles_review.py -- Vanguard_Idle_Javelin_Relaxed Vanguard_Idle_Javelin_Spin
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

WORK = HERE.parent / "_work" / "idles"
CFG = json.loads((REPO / "art" / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
FACINGS = (3, 1, 5, 7)


def main():
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    assert vanguard_gear.LOOK == "2", "run with VANGUARD_LOOK=2"
    scene = bpy.context.scene
    vanguard_gear.install("sample")
    import idles
    import kits
    built = idles.build()
    ctx = idles._ctx()
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    cam = rs.Camera(CFG)
    rs.setup_lights(CFG, CFG["lighting"]["preset"])
    rs.setup_render(CFG, CFG["render"]["samples"])
    for name in names or list(built):
        kit = "javelin" if "Javelin" in name else "sword"
        action = bpy.data.actions[name]
        n = built[name]
        c.ac.play(c.RIG, action)
        if kit == "javelin":
            c.ac.play(c.JAVELIN, bpy.data.actions[name + "_Javelin_Path"])
        kits.show(3 if kit == "javelin" else 0)
        loop_b = c.b1.sample(ctx, bpy.data.actions[f"Vanguard_Idle_{kit.capitalize()}_Relaxed"], [1])[0]
        first, last = c.b1.sample(ctx, action, [1, n])
        steps = c.b1.max_step_deg(c.b1.sample(ctx, action, list(range(1, n + 1))))
        out = WORK / name
        out.mkdir(parents=True, exist_ok=True)
        c.ac.play(c.RIG, action)
        if kit == "javelin":
            c.ac.play(c.JAVELIN, bpy.data.actions[name + "_Javelin_Path"])
        paths = {}
        for phase in range(1, n + 1):
            scene.frame_set(phase)
            for facing in FACINGS:
                c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
                bpy.context.view_layer.update()
                scene.camera = cam.cam
                path = out / f"p{phase:02d}_f{facing}.png"
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                paths[f"{phase}_{facing}"] = path.relative_to(REPO).as_posix()
        c.ROOT.rotation_euler.z = 0.0
        report = {"action": name, "kit": kit, "frames": n, "facings": list(FACINGS),
                  "seams_deg": {"last_to_first": round(c.b1.pose_angle(last, first), 2),
                                "first_to_loop_b_first": round(c.b1.pose_angle(first, loop_b), 2)},
                  "largest_step_deg": {"deg": round(steps[0], 1), "at": steps[1]}, "paths": paths}
        (WORK / f"{name}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("## rendered", name, n, "frames x", len(FACINGS), json.dumps(report["seams_deg"]))


main()

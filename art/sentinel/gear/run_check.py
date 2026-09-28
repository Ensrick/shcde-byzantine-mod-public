"""Look 2's run checked against Sol's installed grounded jog (look2_run.py). Read only: no .blend is saved.

  pin      in Sol's art/sentinel/jog_candidate/Sentinel_Actions_Double_Cadence.blend, posed as its atlas render posed
           it (unit_sentinel.py's Posing, SENTINEL_LOOK=1, the look it was rendered in): writes data/look2_run.json
           (the file, its SHA-256 and its Sentinel_Run's key digest, for look2_run.install) and every run frame's bones
           and props to _work/run_check/sol.json
  compare  in art/sentinel/Sentinel_Actions.blend in look 2, posed as the atlas render poses it (after the walk block,
           as render_identity_sprites.py renders the blocks in order): each run frame's bones and props against
           sol.json; writes _work/run_check/compare.json

  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/jog_candidate/Sentinel_Actions_Double_Cadence.blend \
      -Script art/sentinel/gear/run_check.py -Tag run_check_pin -ScriptArgs pin
  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
      -Script art/sentinel/gear/run_check.py -Tag run_check_compare -ScriptArgs compare
"""

import hashlib
import json
import os
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MODE = "pin" if "pin" in sys.argv else "compare"
os.environ["SENTINEL_LOOK"] = "1" if MODE == "pin" else "2"
sys.path[:0] = [str(REPO / "runtime" / "preview" / "tools"), str(REPO / "art" / "hoplite" / "actions"),
                str(REPO / "art" / "hoplite" / "sprites"), str(REPO / "art" / "tools"), str(HERE)]
import unit_sentinel as us  # noqa: E402
import look2_run  # noqa: E402

OUT = HERE.parent / "_work" / "run_check"
PROPS = us.SHOWS["run"] + ("Hip_Quiver_Strap",)
OUTFIT = ("Sentinel_Hip_Quiver", "Hip_Quiver_Strap")     # look 2's own, expected to differ


def sample(posing):
    """Every run frame as the atlas has it (phase, in-between): each bone's and prop's world matrix, facing 3."""
    rig = posing.rig
    rows = []
    for phase in range(16):
        for alt in (False, True):
            posing.pose("run", phase, alt)
            posing.face("run", us.FRONT)
            bpy.context.view_layer.update()
            bones = {pb.name: [round(v, 7) for r in rig.matrix_world @ pb.matrix for v in r] for pb in rig.pose.bones}
            props = {n: [round(v, 7) for r in bpy.data.objects[n].matrix_world for v in r]
                     for n in PROPS if bpy.data.objects.get(n) is not None}
            rows.append({"phase": phase, "alt": alt, "frame": bpy.context.scene.frame_current, "bones": bones,
                         "props": props})
    return rows


def main():
    posing = us.Posing()
    OUT.mkdir(parents=True, exist_ok=True)
    if MODE == "pin":
        blend = Path(bpy.data.filepath)
        action = bpy.data.actions[look2_run.ACTION]
        pin = {"source": blend.relative_to(REPO).as_posix(),
               "sha256": hashlib.sha256(blend.read_bytes()).hexdigest(),
               "made_by": "art/sentinel/jog_candidate/build_double_cadence.py (Sol, 8f032ca)",
               "installed": "2026-09-27 20:56, ByzantineUnits Sentinel-only atlas swap (45edea2, "
                            "runtime/units/ART_QA_INSTALL.md)",
               "action": action.name, "frames": [int(v) for v in action.frame_range],
               "motion": look2_run.motion_digest(action)}
        look2_run.PIN.write_text(json.dumps(pin, indent=1) + "\n", encoding="utf-8")
        (OUT / "sol.json").write_text(json.dumps({"pin": pin, "look": "1", "rows": sample(posing)}), encoding="utf-8")
        print("## pinned", json.dumps(pin), flush=True)
        return
    sol = json.loads((OUT / "sol.json").read_text(encoding="utf-8"))
    for alt in (False, True):                      # the walk block first, as the atlas render has it
        posing.pose("walk", 15, alt)
    mine = sample(posing)
    bone_mm, bone_rot, prop_mm, outfit_mm, frames = 0.0, 0.0, 0.0, {}, []
    for a, b in zip(sol["rows"], mine):
        assert (a["phase"], a["alt"], a["frame"]) == (b["phase"], b["alt"], b["frame"]), (a["frame"], b["frame"])
        assert set(a["bones"]) == set(b["bones"])
        worst = 0.0
        for name, m in a["bones"].items():
            n = b["bones"][name]
            worst = max(worst, 1000 * max(abs(m[i] - n[i]) for i in (3, 7, 11)))
            bone_rot = max(bone_rot, max(abs(m[i] - n[i]) for i in (0, 1, 2, 4, 5, 6, 8, 9, 10)))
        bone_mm = max(bone_mm, worst)
        for name, m in a["props"].items():
            if name in b["props"]:
                d = 1000 * max(abs(x - y) for x, y in zip(m, b["props"][name]))
                if name in OUTFIT:
                    outfit_mm[name] = max(outfit_mm.get(name, 0.0), d)
                else:
                    prop_mm = max(prop_mm, d)
        frames.append([b["frame"], round(worst, 4)])
    out = {"look": "2", "against": sol["pin"], "frames": len(mine),
           "bones_max_mm": round(bone_mm, 4), "bones_max_rotation_element": round(bone_rot, 7),
           "props_max_mm": round(prop_mm, 4), "props_compared": sorted(set(PROPS) - set(OUTFIT)),
           "outfit_max_mm": {k: round(v, 1) for k, v in outfit_mm.items()},
           "outfit_only_in_look2": sorted(set(mine[0]["props"]) - set(sol["rows"][0]["props"])),
           "per_frame_bones_mm": frames}
    (OUT / "compare.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("## compare", json.dumps({k: v for k, v in out.items() if k != "per_frame_bones_mm"}), flush=True)


main()

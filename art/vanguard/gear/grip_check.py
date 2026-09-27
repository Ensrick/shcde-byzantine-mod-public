"""The right fist's enclosure gate (art/tools/grip_enclosure.py) on the sulitsa with its grip binding
(prepare_sulitsa.py), wherever the right hand holds the javelin: the idle, walk and run in the javelin kits and
the throw (kits.throw_action) from the ready hold to the release. Writes art/vanguard/gear/grip_check.json.

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/grip_check.py
"""
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import core_common as c  # noqa: E402  (puts art/tools on the path)
import grip_enclosure as ge  # noqa: E402
import vanguard_gear  # noqa: E402

OUT = HERE / "grip_check.json"
FRAMES = {"Vanguard_Idle_Javelin": range(1, 33, 4), "Vanguard_Walk_Javelin": range(1, 34, 4),
          "Vanguard_Run_Javelin": range(1, 34, 4), "Vanguard_Throw": range(1, 20)}


def main():
    scene = bpy.context.scene
    vanguard_gear.install("sample")
    arms = bpy.data.objects["Male_Peasant_Arms"]
    rows = {}
    for action, frames in FRAMES.items():
        c.ac.play(c.RIG, bpy.data.actions[action])
        path = "Vanguard_Throw_Javelin_Path" if action == "Vanguard_Throw" else action + "_Javelin_Path"
        c.ac.play(c.JAVELIN, bpy.data.actions[path])
        for f in frames:
            scene.frame_set(f)
            rep = ge.check_enclosure(c.RIG, arms, c.JAVELIN, side="r", grip_center_local_m=(0.0, 0.0, 0.0))
            rows[f"{action} {f}"] = {
                "pass": rep["passes_enclosure_gate"], "failed": [k for k, v in rep["criteria"].items() if not v],
                "grip_radius_mm": round(rep["shaft"]["flat_radius_m"] * 1000, 2),
                "palm_gap_mm": round(rep["palm"]["palmar_gap_m"] * 1000, 2),
                "finger_pad_gap_mm": {d: round(min(e["proximal_pad_gap_m"], e["middle_pad_gap_m"]) * 1000, 2)
                                      for d, e in rep["digits"].items() if d != "thumb"},
                "finger_overlap_mm": {d: round(e["overlap_m"] * 1000, 2) for d, e in rep["digits"].items()},
                "wrap_deg": round(rep["coverage"]["palm_and_fingers_deg"], 1)}
    report = {"gate": "art/tools/grip_enclosure.py check_enclosure, right hand, at the javelin's grip (its origin)",
              "binding": json.loads((HERE / "_source" / "prepared" / "sulitsa.json").read_text(encoding="utf-8"))["binding"],
              "passes": sum(r["pass"] for r in rows.values()), "of": len(rows),
              "deepest_finger_mm": max(v for r in rows.values() for v in r["finger_overlap_mm"].values()),
              "least_wrap_deg": min(r["wrap_deg"] for r in rows.values()), "per_frame": rows}
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"## grip gate: {report['passes']} of {report['of']} pass; deepest finger {report['deepest_finger_mm']} mm, "
          f"least wrap {report['least_wrap_deg']} deg")


main()

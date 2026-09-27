"""Full-phase geometry check of one isolated Border Rider death candidate.

Run ``-- death`` and ``-- death_arrow`` separately in one-thread hidden
Blender, after SHCDE closes.  No render, blend save, atlas or install.
"""

import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import build_idle_death as original  # noqa: E402
from candidates import death_polish as candidate  # noqa: E402


def main(mode):
    assert mode in ("death", "death_arrow")
    stage = original.Stage()
    frames, _ = original.death_frames(stage, mode == "death_arrow")
    candidate.polish(stage, frames, mode == "death_arrow")
    rows = []
    for f in frames:
        candidate.show(stage, f)
        horse = original.bm.tree_of([stage.sc.horse_mesh])
        rider = original.bm.tree_of(stage.sc.body)
        spear = stage.kit["spear"]
        rows.append({
            "phase": f["p"],
            "spear_horse": original.bm.crossings([spear], horse),
            "spear_rider": original.bm.crossings([spear], rider),
            "spear_above_ground_m": round(stage.lowest([spear]) - original.hc.GROUND_Z, 4),
            "blood_visible": not stage.blood.hide_render,
            "blood_scale": round(f["blood_scale"], 4),
            "arrow_visible": not stage.arrow.hide_render,
        })
    assert all(row["spear_horse"] == 0 and row["spear_rider"] == 0 for row in rows), rows
    assert all(row["spear_above_ground_m"] >= -0.001 for row in rows), rows
    assert all(row["blood_visible"] == (row["phase"] >= candidate.BLOOD_FIRST) for row in rows), rows
    assert all(row["arrow_visible"] == (mode == "death_arrow") for row in rows), rows
    assert rows[-1]["blood_scale"] == 1.0 and rows[0]["blood_scale"] == 0.0
    if mode == "death_arrow":
        length = max(v.co.z for v in stage.arrow.data.vertices) - min(v.co.z for v in stage.arrow.data.vertices)
        assert abs(length - 0.90 * candidate.ARROW_SCALE) < 0.005, length
    report = {"mode": mode, "schema": "border_rider_death_polish_check/1", "checks": rows}
    path = candidate.OUT / f"{mode}_numeric.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"PASS {mode}: 24 phases; zero spear intersections, ground and prop timing OK; {path}", flush=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["death"]
    main(argv[0])

"""Isolated, render-free Border Rider draw-arm continuity experiment.

Run headless Blender on the same uniform-scale base as build_actions.py, with
``-- <weight> [shot_riding]``. This reuses the approved key poses and kit, but
increases the path solver's penalty for an elbow jumping farther than its
hand. Results go only under this candidate folder. It never writes the shared
``data/actions.json`` or any private atlas page.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = HERE.parent.parent
sys.path.insert(0, str(ART))

import build_actions as ba  # noqa: E402


def main():
    assert "--" in sys.argv, "pass -- <elbow-penalty> [shot_riding]"
    args = sys.argv[sys.argv.index("--") + 1:]
    assert 1 <= len(args) <= 2
    weight = float(args[0])
    assert 0 < weight <= 20
    states = ["shot"] + (["shot_riding"] if len(args) == 2 and args[1] == "shot_riding" else [])
    assert len(args) == 1 or args[1] == "shot_riding"

    baseline = json.loads((ART / "data" / "actions.json").read_text(encoding="utf-8"))
    candidate = HERE / f"weight_{weight:g}"
    data_dir = candidate / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "mounted.json").write_bytes((ART / "data" / "mounted.json").read_bytes())
    # build_actions retains records for states it does not recalculate.
    (data_dir / "actions.json").write_text(json.dumps(baseline, indent=1), encoding="utf-8")
    ba.br.DATA = data_dir
    ba.hc.WORK = candidate / "_work"
    ba.hc.REVIEW = candidate / "review"
    ba.ELBOW_KEEP_R = weight

    def cached_keys(self, _saddle):
        self.grip_summary = baseline["states"]["shot"]["checks"]["one_grip"]
        return {int(k): dict(v) for k, v in baseline["states"]["shot"]["keys"].items()}

    ba.Actions.search_shot = cached_keys
    # Leave the full motion, collision and wrist checks in place. Suppress only
    # raster review and movie assembly so the candidate can be measured first.
    ba.hc.render_views = lambda *_a, **_kw: {"views": {}}
    ba.hc.render_mp4 = lambda *_a, **_kw: "render-free candidate"
    ba.hc.write_sheet_manifest = lambda *_a, **_kw: None
    ba.closeups = lambda *_a, **_kw: {}
    sys.argv = [sys.argv[0], "--", *states]
    ba.main()

    updated = json.loads((data_dir / "actions.json").read_text(encoding="utf-8"))
    for state in states:
        old = baseline["states"][state]["checks"]
        new = updated["states"][state]["checks"]
        print("## comparison", state, {
            "elbow_excess_cm": (old["elbow_past_wrist_cm_max"]["r"], new["elbow_past_wrist_cm_max"]["r"]),
            "right_wrist_deg": (old["wrist_deg_max_every_update"]["r"], new["wrist_deg_max_every_update"]["r"]),
            "min_bow_clearance_cm": (old["bow_clearance_from_horse_cm_min"], new["bow_clearance_from_horse_cm_min"]),
            "contact": new["crossings_max"],
        }, flush=True)


if __name__ == "__main__":
    main()

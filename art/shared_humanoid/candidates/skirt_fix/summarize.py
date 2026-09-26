"""Collect the evaluation outputs into validation.json and print the README tables (system Python 3).

  py -3 art/shared_humanoid/candidates/skirt_fix/summarize.py

Reads out/eval_before.json and out/eval_after.json (evaluate.py), writes validation.json: every state's
summary before and after, and the round-2 targets with their measured values.
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
STATES = ("idle", "walk", "idle_phases", "walk_phases", "walk_x", "celebrate", "melee", "melee_up", "melee_down",
          "dig", "death_back", "death_forward", "sit")
COLS = (("skirt_low_mm", "min", "skirt low mm"), ("leg_pairs", "max", "leg pairs"),
        ("leg_depth_mm", "max", "leg depth mm"), ("stretch_max", "max", "stretch x"),
        ("stretch_mm_max", "max", "stretch mm"), ("sheet_cm2", "max", "sheet cm2"))
CROUCH = ("death_back", range(4, 8))            # backward death phases 5-8: knees bent, pelvis low, upright
SIT_FLAP = ("sit", (5, 6))                      # sit phases 6 and 7


def load(name):
    p = OUT / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def fmt(v, key=""):
    return f"{v:.2f}" if key == "stretch_max" else f"{v:.0f}" if abs(v) >= 10 else f"{v:.1f}"


def phase_values(run, state, key, phases):
    frames = run["states"][state]["frames"]
    return [frames[i][key] for i in phases]


def main():
    before, after = load("eval_before.json"), load("eval_after.json")
    out = {"states": {}, "targets": {}}
    for state in STATES:
        out["states"][state] = {tag: run["states"][state]["summary"] for tag, run in (("before", before), ("after", after))}
    t = out["targets"]
    st, ph = CROUCH
    t["crouch_sheet_cm2"] = {"target": "under 50 in every crouch phase (backward death 5-8)",
                             "before": [round(v) for v in phase_values(before, st, "sheet_cm2", ph)],
                             "after": [round(v) for v in phase_values(after, st, "sheet_cm2", ph)]}
    t["depth_mm"] = {"target": "no skirt vertex more than 10 mm inside the trousers in any frame",
                     "after_max_by_state": {s: round(after["states"][s]["summary"]["leg_depth_mm"]["max"], 1) for s in STATES}}
    st, ph = SIT_FLAP
    t["sit_6_7_sheet_cm2"] = {"target": "sit phases 6-7 without the flap",
                              "before": [round(v) for v in phase_values(before, st, "sheet_cm2", ph)],
                              "after": [round(v) for v in phase_values(after, st, "sheet_cm2", ph)]}
    t["dig_sheet_cm2"] = {"target": "no worse than before", "before": round(before["states"]["dig"]["summary"]["sheet_cm2"]["max"]),
                          "after": round(after["states"]["dig"]["summary"]["sheet_cm2"]["max"])}
    t["idle_hem_vs_base_mm"] = {"target": "within about 30", "after": round(after["states"]["idle"]["summary"]["vs_base_mm"]["hem_max"], 1)}
    t["wider_px"] = {"target": "idle and walk no wider at game size",
                     "after": {s: {k: round(after["states"][s]["summary"]["vs_base_mm"][f"wider_{k}"], 1) for k in ("g1_px", "g3_px")}
                               for s in ("idle", "walk", "idle_phases", "walk_phases", "walk_x")}}
    t["jump_excess_mm"] = {"target": "no skirt vertex moves more than about 1.5x the nearest trousers vertex between poses",
                           "before": {s: round(before["states"][s]["summary"]["jump"]["worst"]["excess_mm"]) for s in STATES},
                           "after": {s: round(after["states"][s]["summary"]["jump"]["worst"]["excess_mm"]) for s in STATES}}
    (HERE / "validation.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")

    print("| State | " + " | ".join(c[2] for c in COLS) + " | jump excess mm |")
    print("|---|" + "---|" * (len(COLS) + 1))
    for state in STATES:
        b, a = before["states"][state]["summary"], after["states"][state]["summary"]
        cells = [f"{fmt(b[k][s], k)} -> {fmt(a[k][s], k)}" for k, s, _n in COLS]
        jb, ja = b["jump"]["worst"]["excess_mm"], a["jump"]["worst"]["excess_mm"]
        print(f"| {state} | " + " | ".join(cells) + f" | {jb:.0f} -> {ja:.0f} |")
    print()
    for k, v in t.items():
        print(k, json.dumps(v))
    for state in ("idle", "walk"):
        s = after["states"][state]["summary"]
        print(f"loop {state}: skirt seam {s.get('loop_seam_skirt_mm', 0):.1f} mm, trousers seam "
              f"{s.get('loop_seam_trousers_mm', 0):.1f} mm; repeat solve {s.get('repeat_solve_max_diff')}; "
              f"vs base hem max {s['vs_base_mm']['hem_max']:.0f} mean {s['vs_base_mm']['hem_mean']:.0f} mm")
    print("wrote", HERE / "validation.json")


if __name__ == "__main__":
    main()

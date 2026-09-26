"""Collect the evaluation outputs into validation.json and print the README tables (system Python 3).

  py -3 art/shared_humanoid/candidates/skirt_fix/summarize.py
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
STATES = ("idle", "walk", "celebrate", "melee", "death_back", "death_forward", "sit", "sit_loop", "dig",
          "death_back_phases", "death_forward_phases", "walk_phases", "idle_phases", "dig_phases",
          "celebrate_phases")
COLS = (("skirt_low_mm", "min", "skirt low mm"), ("liner_low_mm", "min", "liner low mm"),
        ("leg_pairs", "max", "leg pairs"), ("leg_depth_mm", "max", "leg depth mm"),
        ("stretch_max", "max", "stretch x"), ("stretch_mm_max", "max", "stretch mm"),
        ("sheet_cm2", "max", "sheet cm2"))


def load(name):
    p = OUT / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def cell(s, key, stat):
    v = s[key][stat]
    return f"{v:.2f}" if key == "stretch_max" else f"{v:.0f}" if abs(v) >= 10 else f"{v:.1f}"


def main():
    runs = {t: load(f"eval_{t}.json") for t in ("before", "after", "thigh_follow")}
    summary = {"states": {}}
    for state in STATES:
        row = {}
        for tag, run in runs.items():
            if run and state in run["states"]:
                s = run["states"][state]["summary"]
                row[tag] = {k: s[k] for k in s if isinstance(s[k], dict) or k.startswith(("loop", "repeat", "frames"))}
        summary["states"][state] = row
    for name in ("cloth_trial_a.json", "cloth_trial_b.json", "shapekey_evidence.json"):
        data = load(name)
        if data:
            summary[name.replace(".json", "")] = data
    (HERE / "validation.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")

    print("| State | " + " | ".join(c[2] for c in COLS) + " | accel mm |")
    print("|---|" + "---|" * (len(COLS) + 1))
    for state in STATES:
        b, a = runs["before"]["states"][state]["summary"], runs["after"]["states"][state]["summary"]
        cells = [f"{cell(b, k, st)} -> {cell(a, k, st)}" for k, st, _n in COLS]
        acc = f"{b['accel_mm']['max']:.0f} -> {a['accel_mm']['max']:.0f}"
        print(f"| {state} | " + " | ".join(cells) + f" | {acc} |")
    if runs["thigh_follow"]:
        print("\nthigh_follow (option 1 as briefed):")
        for state in ("walk", "death_back", "sit", "dig"):
            s = runs["thigh_follow"]["states"][state]["summary"]
            print(f"  {state}: " + ", ".join(f"{n} {cell(s, k, st)}" for k, st, n in COLS))
    for tag in ("after",):
        for state in ("idle", "walk"):
            s = runs[tag]["states"][state]["summary"]
            print(f"  loop {state}: skirt seam {s.get('loop_seam_skirt_mm', 0):.1f} mm, trousers seam "
                  f"{s.get('loop_seam_trousers_mm', 0):.1f} mm; repeat solve {s.get('repeat_solve_max_diff')}")
    print("wrote", HERE / "validation.json")


if __name__ == "__main__":
    main()

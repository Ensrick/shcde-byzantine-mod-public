"""The Danish axe's grips raised and its guard held like a polearm, built for the author's review into the git-ignored
b3/_work/danish_grips/ (nothing committed is written: the B3 data, the prepared axe and the core states stay as they
are until the author's OK; then these values move into var_danish_axe.KEYS and var_common.AXE).

Superseded: the values now live in var_danish_axe.KEYS, var_common.AXE and prepare_gear.DANISH_AXE (gear/NOTES.md,
"The re-render's inputs"), and applied again they would shift the keys twice, so the review build refuses to run.

The author (2026-09-27): "a lot of the animations are very crude ... I think we can fix them. Let's start with the
Two-Handed Axe Varangian, which is gripping the axe too close to the bottom. I want him to hold the axe a little more
like a polearm in his default pose as well. One hand close to the upper haft of the axe, and one lower".

  - GRIPS["guard"]: the guard G (the idle's pose, and the walk's, the celebrate's and the deaths' arms), the axe in
    front of him head up, the right fist close under the head and the left well down the haft: G_KEY.
  - GRIPS["blows"]: both fists raised up the haft in every key of the chop and the cut, the left well clear of the
    butt. Each key's right-fist grip point moves up its own haft line by as much as the right fist moves up the haft,
    so the axe head keeps its path and its contact points; the timing is unchanged.
  - The in-betweens slide the fists along the haft (var_danish_axe.spec).
  - The downloaded axe is round (31 mm, the size the B3 fist closes on) only up to 0.345 m; ZONE raises that to
    cover the upper fist (prepare_gear.prepare_taylor_axe, written here as danish_axe.blend).

Run from the repository root:
  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/gear/_source/taylor_axe/source/Axe_Mesh.blend \
       -Script art/varangian/b3/var_danish_grips.py -Tag danish_grips_axe -ScriptArgs axe
  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/outfits/outfit_varangian.blend \
       -Script art/varangian/b3/var_danish_grips.py -Tag danish_grips -ScriptArgs keys      (the key poses' reports)
  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/outfits/outfit_varangian.blend \
       -Script art/varangian/b3/var_danish_grips.py -Tag danish_grips -ScriptArgs build     (both blows, to OUT/data)
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GEAR = HERE.parent / "gear"
OUT = HERE / "_work" / "danish_grips"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GRIPS = {"guard": (0.50, 0.92), "blows": (0.14, 0.37)}     # (left, right) fists, m above the butt
ZONE = 0.97                                                  # the haft round and 31 mm from the butt to here (m)
# the guard: the haft across his front, head up by his right shoulder, butt down by his left hip, the blade's edge
# forward. Chosen from grids of haft lines, right-fist places, edges and grips (gear/NOTES.md): both
# fists reach the haft, both wrists within 8 deg, the axe clear of his body (the haft line and every triangle), and
# his forearms and fists 0.16 m from his face, as the armour's sleeves are thicker than his arms (with the upper fist
# 8 cm further left the sleeve went through his face; lower or further right, the butt went into his left thigh)
G_KEY = {"body": {"pelvis": (0.0, 0.0, -0.03), "chest_yaw": 8.0, "chest_pitch": 3.0},
         "grip": (0.44, 0.08, 0.0), "axis": (0.30, 0.52, 0.80), "edge": (1.0, 0.6, 0.0),
         "pole_r": (-0.2, 1.0, -1.0), "pole_l": (-0.2, -1.0, -1.0)}
# how far each blow key's right-fist grip point moves up its haft line (m): the fists' 0.095 m up the haft would
# keep the head's path exactly, but his arm reaches that far in none of them; C moves as far as the haft needs to
# clear his body, L, W and T not at all; F and S from there searched (var_danish_axe.search_keys, "keys search F S"),
# their grip points in GRIP (from the right shoulder, as KEYS)
SHIFT = {"L": 0.0, "C": 0.063, "F": 0.032, "W": 0.0, "S": 0.063, "T": 0.0}
GRIP = {"F": (0.25, -0.273, -0.407), "S": (0.363, -0.408, -0.143)}


def prepare_axe():
    """prepare_gear.prepare_taylor_axe with the round grip zone up to ZONE, written to OUT."""
    src = (GEAR / "prepare_gear.py").read_text(encoding="utf-8")
    src = src[:src.index("ARGS = sys.argv[sys.argv.index")]              # its dispatch at the end left out
    ns = {"__file__": str(GEAR / "prepare_gear.py"), "__name__": "prepare_gear_grips"}
    exec(compile(src, str(GEAR / "prepare_gear.py"), "exec"), ns)
    ns["DANISH_AXE"]["zone"] = ZONE
    ns["OUT"] = OUT
    ns["prepare_taylor_axe"]()


def setup():
    """var_common and var_danish_axe, their output sent to OUT, the axe from OUT, the grips and keys above.
    Returns (var_common, var_danish_axe)."""
    import numpy as np
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(GEAR))
    import var_common as vc
    import gear_models
    for mod in (vc, vc.b1, vc.b2):
        for name, sub in (("DATA", "data"), ("WORK", "work"), ("REVIEW", "review")):
            if hasattr(mod, name):
                setattr(mod, name, OUT / sub)
    (OUT / "data").mkdir(parents=True, exist_ok=True)
    gear_models.FILES["danish_axe"] = OUT / "danish_axe.blend"
    if (vc.AXE["grip_l"], vc.AXE["grip_r"]) == GRIPS["guard"]:
        raise SystemExit("the grips are in var_common.AXE and var_danish_axe.KEYS already (superseded, see above)")
    vc.AXE.update(grip_l=GRIPS["guard"][0], grip_r=GRIPS["guard"][1])
    import var_danish_axe as vd
    for k, key in vd.KEYS.items():
        if k == "G":
            continue
        a = np.array(key["axis"], dtype=float)
        shift = SHIFT.get(k, GRIPS["blows"][1] - 0.275)
        key["grip"] = tuple(round(float(v), 4) for v in np.array(key["grip"]) + a / np.linalg.norm(a) * shift)
        if k in GRIP and "search" not in ARGS:
            key["grip"] = GRIP[k]
        key["grips"] = GRIPS["blows"]
    vd.KEYS["G"] = dict(G_KEY, grips=GRIPS["guard"])
    vd.GRIP_GAP = GRIPS["guard"][1] - GRIPS["guard"][0]
    return vc, vd


def main():
    vc, vd = setup()
    kit = vd.Kit()
    if "keys" in ARGS:
        if "search" in ARGS:
            vd.search_keys(kit, [a for a in ARGS if a in vd.KEYS])
        reps = {}
        for k in vd.LAB_KEYS:
            _pose, rep, _pr = kit.build(vd.spec((k,)))
            reps[k] = rep
            print(f"## key {k} grips {vd.grips_of(k)} grip {vd.KEYS[k]['grip']}: {json.dumps(rep)}", flush=True)
        (OUT / "keys.json").write_text(json.dumps({"keys": vd.KEYS, "reports": reps}, indent=1, default=list))
        return
    built = vd.build_all(kit)
    cks = {}
    for v in (0, 1):
        poses, props, reps = built[v]
        cks[v] = vd.variant_checks(kit, v, poses, props, reps)
        c = cks[v]
        print(f"## v{v} wrists r {c['wrist_r_deg']} l {c['wrist_l_deg']} knuckle max {c['knuckle_deg_max']} "
              f"miss {c['grip_miss_mm_max']}", flush=True)
        for k in ("axe_body", "axe_arms", "shield_body", "axe_shield", "head_mm"):
            print(f"## v{v} {k} {c[k]}", flush=True)
    meta = {"base": vc.OUTFIT.name, "axe": vc.AXE, "grips_by_key_m": {k: vd.grips_of(k) for k in vd.KEYS},
            "keys": vd.KEYS, "phases": {str(v): [list(e) for e in vd.PHASES[v]] for v in vd.PHASES},
            "names": vd.NAMES, "left_grip_mirror": kit.grip_check, "review_build": "var_danish_grips.py",
            "checks": {f"variant_{v}": cks[v] for v in (0, 1)}}
    vc.save(vd.STATE, {"Varangian_B3_Danish_Axe_Chop": (list(range(1, 13)), built[0][0]),
                       "Varangian_B3_Danish_Axe_Cut": (list(range(1, 13)), built[1][0])},
            {"Varangian_B3_Danish_Axe_Chop": {k: [p[k] for p in built[0][1]] for k in ("axe", "shield")},
             "Varangian_B3_Danish_Axe_Cut": {k: [p[k] for p in built[1][1]] for k in ("axe", "shield")}}, meta)
    print("## wrote", OUT / "data", flush=True)


if __name__ == "__main__":
    if "axe" in ARGS:
        prepare_axe()
    else:
        main()

"""Source-only acceptance checks for the Border Rider's combat animation.

Run ``py -3 art/border_rider/verify_combat_actions.py`` from the repository
root. Add ``--frames`` to inspect locally rendered, ignored PNGs as well.
This never launches Blender, Steam, or the game and never modifies an atlas.
The checks are deliberately about motion contacts and the carrier contract;
human visual review at sprite size remains a separate step.
"""

import argparse
import json
from pathlib import Path

from slot_plan import entries

HERE = Path(__file__).resolve().parent
DATA = HERE / "data" / "actions.json"
FRAMES = HERE / "_work" / "private_frames"
LAYER_FILE = {"horse": "body_horse_archer", "rider": "body_horse_archer_top"}


def require(condition, description):
    if not condition:
        raise AssertionError(description)


def check_motion():
    states = json.loads(DATA.read_text(encoding="utf-8"))["states"]
    for state in ("shot", "shot_riding", "melee"):
        require(state in states, f"missing {state} motion")
        checks = states[state]["checks"]
        require(all(n == 0 for n in checks["crossings_max"].values()), f"{state}: weapon or arrow crosses body/horse")
        require(max(checks["arms_short_mm_max"].values()) <= 1.0, f"{state}: hand misses target")
        require(checks["feet_off_treads_mm_max"] <= 1.0, f"{state}: foot leaves stirrup")
        require(len(checks["wrist_deg_per_phase"]["l"]) == (18 if state == "melee" else 32),
                f"{state}: missing motion phases")
    for state in ("shot", "shot_riding"):
        c = states[state]["checks"]
        require(0.40 <= c["draw_length_m"] <= 0.50, f"{state}: implausible draw length")
        require(c["bow_clearance_from_horse_cm_min"] >= 20.0, f"{state}: bow too close to horse")
        require(max(c["wrist_deg_max_every_update"].values()) <= 15.0,
                f"{state}: draw/bow wrist visibly bent")
        require(c["one_grip"]["horse_updates_checked"] == 64,
                f"{state}: hold not checked against idle and gallop")
        require(c["bow_lift_m_max"] == c["bow_turn_about_its_axis_deg_max"] == 0.0,
                f"{state}: local collision correction changes bow release direction")
        require(c["elbow_past_wrist_cm_max"]["r"] <= 20.0,
                f"{state}: draw arm pop exceeds the current 20 cm review ceiling")
    require(states["shot"]["checks"]["one_grip"]["roll_deg"] ==
            states["shot_riding"]["checks"]["one_grip"]["roll_deg"],
            "standing and moving shots turn the bow differently in the fist")

    melee = states["melee"]["checks"]
    require(melee["strike_phases"] == [8, 17], "spear peaks do not match the carrier's two hit beats")
    reach = melee["tip_forward_m_per_phase"]
    require(len(reach) == 18, "missing spear phases")
    require(reach[7] - reach[3] >= 0.35 and reach[16] - reach[12] >= 0.35,
            "spear thrusts do not extend distinctly past their wind-ups")
    require(melee["wrist_deg_per_phase"]["r"][7] <= 15.0 and
            melee["wrist_deg_per_phase"]["r"][16] <= 15.0,
            "spear grip bends at a hit beat")
    require(max(melee["wrist_deg_max"].values()) <= 26.0,
            "melee wrist bends beyond the current review limit")
    print("PASS: bow grip/release, both spear hit beats, foot and hand contacts, and no weapon crossings")
    print("REVIEW: draw-elbow excess is %.1f cm standing / %.1f cm moving; action movies still need a human eye" %
          (states["shot"]["checks"]["elbow_past_wrist_cm_max"]["r"],
           states["shot_riding"]["checks"]["elbow_past_wrist_cm_max"]["r"]))


def check_frames():
    from PIL import Image

    combat_blocks = {("rider", "shot"), ("rider", "melee"), ("horse", "melee"),
                     ("horse", "standing_shot"), ("horse", "moving_shot")}
    selected = [entry for entry in entries() if (entry["layer"], entry["block"]) in combat_blocks]
    require(len(selected) == 1_056, "unexpected Horse Archer combat slot count")
    for entry in selected:
        suffix = "x" if entry["alternate"] else ""
        path = FRAMES / entry["layer"] / f"{LAYER_FILE[entry['layer']]}-{entry['slot']}{suffix}.png"
        require(path.is_file(), f"missing {path}")
        with Image.open(path) as image:
            require(image.size == (256, 256), f"{path}: wrong canvas")
            alpha = image.convert("RGBA").getchannel("A")
            bounds = alpha.getbbox()
            require(bounds is not None, f"{path}: blank")
            require(bounds[0] > 0 and bounds[1] > 0 and bounds[2] < 256 and bounds[3] < 256,
                    f"{path}: clipped at canvas edge")
    print(f"PASS: {len(selected)} private combat frames, eight facings, both layers, nonempty and unclipped")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", action="store_true", help="also inspect ignored private PNGs")
    args = parser.parse_args()
    check_motion()
    if args.frames:
        check_frames()


if __name__ == "__main__":
    main()

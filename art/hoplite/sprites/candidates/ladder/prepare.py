"""Derive a private Hoplite climb action/config from the approved shared motion.

All generated files stay under this candidate's ignored out/ directory. The
shared motion, B3 actions, renderer config, and installed preview are read-only.
"""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
ACTIONS = REPO / "art" / "hoplite" / "actions"
SOURCE = REPO / "art" / "shared_motions" / "data" / "ladder.json"
REVIEW = ACTIONS / "b4_ladder_climb" / "validation.json"
BASE_CONFIG = REPO / "art" / "hoplite" / "sprites" / "candidates" / "team_colour" / "sprite_config.candidate.json"
OUT = HERE / "out"
BLOCK = "ladder_private"
FILE = "body_pikeman_ladder"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    src = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    assert review["body_motion_sha256"] == sha(SOURCE), "review used a different motion"
    assert review["phases"] == 12 and review["facings"] == list(range(8))
    assert review["spear"]["hidden_in_all_phases"] is True
    assert all(not row["shield_body_intersection_triangles"] and
               row["shield_ladder_intersection_triangles"] == 0 and
               row["long_axis_from_vertical_deg"] <= 4.0
               for row in review["validation"]), "B4 shield geometry differs from reviewed candidate"
    clip = src["actions"]["Shared_Ladder_Climb"]
    assert clip["frames"] == list(range(1, 13)), "shared ladder phase order changed"
    b3 = json.loads((ACTIONS / "b3" / "idle.json").read_text(encoding="utf-8"))
    action = {
        "schema": "hoplite_b4_ladder_private/1",
        "state": "ladder_private",
        "base": b3["base"],
        "grip_file": b3["grip_file"],
        "meta": {"checks": {"game_px_per_m": 57.37},
                 "source_motion_sha256": sha(SOURCE),
                 "source_review_sha256": sha(REVIEW),
                 "shield_back_fwd_m": review["shield"]["back_fwd_m"],
                 "shield_centre_z_m": review["shield"]["centre_z_m"],
                 "spear_hidden": True},
        "actions": {"Hoplite_B4_Ladder_Phases": clip},
    }
    config = json.loads(BASE_CONFIG.read_text(encoding="utf-8"))
    config["blocks"] = {
        BLOCK: {"source": "../sprites/candidates/ladder/out/action.json",
                "action": "Hoplite_B4_Ladder_Phases"}
    }
    # The long spear is stowed, not drawn or shadowed. The 1.4x shaft readability
    # setting remains in the common config so lighting/render fingerprints match.
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "action.json").write_text(json.dumps(action, indent=2) + "\n", encoding="utf-8")
    (OUT / "sprite_config_ladder.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared {BLOCK}: 12 phases x 8 facings, source {sha(SOURCE)}")


if __name__ == "__main__":
    main()

"""Run the normal sprite renderer with B3 grip and this candidate's arrow.

The stock sprite configuration and installed files remain untouched. Pass
normal render_sprites.py arguments after ``--``; see this directory's README.
"""

import json
import sys
from pathlib import Path

ACTIONS = Path(__file__).resolve().parents[1]
WORK = ACTIONS / "_work" / "b4_arrow"
sys.path.insert(0, str(ACTIONS))
sys.path.insert(0, str(ACTIONS.parent / "sprites"))

import b3_common  # noqa: E402,F401 - selects the B3 power-grip digit pose
import render_sprites  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if "--config" not in args:
    source = ACTIONS.parent / "sprites" / "sprite_config.json"
    config = json.loads(source.read_text(encoding="utf-8"))
    config["blocks"]["death_back_arrow"].update(
        source="b4_arrow/death_back_arrow.json",
        action="Hoplite_B3_Death_BackArrow_Phases",
    )
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / "sprite_config_candidate.json"
    path.write_text(json.dumps(config, indent=1), encoding="utf-8")
    sys.argv.extend(("--config", str(path)))
if "--out" not in args:
    sys.argv.extend(("--out", str(WORK / "sprite_raw")))

render_sprites.main()

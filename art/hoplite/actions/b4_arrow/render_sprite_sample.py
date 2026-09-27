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
if "--base-config" in args:
    at = args.index("--base-config")
    if at + 1 >= len(args) or "--config" in args:
        raise SystemExit("--base-config requires a path and cannot be combined with --config")
    source = Path(args[at + 1]).resolve()
    del args[at:at + 2]
else:
    source = ACTIONS.parent / "sprites" / "sprite_config.json"
if "--config" not in args:
    config = json.loads(source.read_text(encoding="utf-8"))
    config["blocks"]["death_back_arrow"].update(
        source="b4_arrow/death_back_arrow.json",
        action="Hoplite_B3_Death_BackArrow_Phases",
    )
    if "--out" in args:
        out_at = args.index("--out")
        if out_at + 1 >= len(args):
            raise SystemExit("--out requires a path")
        path = Path(args[out_at + 1]).resolve().parent / "sprite_config_b4_arrow.json"
    else:
        path = WORK / "sprite_config_candidate.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=1), encoding="utf-8")
    args.extend(("--config", str(path)))
if "--out" not in args:
    args.extend(("--out", str(WORK / "sprite_raw")))

sys.argv = [sys.argv[0], "--", *args]
render_sprites.main()

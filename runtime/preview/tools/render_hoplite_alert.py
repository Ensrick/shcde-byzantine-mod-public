"""Render the optional B4 alert track into 240 private Hoplite sprite slots.

This wrapper gives the shared renderer a synthetic block. No native Pikeman slot
is added or changed: body_pikeman_alert-0..239 is packed separately and is only
selected by SpriteSwap for exact-tagged idle Hoplites. Pass normal renderer flags
after --; --keys alert_private_p01_f3 --samples 1 is a cheap headless smoke test.
"""

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SPRITES = REPO / "art" / "hoplite" / "sprites"
ACTIONS = REPO / "art" / "hoplite" / "actions"
BLOCK = "alert_private"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--base-config", type=Path, help="base sprite config; defaults to the approved sprite_config.json")
    args, passthrough = parser.parse_known_args(argv)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    config = json.loads((args.base_config or SPRITES / "sprite_config.json").read_text(encoding="utf-8"))
    config["blocks"] = {
        BLOCK: {"source": "b4/alert.json", "action": "Hoplite_B4_Alert_Phases"}
    }
    config_path = out / "sprite_config_alert.json"
    config_path.write_text(json.dumps(config, indent=1), encoding="utf-8")

    sys.path[:0] = [str(ACTIONS), str(SPRITES)]
    import b1_common  # noqa: F401,E402
    import b2_common  # noqa: F401,E402
    import b3_common  # noqa: F401,E402  (loads the B3 grip used by B4)
    import carrier  # noqa: E402
    import render_sprites  # noqa: E402

    carrier.BLOCKS[BLOCK] = dict(first=0, last=239, base=-8,
                                 phases=range(1, 31), facings=range(8), alt=False)
    original_slot_name = carrier.slot_name

    def private_slot_name(block, phase, facing):
        if block == BLOCK:
            return f"body_pikeman_alert-{carrier.slot(block, phase, facing)}"
        return original_slot_name(block, phase, facing)

    carrier.slot_name = private_slot_name
    sys.argv = [sys.argv[0], "--", "--config", str(config_path), "--out", str(out / "raw"),
                "--blocks", BLOCK, *passthrough]
    render_sprites.main()


if __name__ == "__main__":
    main()

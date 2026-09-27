"""Render the B3 jog as two *private*, exact-Hoplite visual blocks.

No stock Pikeman slot is changed. `body_pikeman_jog-0..127` and
`body_pikeman_jog-0x..127x` share the B3 walk's 16 phases/eight facings.

Headless example (smoke geometry; no game or desktop launch)::

    blender --background -t 2 --factory-startup --python-exit-code 1 --python \
      runtime/preview/tools/render_hoplite_jog.py -- \
      --out runtime/preview/out/hoplite_jog --geometry-only \
      --keys jog_private_p00_f3 jog_private_x_p00_f3

The wrapper only prepares raw frames. It does not enable the private jog track
or change native movement speed. See HOPLITE_JOG_SPEED_ROUTE.md for its gates.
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
PRIMARY = "jog_private"
ALTERNATE = "jog_private_x"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--base-config", type=Path,
                        help="base sprite config; defaults to the approved sprite_config.json")
    parser.add_argument("--render-threads", type=int,
                        help="override scene render threads in the derived config")
    args, passthrough = parser.parse_known_args(argv)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    config = json.loads((args.base_config or SPRITES / "sprite_config.json").read_text(encoding="utf-8"))
    if args.render_threads is not None:
        if not 1 <= args.render_threads <= 2:
            raise SystemExit("--render-threads must be 1 or 2")
        config["render"]["threads"] = args.render_threads
    config["blocks"] = {
        PRIMARY: {"source": "b3/jog.json", "action": "Hoplite_B3_Jog_Phases"},
        ALTERNATE: {"source": "b3/jog.json", "action": "Hoplite_B3_Jog_X"},
    }
    config_path = out / "sprite_config_jog.json"
    config_path.write_text(json.dumps(config, indent=1), encoding="utf-8")

    sys.path[:0] = [str(ACTIONS), str(SPRITES)]
    import b1_common  # noqa: F401,E402
    import b2_common  # noqa: F401,E402
    import b3_common  # noqa: F401,E402  (B3 power grip)
    import carrier  # noqa: E402
    import render_sprites  # noqa: E402

    carrier.BLOCKS[PRIMARY] = dict(first=0, last=127, base=0,
                                   phases=range(16), facings=range(8), alt=False)
    carrier.BLOCKS[ALTERNATE] = dict(first=0, last=127, base=0,
                                     phases=range(16), facings=range(8), alt=True)
    original_slot_name = carrier.slot_name

    def private_slot_name(block, phase, facing):
        if block in (PRIMARY, ALTERNATE):
            suffix = "x" if block == ALTERNATE else ""
            return f"body_pikeman_jog-{carrier.slot(block, phase, facing)}{suffix}"
        return original_slot_name(block, phase, facing)

    carrier.slot_name = private_slot_name
    sys.argv = [sys.argv[0], "--", "--config", str(config_path), "--out", str(out / "raw"),
                "--blocks", PRIMARY, ALTERNATE, *passthrough]
    render_sprites.main()


if __name__ == "__main__":
    main()

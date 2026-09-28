"""Render B4 rest shield-clearance art into a private sit atlas.

The native sit animation uses phases 1..32 at facing 3. By default, this
wrapper retains the original 32-frame front-facing candidate. With
--all-facings it renders 32 phases at each of eight facings, phase-major,
as body_pikeman_rest-0..255. Both read B4's shield-only object track
without changing native sit slots.

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      --python runtime/preview/tools/render_hoplite_rest.py -- \
      --out runtime/preview/out/hoplite_rest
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
BLOCK = "rest_private"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--base-config", type=Path, help="base sprite config; defaults to the approved sprite_config.json")
    parser.add_argument("--all-facings", action="store_true", help="render 8 directions for each native sit phase")
    parser.add_argument("--action-source", default="b4_rest_shield/rest.json",
                        help="action path relative to art/hoplite/actions; B4 remains the default")
    parser.add_argument("--action-name", default="Hoplite_B4_Rest_Shield_Phases",
                        help="action name within the source JSON; B4 remains the default")
    args, passthrough = parser.parse_known_args(argv)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    config = json.loads((args.base_config or SPRITES / "sprite_config.json").read_text(encoding="utf-8"))
    config["blocks"] = {
        BLOCK: {"source": args.action_source,
                "action": args.action_name, "extras": "props"}
    }
    config_path = out / "sprite_config_rest.json"
    config_path.write_text(json.dumps(config, indent=1), encoding="utf-8")

    sys.path[:0] = [str(ACTIONS), str(SPRITES)]
    import bpy  # noqa: E402
    from mathutils import Matrix  # noqa: E402
    import b1_common  # noqa: F401,E402
    import b2_common as b2  # noqa: E402
    import b3_common  # noqa: F401,E402  (B4 retains B3's power grip)
    import carrier  # noqa: E402
    import render_sprites  # noqa: E402

    carrier.BLOCKS[BLOCK] = (dict(first=0, last=255, base=-8,
                                  phases=range(1, 33), facings=range(8), alt=False)
                             if args.all_facings else
                             dict(first=0, last=31, base=-1,
                                  phases=range(1, 33), facings=(carrier.FRONT,), alt=False))
    original_slot_name = carrier.slot_name

    def private_slot_name(block, phase, facing):
        if block == BLOCK:
            return f"body_pikeman_rest-{carrier.slot(block, phase, facing)}"
        return original_slot_name(block, phase, facing)

    carrier.slot_name = private_slot_name

    class ShieldExtras:
        """Apply B4's per-phase shield matrices; the spear remains in its B3 grip."""

        def __init__(self, ctx, meta, poses):
            phases = sorted(poses)
            rows = meta["objects_armature_space_4x4_row_major"]
            assert set(rows) == {b2.SHIELD}, sorted(rows)
            assert len(rows[b2.SHIELD]) == len(phases) == 32
            matrices = [Matrix([flat[j:j + 4] for j in range(0, 16, 4)])
                        for flat in rows[b2.SHIELD]]
            self.phases = phases
            self.hook = b2.PhaseObjects(ctx, {ctx.props[b2.SHIELD]: matrices})
            self.restore()

        def __call__(self, phase):
            self.hook(self.phases.index(phase))

        def restore(self):
            self.hook.restore()
            self.hook.ctx.props[b2.SPEAR].hide_render = False
            bpy.context.view_layer.update()

    render_sprites.PropExtras = ShieldExtras
    sys.argv = [sys.argv[0], "--", "--config", str(config_path), "--out", str(out / "raw"),
                "--blocks", BLOCK, *passthrough]
    render_sprites.main()


if __name__ == "__main__":
    main()

"""Isolated B4 melee reach experiment; never writes B3 or the installed preview.

The Pikeman carrier offers exactly eight poses for each pitch and facing. This
candidate keeps its native hit poses and pitch variants, and modestly lengthens
the underarm drive in phases 3-4. Native tempo is unchanged; see the companion
README before attempting runtime use.

Run in headless Blender with the approved uniform-scale base:
  blender --background -t 2 --factory-startup --python-exit-code 1 BASE.blend \
      --python art/hoplite/actions/b4_melee_reach.py -- quick
Omit ``quick`` for eight-facing previews and a 40 fps native-timing movie.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b3_melee as melee  # noqa: E402


def main():
    import b1_common as b1
    import b2_common as b2

    # b3_melee imports b3_common, which redirects the shared writers to b3.
    # Redirect them before *any* candidate build to protect approved B3 files.
    candidate = b1.ACTIONS / "b4_melee"
    b1.DATA = b2.DATA = candidate
    b1.WORK = b2.WORK = b1.ACTIONS / "_work" / "b4_melee"

    melee.UNDERARM = {
        **melee.UNDERARM,
        4: ((0.38, 0.11, -0.43), 11.0),  # B3 0.33 m forward
    }
    melee.WEIGHT = {
        **melee.WEIGHT,
        4: (0.025, -0.02),
    }

    ctx = b1.Ctx()
    assert ctx.uniform, "Open the approved uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    masks = b2.arm_masks(ctx)
    built = {}
    for name in ("level", "up", "down"):
        poses, checks = melee.build_pitch(ctx, refs, name, ppm, masks)
        built[name] = poses, checks
        path = candidate / f"{melee.STATES[name]}.json"
        saved = json.loads(path.read_text(encoding="utf-8"))
        old_key, = saved["actions"]
        saved["actions"] = {old_key.replace("B3", "B4"): saved["actions"][old_key]}
        saved["meta"]["candidate"] = "B4 reach-only test; B3 native timing unchanged"
        path.write_text(json.dumps(saved, indent=1), encoding="utf-8")
        print("## B4", name, "phase 3-4", checks["table_steps_px"].get("3-4"),
              "wrist", checks["grip"]["wrist_bend_deg_max"],
              "face min", min(row["face_mm"] for row in checks["face_to_shield"].values()),
              "overlaps", {k: {key: count for key, count in row.items() if count}
                            for k, row in checks["overlap_pairs"].items()})

    if "quick" in sys.argv:
        return

    views = tuple(f"g{i}" for i in range(8))
    for name in ("level", "up", "down"):
        poses, _ = built[name]
        b1.render_views(ctx, f"b4_melee_{name}", poses,
                        [f"{i} {melee.NAMES[i]}" for i in range(1, 9)],
                        views=views, tag="phase", ppm={view: ppm for view in views})

    # The movie uses the *native* carrier table at its actual 40 fps cadence.
    # It is a review of poses only, not a claim that the attack was slowed.
    b1.PPM["mp4"] = 200.0
    poses = [pose for name in ("level", "up", "down") for pose in built[name][0]]
    sequence = [(8 * pitch + phase - 1, 3)
                for pitch in range(3)
                for variant in melee.VARIANTS
                for phase in variant]
    b1.render_mp4(ctx, "b4_melee_reach", poses, sequence, loops=1,
                   name="b4_melee_reach")


if __name__ == "__main__":
    main()

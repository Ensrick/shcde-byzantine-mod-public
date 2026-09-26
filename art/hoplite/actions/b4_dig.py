"""Isolated Hoplite digging review candidate based on the complete B3 action.

Run headless from the repository root with the uniform-scale shared body::

    & 'C:\\Program Files\\Blender Foundation\\Blender 4.4\\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 `
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
      --python art/hoplite/actions/b4_dig.py

B3 and the installed preview are unchanged. The whole-body B3 dig is retained;
only grip stations, the breakout reach, the back shield's sling pitch and visible
soil timing differ.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b4_dig_impl as b3  # noqa: E402

STAGE = "b4_dig"
DATA, WORK = HERE / STAGE, HERE / "_work" / STAGE
b1.DATA = b2.DATA = DATA
b1.WORK = b2.WORK = WORK

# The B3 upper hand was just 6 cm from the free end of the handle. Move both
# contacts 8 cm toward the blade, keeping their 28 cm separation and the
# original whole-body motion. B3's two-arm solver refits the wrists/elbows
# at every phase; no finger bones are edited.
b3.GRIP_AT = {"l": 0.14, "r": 0.42}
# Pull the breakout pose in modestly so the lower hand can stay on the handle
# through the heaviest reach; the spline still connects the same dig phases.
b3.SHOVEL_KEYS[9] = {**b3.SHOVEL_KEYS[9], "tip": (0.80, 0.12, 0.08)}

# B3 set the oval's long axis horizontally over the shoulders, which appears
# edge-on/dome-shaped at the native camera. The B4 implementation holds the
# shield vertical with a spine-dependent sling pitch while the body bends.

# The author wants the load visible from the first digging phase until the
# toss. Clods leave at 12-13 as in B3; there is no carried lump after 11.
b3.SOIL_ON = range(1, 12)

_save_state = b2.save_state


def candidate_state(state, actions, meta):
    actions = {name.replace("_B3_", "_B4_"): value for name, value in actions.items()}
    meta["candidate"] = "B4 offline review only; approved B3 and installed preview untouched"
    return _save_state(state, actions, meta)


b2.save_state = candidate_state
_render_views = b1.render_views


def candidate_views(*args, **kwargs):
    if kwargs.get("tag", "phase") == "phase":
        kwargs["views"] = ("3q", *(f"g{f}" for f in range(8)))
    return _render_views(*args, **kwargs)


b1.render_views = candidate_views
_render_mp4 = b1.render_mp4


def candidate_mp4(*args, **kwargs):
    kwargs["name"] = "b4_dig"
    return _render_mp4(*args, **kwargs)


b1.render_mp4 = candidate_mp4
_write_manifest = b1.write_render_manifest


def candidate_manifest(state, blocks, extra):
    extra["title"] = "Hoplite B4 digging candidate: corrected grip, soil timing and back shield"
    extra["notes"] = [
        "B3 body retained; both hands moved 8 cm down the 1.30 m handle; breakout pose pulled in 10 cm.",
        "Dirt on the blade in phases 1-11, then clods thrown in 12-13; shield oval vertical on the back.",
        *extra.get("notes", [])[1:],
    ]
    return _write_manifest(state, blocks, extra)


b1.write_render_manifest = candidate_manifest
b3.main()

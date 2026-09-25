"""Measure the APPROVED spearman exactly as validate_candidate.py measures the candidate.

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/hoplite/shared_spearman/shared_spearman.blend --python <this folder>/measure_approved.py

The approved file is opened read-only and never saved (Sol's V2 walk is appended in memory).
Writes out/old_raw.npz (per-frame arrays, git-ignored) and old_metrics.json.
"""

import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import us_lib as us  # noqa: E402

T0 = time.time()
assert Path(bpy.data.filepath).resolve() == us.APPROVED.resolve(), bpy.data.filepath
rig = bpy.data.objects[us.RIG]
_v2, check = us.append_v2_action(rig)
actions = [a for a in sorted(bpy.data.actions, key=lambda a: a.name)
           if a.slots and a.slots[0].identifier == "OB" + rig.name]
summary, raw = us.record_file("old", actions, us.REVIEW_ACTIONS, us.REVIEW_ACTIONS)
summary["source_sha256"] = us.sha256(us.APPROVED)
summary["v2_rest_check"] = check
us.OUT.mkdir(exist_ok=True)
np.savez_compressed(us.OUT / "old_raw.npz", **raw)
us.log("raw arrays saved", f"{time.time() - T0:.0f} s")
summary["loadout"] = us.loadout_check("old", [us.SOL_FRAMES, us.GEAR_FRAMES],
                                      [bpy.data.actions[n] for n in us.REVIEW_ACTIONS])
us.write_json(us.HERE / "old_metrics.json", summary)
us.log("old metrics written", f"{time.time() - T0:.0f} s")

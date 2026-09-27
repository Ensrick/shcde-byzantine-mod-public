"""Render eight mounted facings of a geometry-selected rider team-mask proof.

Run via run_proof.ps1 against the approved shared uniform-scale .blend. Output
is isolated under _work/team_mask_proof; beauty frames/atlases are untouched.
"""

import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_mounted as bm  # noqa: E402
import render_private_frames as rp  # noqa: E402
import team_mask  # noqa: E402


sc, kit, samples = rp.build_mounted_samples()
sample = samples[0]
rp.hc.play(sc.horse, bpy.data.actions["Horse_Gallop"])
rp.hc.frame_set(0)
bm.apply_rider(sc, sample["pose"])
kit["spear"].matrix_basis = sample["spear"]
bm.set_strap(kit["strap"], sample["strap"])
bm.set_reins(kit["reins"], sample["reins"])
bpy.context.view_layer.update()

writer = rp.FrameWriter(root=HERE / "_work" / "team_mask_proof", size=rp.SIZE, resume=False)
writer.ready()
regions = team_mask.prepare_scene()
for facing in range(8):
    writer.frame("rider", "ride", 0, facing)
assert writer.done == 8 and writer.pivot is not None
print("BORDER_RIDER_MASK_PROOF " + json.dumps({"regions": regions, "pivot": writer.pivot,
                                                "frames": writer.done}), flush=True)

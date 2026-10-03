# Border Rider victory: quieter head motion — R53

Author: "That head movement is a little too extreme, you can have him tilt his
head back a bit. Other than that, decent work."

Only the `Head` rotation keys change. Replace the R52 donor-derived head turn
with a five-degree backward tilt, eased in during the raise, held during the two
lance lifts, and eased out during recovery. The four-second timing and all other
action curves remain exactly the same. Torso movement still carries the head
naturally. Original local head translation/scale, fingers, grips, shield, horse,
geometry and materials are protected. The R52 scene is immutable.

Sources and SHA-256 values: `build_receipt.json`. The R52 reference provenance
remains Quaternius CC0 UAL1 `Dance_Loop` for coordinated body rhythm. This head-only
correction is a small directional edit, not a new whole-body animation or mocap.
The previous salute received qualified positive feedback; this revised head
motion was accepted by the author on 2026-10-02: "That's good, what animations
are we missing?" Acceptance covers the displayed three-angle motion. Eight-facing
sprite generation, full equipment contact review and runtime routing remain
separate. No sprites or game installation.

## Reproduction

Use `art/varangian/gear/run_blender.ps1` headlessly, with
`art/border_rider/candidates/shared_mount/victory_head_r53.py`:

1. `build`: load the R52 saved scene from its receipt. Copy its action and replace
   only the four Head quaternion curves. The lateral pitch axis is calibrated
   in the neutral head's local frame; negative pitch raises the face slightly.
2. `check`: reopen the R53 candidate recorded in the receipt. Verify all retained
   curve coordinates, handles and interpolation against their source hash;
   compare every non-head local pose at 193 half-frame samples exactly. Check
   head rotation target, source location/scale, mesh/material digests and guards.
3. `render`: load that checked R53 scene. Reuse R52 native atlas lights, three
   cameras, 440-pixel views, 16 Cycles samples and every second animation frame.
4. Run `compose_victory_head_r53.py` with Python/Pillow. Composition changes only
   review background, labels and GIF palette. Four seconds, 48 displayed frames.

The native scene and raw frames live in ignored `_work/`. Review media and
receipts are retained alongside this note. Preserve these files when sharing a
local art package; the native scene is not in the Git commit.

## Actual checks and limits

Fresh saved-scene checks passed at 193 samples. Every non-head local pose and
all non-head action curves are identical to R52. Head local offsets/scales and
original mesh/material fingerprints are unchanged. Tilt peaks at five degrees
and returns to neutral at both ends. Original R52 fist, weapon/shield mount,
horse/tack and sampled shaft checks are inherited through unchanged motion and
geometry; they were not repeated as a new collision audit. There is no complete
body self-collision or continuous collision certificate. Numeric preservation
does not establish convincing motion; the author reviews the three-view GIF.

All 144 native frame renders passed full-figure alpha bounds. Each GIF decodes
to 48 frames and exactly 4,000 ms; the combined three-view GIF is 2.71 MB.
The three-angle keyframe sheet and single-view salute poses were visually
inspected, and the GIF decoded successfully. The displayed motion is author-accepted.

Repeatable lesson: for a head-only amplitude correction, copy the saved action
and replace its explicit rotation channels. Calibrate pitch in the neutral
anatomical frame instead of mixing a world-space rotation setter with animated
joint translation. Hash the protected curves and compare intermediate poses so
an unrelated limb/body adjustment cannot slip into a narrow correction.

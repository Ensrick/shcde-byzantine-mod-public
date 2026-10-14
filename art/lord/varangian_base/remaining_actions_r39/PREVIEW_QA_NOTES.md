# Review a displayed defect before changing the model

**Inspection correction, 2026-10-14:** the author rejected the V6 head shake in the middle of the combined reel. That segment is superseded review evidence; the original R38 walking segment remains protected. See [head-motion case](inspection/head_motion_review/CASE.md) for the separate candidate and actual checks.


## Protect the approved equipped hold, not only mesh data

The author rejected the R39 one-handed calm walk on2026-10-14. That candidate
preserved the original body gait, raw meshes, fists and right-hand mace mount,
but deliberately assigned a new action to the separate arm rig. The left hand
left the shaft and the right arm moved outward. Those numerical checks passed
the wrong requested carry style. A historical checklist's proposed one-hand
walk was not authority to replace the more recently approved paired hold.

Current walking selection is [CURRENT_WALK.json](CURRENT_WALK.json), using the
exact original approved R38 actor for both review-state names. The scoped
`walk_hold_regression/check_current_walk.py --self-test` verifies those original
source/media bytes and rejects the actual V5 manifest and replacement arm
action. Its scope is selection/provenance, not a universal anatomical check.
Both grips, original static arm controls, active action assignment and mace
mount belong to the protected equipped pose. A new carry style requires the
author's direction. Clearing a trial action without restoring original static
control values is not a reliable restoration; select the intact source instead.

The rejected source and movies are retained, and the corrected reel reuses the
actual original approved full walking clip. No new pose, model, fingers, rig or
cloth simulation was needed. See [the causal record](walk_hold_regression/CASE.md).

## Distinguish displayed gaps from stored pixels

Inspection G52, 2026-10-14, exposed a review-display failure mode. Root and
the media owner saw apparent leg gaps in large chronological JPEG sheets.
The affected outputs were23,33 and48, corresponding to source46,66 and96.
An independent review of the exact stored native PNGs, decoded MP4 frames
and JPEG cells found continuous leg coverage. Root also opened each original
480x576 PNG at original detail and confirmed intact purple cloth and boots.
The initial failed displayed review is retained; no model correction occurred.

For this incident the JPEG cells differed from their expected resized decoded
frames by mean absolute RGB errors0.77645,0.79066 and0.79938 on a0–255 scale.
Fresh video decoding matched the saved diagnostic decoded pixels exactly.
These are observations for this case, not general acceptance thresholds.

When a sheet or tool view appears to remove geometry:

1. Preserve the sheet, its exact source and output frame identifiers, file
   hashes and the initial visual finding. Do not edit or recolor the body.
2. Open the original native image individually at original detail, then its
   adjacent frames and the same phase in another fixed view.
3. Decode the actual delivered video again and compare that frame with both
   the native PNG and the stored JPEG cell. Use exact pixel regions, keeping
   cell resizing separate from video compression.
4. Show unretouched crops when needed. Verify pixels actually stored on disk
   before attributing an apparent gap to the mesh, rig, material or renderer.
5. Record the narrow conclusion and its limits. A display discrepancy does
   not approve the action or establish all geometry contacts; conversely, it
   must not trigger a destructive repair to intact protected geometry.

The complete current-body preview receipts and separate author-review state
remain in [REVIEW_INDEX.md](REVIEW_INDEX.md) and [PROGRESS.json](PROGRESS.json).

## Check the encoded reel clock as well as its frame count

The first concatenated reel contained all248 intended frames in the correct
order, but the final MP4 sample had zero duration. Its reported length was
8.233333s instead of248/30=8.266667s. Frame count alone would have missed it.
The corrected final file has248 samples of512 ticks at timebase1/15360.
Independent packet-table review confirms unchanged frame timestamps/order;
only the terminal sample duration was normalized to1/30s. All744 body-panel
bindings were rechecked. Original source clips and inspection holds did not
change. Failed clock and incompatible CLI attempts remain preserved.

For future reels, verify decoded count, every output timestamp, nominal rate,
final sample duration and exact action-to-source phase bindings. Describe a
verified encoding-clock correction separately from changing an animation's
speed, source poses or holds. Do not add a duplicate animation frame merely
to make duration metadata pass.

## Review the gesture at its actual playback speed

The V6 inspection reused a complete `Idle_No_Loop` gesture, but the donor's
repeated head turns read as a nervous shake. Smooth individual joints and a
preserved grasp did not establish a suitable action. Review head movement
relative to the chest across the complete timed clip, including its reversals
and pauses. A source name or a few sampled poses is not semantic acceptance.

The narrow correction samples four existing whole-body poses and blends every
channel on one shared phase clock. The actual rejected path fails the scoped
slow-inspection timing check; the saved correction passes its speed, reversal,
pause and recovery checks. These thresholds apply to this inspection, not to
other motions or universal anatomy. Complete multi-angle pixels and the author's
verdict remain necessary. Native timing must be reviewed separately rather than
silently compressing the accepted review clip back into the old bank duration.

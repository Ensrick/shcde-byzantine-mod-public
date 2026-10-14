# Review a displayed defect before changing the model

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

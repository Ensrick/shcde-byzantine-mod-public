# Rawhide: approved single hide plus a second hide

This review preserves the author's locked-in single hide as the bottom layer.
`approved_hide_bottom.png` is byte-for-byte identical to the approved source
in `r4/folded_hide_token.png` (SHA-256 asserted by the script).

`patterned_hide_top.png` is a separate new hide made with the built-in image
tool from the approved one. It retains the same folded form and physical size
but has a different organic tan-on-tan surface marking. The script places it
on top without resizing or repainting either source. The bottom hide remains
visible at the front and left edges. Neither hide is tied.

- `two_hide_comparison.png`: one approved hide beside the two-hide stack.
- `two_hide_stack.png`: transparent, full-resolution stack source.
- `two_hide_game_scale.png`: provisional 18 × 15 px downsample for readability
  checks only.

Run `py -3 compose_two_hides.py` in this folder to rebuild the composite and
comparison. The top-hide pattern and placement are a **review proposal**. No
game assets or installed mod files were changed. The three-hide stack awaits
review of this two-hide step.

# Rawhide: third loose hide with flush edges

This is a review of the first three raw hides. The locked-in first hide is
copied unchanged from `r5` and verified by SHA-256 when composing. The second
hide is the reviewed patterned one from `r5`. The third hide is a newly
generated single hide with the same physical dimensions and fold, with a
different restrained surface marking.

`compose_flush_stack.py` places every hide at x=0. It increases only the
vertical height of the pile, so the side edges remain aligned. It does not
rescale or repaint any of the source hides. This also corrects the previous
two-hide preview, which had shifted the top hide sideways.

- `one_to_three_flush_comparison.png`: 1/2/3 review at one common display
  scale, so each individual hide appears the same size.
- `two_hides_flush.png`, `three_hides_flush.png`: transparent source stacks.
- `1_hide_native_scale.png` through `3_hide_native_scale.png`: provisional
  small-size readability checks.

Run `py -3 compose_flush_stack.py` from this folder to rebuild. This is not
installed in-game. The four-hide parcel remains the approved wrapped/tied
source from `r4`, pending a separate handoff review.

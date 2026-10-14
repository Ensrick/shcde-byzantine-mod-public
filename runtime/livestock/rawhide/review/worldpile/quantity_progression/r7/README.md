# Rawhide review: distinct physical forms

The prior review varied surface colors but repeated the approved hide's form
and tears. This version keeps the approved first hide byte-for-byte unchanged
and replaces only the second and third candidate hides. Those new sources have
different fold contours, corners, silhouettes, and tear locations while
retaining their established broad tan color markings.

The image-editing tool returned the two new shapes around 12% wider than the
approved source. `compose_distinct_forms.py` normalizes only those candidates
to the approved hide's 1084×770 visible footprint, then stacks all pieces at
the same x-coordinate. The normalization makes the individual pieces the same
size without changing the locked-in first hide. The script verifies the first
hide's SHA-256 before building the review.

- `distinct_single_hides.png`: three physical forms shown separately, at the
  same display scale so the differing contours and tears can be inspected.
- `one_to_three_distinct_stack.png`: one-, two-, and three-hide progression.
- `two_hides_flush.png` and `three_hides_flush.png`: transparent composites.
- `second_hide_source.png` and `third_hide_source.png`: unnormalized outputs
  from image editing; `hide_2_equal_footprint.png` and
  `hide_3_equal_footprint.png` are the actual stacking inputs.

Run `py -3 compose_distinct_forms.py` from this folder to rebuild. These are
review assets only; no game art or Stockpile logic has been installed.

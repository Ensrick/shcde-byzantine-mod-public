# Rawhide review: coarse edges on distinct forms

This revises the second and third hides from `r7` after the author found them
too smooth. The locked-in first hide is copied byte-for-byte unchanged and
checked by hash by `compose_distinct_forms.py`.

The second and third hides retain their different fold contours, tear sites,
and broad tan color markings. Their exposed edges now have visibly irregular
fibers and frayed strands so they read as rawhide rather than finished leather.
The third has extra fraying along its long outer edge, which remained too clean
on the first pass. The image-editing tool produced larger source canvases, so
the script normalizes only those new hides to the approved hide's visible
footprint before stacking them flush at the sides.

- `distinct_single_hides.png`: compare the actual three forms and edges.
- `one_to_three_distinct_stack.png`: inspect the one/two/three progression.
- `second_hide_source.png`, `third_hide_source.png`: transparent image-edited
  outputs; `hide_2_equal_footprint.png`, `hide_3_equal_footprint.png` are the
  normalized versions used in the stacks.

Run `py -3 compose_distinct_forms.py` from this directory to rebuild. These
are review assets only; no game sprites have been installed.

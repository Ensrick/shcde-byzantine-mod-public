# R118 - underhand downward lance stab (new second attack)

Author, 2026-10-06: "we need a second attack animation where he holds the
spear underhand and stabs down." Underhand = palm down on top of the haft, per
the author's 2026-10-02 ruling on R41 ("we need palm down").

`candidates/shared_mount/underhand_stab_r118.py` (shape, body overlay, key
probe) + `build_underhand_stab_r118.py` (bake and checks), on the R46 source
scene with the R47 native right-arm solver: low ready grip at the hip, wind-up
up and back with the shoulders turned out (-18 deg) and a slight back lean
(-6 deg), stab forward and down along the shaft with the shoulders turning in
(+12 deg) and the torso leaning in (+14 deg), recovery, same 49-frame timing.

Trials: the spear at 31 deg down ended 16 cm short (the palm-down arm cannot
reach below about 1.53 m in front of him). Final: 22 deg down from a raised
wind-up. Result (`build_receipt.json`): stab drop 13.5 cm, forward travel
54 cm, pitch -22.0 to -21.4 deg, no sideways sweep, stroke within
6.2 cm of a straight line (tip 5.5 cm), spine overlay up to
6.6 deg per joint, protected bones unchanged (3038 comparisons).

Round shield mounted (`shield_swap_r117.py`); cape in `review/cape_stab_r118/`,
six angles: [stab_loop_six_views.mp4](../cape_stab_r118/stab_loop_six_views.mp4).
**3D-APPROVED, author 2026-10-07: "Great!"** Not exported or installed.

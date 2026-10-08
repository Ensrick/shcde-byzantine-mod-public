# R27 bent/upward elbow rejection; R28 static lockout

Author, 2026-10-07:

> You have the right elbow twisted to point up, visible from the side. The elbow should be nearing locked out

R27 failed author 3D review. Preserve source commit
`6f13752c090ed0a2bfb869dae0ef06c125946b1e` and saved candidate SHA256
`8f34d30de732535a5e3130b997acf3e6c3fa17df2a605e33ec695f6a74f0d979`.
It was not installed. Installed dig/fill stays B4; no game launch, desktop
input or live/game verdict is relevant or claimed in this static correction.

Observed: the side render's right arm still folds sharply, with an upward
elbow contour. Native R27 flexion is 94.19 degrees, far from a soft lockout.
The previous fitter checked the elbow's location down/front of its shoulder,
not the requested degree of extension or bend direction relative to the
shoulder-wrist line. That insufficient pose contract allowed an author-rejected
shape despite passing original wrist/contact and scoped mesh diagnostics.

| Current requirement | Gate / remaining boundary |
| --- | --- |
| Right arm nearing locked out | Saved C flexion is 25.000086 degrees, where 0 means straight; retain the original hard 3–150 degree anatomical interval. Soft lockout is a pose target, not a new hard bound. |
| Elbow no longer points upward | Elbow displacement from shoulder-wrist line faces projected down; inspect real side skin/sleeve contour separately. Bone geometry does not certify that contour. |
| Working shovel slant, ground insertion | Actual shaft no steeper than protected p14; render whole tool and hands together. |
| Preserve grips/body/appearance | Original full RH contact, both palm orientations/radial offsets/fingers, native lengths/rests/scales/assets, source feet and back shield. Only prior conditionally authorized LH axial travel if required. |
| Static destination only | One frame, no keys, interpolation, recovery, full motion/bank, export or installation. |
| Author approval remains pending | Numeric, actual triangle and agent pixel passes never stand in for the author's verdict. U-HOP-02 remains open. |

High-confidence cause: R27's near shoulder/hand target distance requires a
deeply folded elbow. Changing only elbow swivel cannot straighten a fixed-length
two-bone chain. R28 changes the coupled static tool/shoulder placement within
protected anatomy and original hand contacts, then reads the saved native pose.
No source grasp reversal, limb stretching or widened wrist/elbow cap is allowed.

R28 trial A reached the extension/pole target but failed independent actual mesh
inspection: three right padded-sleeve/cuirass triangle crossings, with no added
skin identities. That numeric geometry/pixel result was insufficient to propose
the saved pose. C changes the coupled static placement by about 6 mm additional
LH axial travel and freezes both fitted elbow positions in `end_pose.json`.
The builder applies those exact positions through the original native solver,
instead of selecting a nearby elbow-circle point again; reach, segment lengths
and original hard wrist/elbow caps are still enforced.

Final C SHA-256:
`8ea336d58857e63a61745cdf48639f1c35fcb56db484890693358bf5abc7ffdf`.
`out/inspect_c_independent.json` passes the reopened protected-pose checks with
zero crossings across all four scoped skin+sleeve/cuirass/shield pairs.
`out/lockout_c_independent.json` measures right flexion 25.000086 degrees and
projected-down bend alignment +0.10453. Actual shaft pitch is 45.000009 degrees
versus source 47.010156; the tip is at the ground plane. Both feet, back-shield
mount, complete RH grip, both palm/radial orientations, all fingers, assets,
rests, lengths, scales and original hard bounds pass their saved-pose checks.
LH axial travel is 34.61 cm using the prior conditional author permission;
10 degrees extra working lean and 5 cm hip support remain static accommodation.

Matching review copies are `saved_pose_checks.json`, `lockout_check.json` and
`shaft_pitch_check.json`, pinned by `manifest.json`. `start_and_end.png` compares
the approved source with C; `elbow_before_after.png` preserves the rejected R27
side beside C. `static_pixel_review.md` identifies the reviewed image/candidate
receipt. Only the right diagnostic hides the back shield; equipped front and
front34 remain part of the static review. Author acceptance is still pending.

The zero counts cover the existing distal selector, which excludes proximal
65% of upper arms and intentional joins. Complete nesting, penetration depth,
full-body collision freedom and any route into this pose are not certified.

Bounded diagnostics distinguish reach, original wrist bounds, desired pole,
actual contact and actual mesh gates. R27 is measured first as the RED baseline;
the same saved-pose regression and full static inspection are used on R28.
Any unsuccessful trial remains local/ignored. Production front/side/three-quarter
views are inspected before proposing the pose, with right diagnostic shield
visibility identified. Human-authored shovel references remain the previously
viewed KayKit Tools and author's protected p14 stance; a numerical solve is
not a human quality reference.

Review scope: one static pose. All in-between movement, loaded shove/pry/lift/
toss/recovery and reverse fill, approved transferable motion, sprite export and
in-game acceptance remain unhandled/open. Root native/pixel inspection is a
self-audit; delegated reviews are identified in their own receipts.

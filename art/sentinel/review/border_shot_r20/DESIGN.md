# Author direction, 2026-10-02

R19 shooting was rejected as terrible despite its sampled numerical passes.
The author explicitly favors the Border Rider archery and asks about existing
Quaternius bow clips. The installed UAL1/UAL2 Standard GLBs contain 43 clips each,
none named for bows, arrows or archery. Their exact names/hashes are inventoried.
This does not assert that no other Quaternius pack/version has archery.

Use the current Border Rider R36/R38 32-phase sequence as the requested donor.
Its source is local procedural work, not a human-authored Quaternius bow clip.
Inspect the actual donor motion and standing adaptation separately. Preserve the
approved body, strap, oval quiver, shield patterns and original finger channels.
R19's cleared geometry is not evidence of convincing motion. No sprite export
or game installation is part of this correction.

The target left wrist was baked for shield use. Retarget complete source arm
chains and measured physical hand axes across that different rest frame, rather
than copying an incompatible wrist quaternion or solving fists separately.

## Final R20 candidate

`Sentinel_Border_Rider_Shot_R20.blend` adds one new action to the clean R18
checkpoint. It is an adaptation of the Border Rider source, pending author
visual review. The original body, rest skeleton, materials, UVs, weights,
mounts, finger-local channels and earlier actions are preserved. The seven
shield-pattern approvals are retained; no new animation approval is inferred.
The R18 smooth brown strap and R17 oval hip quiver remain fitted through the
R18 local dressing adapter. Borrowed helmet/bow/arrow dressing is loaded into
memory for renders; the dressed vendor scene is never saved.

The actual donor is `border_rider/candidates/shared_mount/shoot_directions_r36.py`,
also used by R38. It builds the 32-phase shot through `border_rider/build_actions.py`.
`donor.json` freezes the source pose and prop samples, rest frames and helper
hashes. This is existing procedural work explicitly requested by the author,
not a discovered Quaternius bow clip. The installed Standard packs each contain
43 named clips; `quaternius_inventory.json` records their complete inventories
and hashes. Other packs and versions have not been exhaustively inventoried.

Direct transfer was tested first and failed the target's wrist and head/gear
fit. `initial_transfer.json` and `retarget.json` describe that rejected control,
not the final action. Source torso/head motion and the original standing base
remain, while both full arm chains are fitted to the Sentinel's physical grip,
hip-quiver retrieval, jaw anchor and clearance. R19 supplies only its physical
grip/jaw fitting checkpoint; its rejected choreography is not reused.
The right shoulder has 12 degrees of protraction; the full-draw bow-hand target
is extended by 5.5 cm. Release and recovery paths clear the helmet drape.
No model/rest-rig enlargement or geometry deformation was introduced.

Sequence-wide candidate selection penalizes adjacent arm rotation. A remaining
lift branch change required connected upper/forearm interpolation for both arms
at phases 7 and 8, with natural relative wrists and unchanged fingers. Arrow
retrieval direction is eased into the nocked direction in those same phases.
`lift_smoothing.json` describes that limited correction; `fitting.json` records
construction choices before smoothing. `frames.json` is the final pose cache;
`audit.json` is the final measured posture/contact result. The largest remaining
adjacent arm rotation is about 66.8 degrees over a source 50 ms sample at 7 to 8,
so sampled clearance is not proof that the source pace will look good to the
author. Appearance and cadence still need visual review.

## Verification and review coverage

All 32 actual equipped poses pass the scoped arm-versus-body/cuirass/shoulder
cover/head/helmet surface and containment checks outside the original explicitly
measured sewn underlap permissions. Raw underlap contacts remain separately
recorded. The loop closes exactly in the evaluated pose cache. Fresh native
reopen verifies every protected scene feature and earlier action, with maximum
native world-matrix error `1.1920928955078125e-06`. These are sampled checks,
not continuous collision, complete prop/self-contact or whole-unit certification.
Other shooting heights/actions require separate review.

`geometry.py` corrects a diagnosed containment false positive: the old capped
ray test called 16 hand points inside the cuirass even though they were about
18–22 cm from its actual surface and visibly below/outside it. Containment-only
copies weld coincident UV-seam vertices at 1 micrometre and reject points outside
the actual triangle bounds before ray parity. Actual crossing checks still use
the uncapped evaluated surfaces, with unchanged sewn exceptions. The initial
failed transfer and a deliberate wrist half-turn are detected by
`negative_controls.json`; actual inside-head and outside-volume fixtures also
behave correctly. `inside_diagnosis.json` retains the original false positives.
`failed_fit.json` is a historical failed construction probe, not the final audit.

The complete loop was rendered from the fresh candidate in fixed front, side,
three-quarter, unobstructed-arm and atlas camera/light/team-tint views. The
32-phase close sheet and the front/side phase sheet were inspected. Previews
last 1.95 seconds: 39 source table entries, each held for two updates at 40 fps.
GIF encoding merges an identical held aiming pose into 31 decoded images while
retaining the full duration. `media_audit.json` records the decoded media.
This is the Border Rider source review cadence. The Sentinel's Archer carrier
uses 17 unique phases over 129 updates (3.225 seconds); conversion has not been
performed or installed. No sprites were exported and no game assets changed.

## Reproduction

Run scripts with headless Blender 4.4, `--factory-startup -t 2 --python-exit-code 1`.
Extract the donor with `extract_donor.py`; generate the initial control with
`adapt.py`; fit with `fit.py`; run `smooth_lift.py`, then `audit.py` and
`controls.py`. Run `package.py` with `build`, `fresh`, then `clips` arguments.
Use the bundled Python/Pillow runtime for `compose.py`. Do not rerun
`inventory.py` during finalization: it records the initial research state in the
current-review tracker. The clean candidate requires the local dressing adapter
for its preview props. Check source hashes before regeneration.

The prior lesson remains explicit: numerical contact and joint passes did not
make R19 convincing, and the author's rejection takes precedence. R20 remains
pending author review rather than approved or game-ready.

# Vanguard loaded elbow outward, R78

Author correction: R77's elbow is turned inward; turn it farther outward.
This is a separate offline pose/motion candidate. Nothing is exported or installed.

## Scope

The frozen R77 input and hash are recorded in `manifest.json`. Only the right
upper arm, forearm and hand rotations are changed. The original fingers, outfit,
shield, shaft attachment, loaded weapon position/direction and full-body motion
are retained. The previous complete action and recovery remain present for
inspection; forward throw drive/release timing are still unfinished as in R77.
Frame 57 was only described as close by the author, not approved as a whole action.

The elbow guide moves toward the character's right side, in the current torso
frame. The solve requires at least 45 mm of outward displacement in every
loaded pose (frames 18–57), targets about 55 mm, and retains the elbow below the
wrist. The grip can roll around the round shaft while its point and directed
axis stay fixed. No fingers or mesh vertices are moved to fit the shaft.

Relative to R77, the local art solve caps extra upper-arm axial turn at 20
degrees and total upper-arm change at 30 degrees. It retains the calibrated
25-degree wrist bound, 8–135-degree elbow bend and 90-degree forearm turn search
bound. These are recorded local art controls, not universal anatomical limits.
The correction fades over the existing entry and recovery, returning exactly
to the original initial pose.

## Reproduce and verify

Use `../victory_dig_r70/run.ps1` with hidden background Blender, two CPU threads:

1. Run `build.py` on the frozen R77 blend.
2. Run `verify_elbow.py` on saved R78. It independently compares actual elbow
   displacement, the bend direction's outward component, shoulder turn, loaded
   weapon target and every non-right-arm pose against the protected R77 action.
3. Run `audit.py` and `check_render.py check` for fresh appearance/native rig,
   finger and sampled contact checks.
4. Run `check_render.py grip 30 40 57` and
   `check_render.py grip_front 30 40 57` for loaded-arm close-ups.
5. Run `check_render.py quarter` and `check_render.py throw_side`, then bundled
   Python/Pillow `compose.py gif quarter throw_side` for complete 2.4-second views.

Source provenance remains the CC0 Quaternius UAL2 `OverhandThrow`, inspected in
`art/reference_workflow/cases/vanguard-javelin-r74-donor`. It establishes donor
coordination, not correctness of this locally adjusted grip or elbow pose.

The named contact checks sample integer and midpoint held-weapon poses (193),
and equipment/body contacts on 97 integer poses. They are surface checks, not
continuous collision or anatomical certification. Original appearance checks
cover 79 meshes, 85 materials and 70 native bind bones; 40 finger poses stay fixed.
Visual inspection and author acceptance remain separate from these checks.

## Process safeguard

Verify elbow position and the outward direction of its bend separately from
shaft position and wrist angle. Use the torso's side axis so camera rotation
does not change the meaning of “outward.” A guide only counts as a change when
the saved geometry/pose actually moves in that direction.

The initial preservation check detected tiny component changes in copied body
quaternions. The builder now copies all protected source animation curves
verbatim and changes only the three right-arm rotation channels. Compare
quaternion components up to sign rather than an acos-based near-zero angle;
the latter can report a spurious small rotation on float32 values. The strict
saved-file pose comparison must pass before the final review is packaged.
Earlier frames under `frames_pre_curve_preservation` are rejected diagnostic
output and must not be presented as the final saved candidate.

Next: author reviews outward elbow/hand alignment. Full throw drive, native
control migration and eight-facing sprite/event export remain later work.

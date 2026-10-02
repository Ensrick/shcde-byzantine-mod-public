# Border Rider R47 — straight low jab with longer pullback

User direction: aim slightly down, thrust straight, and pull back further first.
Baseline: R46 `Border_Rider_Body_Second_Jab_R46.blend`, SHA-256
`b400632c681fb8fe29114dd4a3f24d5f7ab72d75f505a635f146847b29ede9e6`.

Allowed: the seven native right-arm controls, dependent rigid spear motion, and
a bounded anticipation/reach pitch overlay on the three connected spine joints.
R46 body motion remains underneath: an additional 12-degree backward anticipation
and 4-degree forward reach are distributed over the spine, with no joint stretch.
Protected: R46 donor body turn/timing, horse/seat, original cupped fist,
native human-motion guards, live outfit binding, palm socket, meshes/materials,
bow/shield/tack, first attack, installed game assets and all unrelated work.

The source remains Quaternius CC0 UAL1 `Punch_Cross`, adapted in R46. R46 is a
preservation checkpoint, not a quality reference or approval of the whole action.
This is a separate review candidate. No sprite export or game installation.

The native shoulder guard remains -60 to +80 degrees. The fitter uses its existing
-60-degree limit for the deeper windup instead of the earlier -55-degree fitting
profile; no native guard is widened. All other native/art limits remain fixed.

## Process correction

A static proof rendered while the old action remained attached displayed the old
keyed pose, even though the fitter reported new controls. The key-pose renderer
now samples the source, detaches its action, and then fits/renders the frozen pose.
Full-action acceptance uses the saved, evaluated native action rather than solver
predictions. Downward pitch, sideways sweep, trajectory and pullback are separate
checks; a correct grip/hinge alone does not establish the requested thrust.

The R47 fitter uses double-precision internal FK, checked against Blender FK, and
an active set at existing limits. An unconstrained solve followed by clipping can
depend on an impossible wrist step and fail to make progress. Blocked joints now
leave the free solve; feasible gradient descent is a fallback when its projected
step fails. These are local fitting safeguards, not an automatic anatomy solution.

An experimental tighter sideways/vertical hand corridor produced a shoulder
branch jump (1,644 degrees/s). The existing continuity guard rejected it. It is
not the review candidate. The final fitter starts each frame from immutable R46
source controls, retains the 25-degree hinge target/30-degree checked guide, and
keeps aim direction separate from hand position. Increasing positional weights
alone is unsafe; compare the evaluated shoulder/forearm sequence before rendering.

## Saved candidate and check coverage

Native candidate: `_work/Border_Rider_Straight_Low_Second_Jab_R47.blend`, SHA-256
`57ab1a783d41278846de1b9c5559bd583fa47adc42004ded57e5842b8b870ec7`.
Action: `Border_Rider_Straight_Low_Second_Jab_R47_REVIEW`; 49 frames at 24 fps,
48 intervals/two seconds. The horse is stationary for this isolated action review.

The build checks 97 half-frame samples for native arm guards, original fist,
rigid weapon/socket, fixed seat/horse and actual shaft triangle contacts against
the visible horse, tack, live outfit, shield and a nonempty wrist region.
Another 97 evaluated samples check downward aim, sideways sweep and the posed-
chest elbow guide. 3,038 protected bone/frame comparisons have zero local-pose
change; the connected spine overlay has no translation/scale change and at most
4.20 degrees added rotation per joint. Fresh-reopen coverage is recorded separately
in `saved_checks.json`; the native scene and recipe hashes must match before media
can be composed. These samples do not prove continuous collision freedom or
establish visual author approval.

Measured pullback is 76.5 mm deeper than R46. The forward stroke grows from
551.6 to 588.0 mm (6.60%). Shaft pitch stays -8.32 to -7.62 degrees, with at most
0.57-degree sideways aim. Maximum sampled hand/tip departure from the straight
endpoint line is 52.1/52.9 mm. Maximum joint rotation speed is 495.6 degrees/s,
below the unchanged 700-degree/s fixture guard; minimum outward elbow offset is
87.5 mm and maximum hinge-guide deviation is 26.46 degrees. Original fist error
is under 0.7 micrometres; tested shaft contacts are zero.

## Reproduce and review

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/border_rider/review/body_jab_r46/_work/Border_Rider_Body_Second_Jab_R46.blend `
  -Script art/border_rider/candidates/shared_mount/straight_jab_r47.py `
  -Tag br_straight_jab_r47_keys

pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/border_rider/review/body_jab_r46/_work/Border_Rider_Body_Second_Jab_R46.blend `
  -Script art/border_rider/candidates/shared_mount/build_straight_jab_r47.py `
  -ScriptArgs '--checks-only' -Tag br_straight_jab_r47_build

pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/border_rider/review/straight_jab_r47/_work/Border_Rider_Straight_Low_Second_Jab_R47.blend `
  -Script art/border_rider/candidates/shared_mount/verify_straight_jab_r47.py `
  -Tag br_straight_jab_r47_saved_review

python art/border_rider/candidates/shared_mount/compose_straight_jab_r47.py
```

Use headless Blender 4.4 and external Python/Pillow. Cycles uses the atlas's actual
materials/lighting and reduced samples. Review media comprises side/three-quarter
and full-horse GIFs, matched R46/R47 windup/reach views, front/back and shield-hidden
diagnostic stills, and all-phase contact sheets. The compositor only adds labels,
background and GIF timing to real renders. Author review is pending; first attack,
sprite exports, runtime routing and installed game assets are unchanged.

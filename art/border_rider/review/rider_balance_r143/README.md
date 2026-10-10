# Border Rider: steadier mounted upper body — R143

Author direction, 2026-10-10: “Can you make it so that his upper body isn't
rocking so much with the horses movement? Like he has his ‘sea legs’ but for
horseback.”

**PROPOSED 3D review. Not exported, installed or author-approved.** The exact R142
complete mounted action and all prior sources are preserved. This round changes
only three native spine rotations during the existing entry/gallop/stop motion.
The upright stationary idles are preserved.

## Review

- `upper_body_before_after.gif`: fixed side crop, previous left / revised right.
- `spear_side_before_after.gif`: complete horse and rider, exact same camera.
- `quarter_before_after.gif`, `game_before_after.gif`: two additional comparisons.
- `balanced_three_angles.gif`: complete revised 4.8-second action, plus a 0.5-second
  final review hold. All comparisons use the original timing, unchanged materials
  and lighting, neutral grey background and a global GIF palette.
- Each GIF has a decoded phase sheet for inspecting entry, two gait cycles and
  return. The closer view enlarges the same render with one fixed crop; there is
  no image stabilization, tracking, texture editing or sprite masking.

## What changed

The original pelvis, chest and head all inherited approximately 12.6 degrees of
gait pitch. The correction cancels 75% of the measured cyclic pitch, distributed
across `spine_01`, `spine_02`, `spine_03` with weights 0.5 / 0.3 / 0.2. This leaves
natural residual pitch: the saved candidate measures chest 12.605 to 3.153 degrees,
head 12.424 to 3.108 degrees across two full gait cycles.

The reference attitude is the midpoint of the existing gait's measured extrema,
not a presumed symmetric sine wave. Maximum total compensation is 4.727 degrees;
the largest individual joint adjustment is 2.364 degrees. The source gait ramp
weights compensation during lowering and raising. At both stationary endpoints
the spine correction is exactly zero. Head/neck retain their original local
motion and benefit from the stabilized parent chain.

Hips, horse, legs, shoulder/elbow/wrist controls, original forty finger controls,
limb lengths and all non-spine local poses remain unchanged. The spear stays in
its original palm socket and the shield follows the existing forearm attachment.
The pelvis continues to follow the saddle: this is rotational compensation through
an intact spine, not a floating torso, suppressed horse gait or rigid frozen rider.
Bone locations/scales, constraints, geometry, weights, UVs, materials, team colors,
all equipment fittings and original actions are preserved.

## Evidence and limits

`entry_gallop_stop_native_receipt.json` binds the original and new native scenes,
all 289 reopened whole/half poses, bounded spine corrections and motion metrics.
Checks cover protected non-spine/horse poses, spine translation/scale, pelvis,
fingers, limb lengths, native right-arm workspace, original palm mount and actual
spear crossings with armor, horse, shield and quiver. They do not establish that
the result is visually approved or universally anatomically correct.

`balance_shot_receipt.json` and `cape_provenance.json` bind a fresh no-wind native
cloth simulation. The original approved upright cloth seed, full model, exact
animated armor, horse and equipment participate in the established collider
recipe. All checked native frames have zero reported cape surface crossings.
Physics is rebuilt for the changed body; the old cache is not reused.

The cloth's first/last native shapes still differ by about 3.45 cm. This preview is
a complete entry/action/exit audition, **not certification of arbitrary loop,
turn, interruption or gait-phase joins in the game**. The final native scene has
a 30-frame settling hold. The legacy helper filename `balance_full_cycles6.blend`
does not imply six motion cycles: this invocation explicitly uses one shot.

`full_render_manifest.json`, `layout_manifest.json`, `review_manifest.json` bind
exact frozen scenes, cameras, 219 new Cycles renders, all old comparison renders,
complete GIFs and decoded phase sheets. Source checkpoints are untouched. The
remaining full-facing/variant export, shared transition clock and game acceptance,
including the separate shooting duplication/back-spear faults, remain open.

## Reproduce headlessly

Use the repository's `art/varangian/gear/run_blender.ps1` wrapper with a unique
log tag, Hidden / BelowNormal. One Blender job at a time. A source hash mismatch
stops the job; never bypass it by opening a similarly named scene.

1. Run `inspect_motion.py` in headless Blender for read-only bone/world measurements.
2. Run `prepare_balance.py` for the complete native candidate and reopened checks.
3. Run `cape_stage.py` for capture and a fresh exact-armor cloth bake.
4. Run `render_preview.py` for all 73 phases at three original cameras.
5. Run `compose_review.py`, `review_gallop_details.py` and `finalize_review.py` with
   the configured Python/Pillow. Inspect the decoded full-action and neighboring
   gait phase sheets; the final manifest still requires the author's verdict.

New output paths must be absent for steps 2 and 3; preserve old candidates/logs
instead of overwriting a reviewed scene. Local ignored `_work` holds native blend
and NPZ checkpoints; `frames` holds raw native renders. Public review media and
hash receipts are committed. Regeneration requires the hash-pinned R142/R137/R60
source chain and R142 comparison frames in this checkout.

This round's textual receipts use canonical LF newlines before hashing and
committing. The shared cloth helper's Windows metadata is normalized only in
this new folder. Native blends/NPZ/media and all earlier receipts are untouched.

## Process lesson and reference

Identify real bone names and their parent/control chains before prescribing edits
(`Head` is case-sensitive). Measure the inherited world movement separately from
local animation. For a steadier rider, distribute small counter-rotation through
the spine while retaining the saddle-following pelvis; do not cancel motion with
mesh translation, alter fingers, detach wrists or solve a different arm grip.
Sample from the immutable source every time, transform the world correction axis
into each native bone's actual local frame, and reopen the saved complete action
before cloth and preview. Preserve the original motion outside the allowed joints.

The biomechanical reference is Eckardt and Witte's human rider study,
[Kinematic Analysis of the Rider According to Different Skill Levels in Sitting
Trot and Canter](https://www.sciencedirect.com/science/article/pii/S0737080615004943),
doi:10.1016/j.jevs.2015.07.022. It reports calmer trunk movement in experienced
canter riders. It supports the visual direction, not this rig's precise 75% setting
or joint weights. Those are local art choices for author review. No source motion
was synthesized from the paper, and this preserved local AI action is not claimed
as a human-authored mounted animation library or a universally proven workflow.

## Preserved diagnostic failures

The first read-only inspection used nonexistent lowercase `head`; it stopped
before sampling or saving. The actual skeleton uses `Head`. The first native
construction stopped before saving when a 5.1-degree diagnostic bound (assuming
the time-average was centered) encountered the asymmetric gait. The correction
uses the measured extrema midpoint; the same bound now passes, with no native
joint limit widened. Their logs and hashes are recorded in `diagnostics.json`.
Neither failed attempt modified a source, candidate checkpoint or game file.

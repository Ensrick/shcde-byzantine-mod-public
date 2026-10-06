# Connected Crusader Barding Neckline R4

State: **PROPOSED**. The current correction replaces R3's intersecting neck /
body-curtain join with a continuous garment and an actual open breast split.
No atlas export, installation, approved mounted gait or rider animation.

## Construction

The horse faces -Y, up +Z, left +X, in metres. The derived forepart retains the
upper R3 neck behind the hood. Its lower circumference is welded into a new
breast / shoulder / flank drape; these surfaces share 96 seam edges rather
than overlap. The neck circumference's duplicated construction column is also
welded. The former R3 neck, rectangular front curtain and front mail sheet are
hidden checkpoints with their original geometry, UVs and weights intact.

Below the upper breast, the front centre has 26 duplicated left/right boundary
pairs, separated by a proposed 12 mm resting gap. No edge, face or cloth spring
joins those lower lips. The narrow implied-mail hem has the same open parting;
it does not leave the old continuous lining across the opening. The collar and
upper shoulder/back are attachment regions; the lower flaps are unpinned.

Source rider, fingers, equipment sockets, saddle, blanket, stirrups, lance,
pennon, shield, rear barding and material recipes are preserved. A derived
strap copy fits around the new breast cloth; original R3 tack remains hidden
and unmodified. This does not qualify the complete tack/hand fitting.

Jerusalem retains the deep blue/white quartering and four flank emblems. The
Templar proof retains white cloth with deep native-red crosses. No Cataphract
armor, shader, texture or source mesh is imported.

## Sources

- R3 `mounted_barding_r3`, baseline commit
  `89f2ae083d5f694a5acf321122a04af9989039b2`. Its README records original
  Kenchoo/Naminoff/knight provenance and private-use licensing limitations.
- Cataphract `candidates/front_split_r15/README.md` and `build.py`, read for the
  real duplicated breast boundary and shared upper anchor. Construction
  reference, not a donor or evidence that this new garment is correct.
- Author's previously inspected white/red figurine `Downloads/s-l400.jpg`,
  costume-coverage reference only; no image pixels reused.
- Existing horse `horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend`
  supplies `Kenchoo_Proof_Gallop_Registered`. This is the existing locally
  registered Quaternius CC0 gait, not a new motion or an untouched-donor quality
  certification. The horse remains the private Kenchoo body with its licence
  restrictions; this round does not authorize distribution.

## Reproduce

Scripts take absolute private input/output paths as arguments. They do not
overwrite source scenes or game assets. Use headless Blender 5.2, factory
startup, two threads, `--python-exit-code 1`.

1. `inspect.py -- SOURCE INVENTORY.json`: read-only garment/action inventory.
2. `build.py -- R3_SOURCE FRESH_OUTPUT STYLE`: `STYLE` is `templar` or
   `jerusalem`; frozen R3 input hashes are checked. Settings are editable in
   settings.json. Current static results are `templar-d` and `jerusalem-d`.
3. `verify.py -- R3_SOURCE CANDIDATE REPORT.json`: fresh-open source retention,
   seam incidence, connectivity, actual evaluated contacts and slit rays.
4. `render.py -- CANDIDATE FRESH_RENDER_DIRECTORY`: eight Cycles proofs.
   Also run on the R3 source for matched before/after. Current review uses
   `render-e` and `before-templar-e`; older front cameras clipped hooves.
5. `gallop.py -- TEMPLAR_CANDIDATE HORSE_SOURCE FRESH_OUTPUT --surface-pins --clearance-study`:
   isolated native-cloth feasibility test. Latest clearance trial is `gallop-f`.
6. `audit_gallop.py -- SAVED_DIAGNOSTIC REPORT.json`: independent reopening of
   its frozen thick display, every frame of the complete cycle.
7. Python/Pillow: `compose.py PRIVATE_R4_ROOT DOWNLOADS_DIRECTORY`.

Author-facing renders use inherited sprite Cycles lights, materials and deep
team dye, Standard/None, exposure 0. Static proofs use 48 samples; the diagnostic
uses 24. The close collar, front, both true sides and rear are additional fit
views; the mounted quarters and diagnostic quarter use 30-degree elevation.
Compositor resizing is presentation only and reads actual image dimensions.

## Native Cloth Scope

The final diagnostic binds the attachment targets to actual moving horse skin
triangles, with barycentric position and a triangle-local surface offset. The
32-phase targets are baked **before** native simulation. The lower cloth remains
free; there is no post-simulation projection or fake flap oscillation.

The horse/forelegs are the enabled collision collection. Self collision is on;
external wind is off. Five 32-frame cycles run at 40 fps; the final complete
cycle is inspected. Native evaluated thick geometry is saved as a separate
fixed-topology shape-key display, and its live Cloth modifier is disabled.
Rendering that saved display does not rerun unpredictable physics.

This is explicitly horse/front-cloth-only: rider hidden, front mail hidden
pending flexible binding, rear curtain still rigid, tack inherited. It is not
the mounted animation bank, and exact loop closure is not approved. Distance
between phase31 and phase0 samples is ordinary adjacent-phase travel, not a
same-phase loop-seam error. Complete mounted support, reins, rider/cloth contact,
all gaits, facings and native-size sprites remain later review work.

## Actual Checks

The two reopened static variants retain all **45 original meshes** exactly in
coordinates, indices, UVs and weights. Original rig rest/pose/scale delta is 0.
The hidden bone-parented checkpoint world matrices round by at most
0.0001192 mm (one float32 ULP); this is recorded, not called exactly zero.

The replacement has **6,767 vertices**, one connected component and no edges
with more than two incident faces. All 96 neck/body seam edges have exactly two
incident faces. No seam across the 26 free-edge pairs; gap 12 mm. No unweighted
vertices. Four front sightline rays pass through the slit. Static evaluated
garment/horse contacts **0**, garment/new mail contacts **0**, in both styles.

This is not a full contact pass: the inherited separate hood/neck seam still
has 649 triangle pairs. The derived strap/front-cloth fit retains 707 pairs
(versus 916 with the hidden R3 strap). Tack and the separate hood connection
need further fitting; do not conceal these counts under a clearance claim.

The final F native study simulates 160 frames and independently reopens all
32 final-cycle frames. Fully pinned upper contacts remain **0**; the shared
collar midsurface follows its moving targets within **0.0001193 mm**. The
frozen display matches captured native first-shell coordinates within
**0.000007451 mm**. These attachment/fidelity checks do not certify appearance.

Lower free-cloth/horse contacts still range **0-88 pairs**, near the foreleg
below 1 m. All new garment topology is stable throughout; the front slit opens
independently, but shoulder cloth bunching, inherited tack/hood contacts and
that brief lower contact remain. Do not call this collision-free or promote it
to a production mounted loop. Final audit and native receipt are hashed in the
manifest. Four static sheets, a full-cycle phase sheet and two-view GIF were
opened/inspected; author review remains pending.

## Trial Lessons

- R3's visually overlapping neck/body surfaces were not a sewn garment. The
  replacement uses shared mesh incidence, plus distinct lower front boundaries.
- Trial A's elliptical rear hem cut into the barrel. B broadens only that
  rear-side transition and limits mail lining to the actual lower hem; static
  horse/mail contacts fell from 327/342 to 0/0 without altering the horse.
- C improves strap visibility but retains measured crossings; a per-vertex
  nearest-surface push is not a complete strap-surface fitting certificate.
- B accidentally used DQS on cloth while the horse uses linear skinning. D
  corrects it and transfers upper attachment weights from the actual surface,
  but contact audits still found pinned-upper crossings. Neither change alone
  solved the attachment motion; that result is retained, not described as a fix.
- E tests actual triangle-bound attachment targets before native cloth. This
  distinguishes a kinematic attachment problem from free-flap solver tuning.
  Its maximum crossing count fell from D's 298 to 33, with no fully pinned
  contacts in the reopened 32-frame cycle. All residual crossings were below
  1 m, with the moving foreleg rather than the upper neckline. The collar's
  midsurface stayed within 3.649 mm of its moving targets. Saved display versus
  captured first-shell coordinates differed by at most 0.000003726 mm.
- F tests increased native collision quality/clearance and slightly firmer
  bending, independently of the static construction. Its result must be read
  from the final saved-display audit, not inferred from those parameter values.
  Its collar target error falls to float-level rounding, but lower crossing
  pairs increase to 88 from E's 33. More solver clearance is not a monotonic
  cure. F is retained as the latest attachment diagnostic, not a full physics
  approval or evidence that the remaining free-flap contact is resolved.

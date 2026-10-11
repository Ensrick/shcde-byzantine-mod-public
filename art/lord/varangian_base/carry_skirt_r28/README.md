# Lord R28: tucked carry and moving skirt attachment

Author correction: “The leg moving makes the skirt clip with the midsection
belt parts, and the arms are holding the mace way out instead of tucked in.”

R27 is rejected for those defects. This round proposes a corrected equipped
walking model. Preserve earlier scoped body/action approvals; this candidate
still needs the author's review. Native scenes and failed probes remain in
C:/CodexArtBackups/lord-varangian/carry_skirt_r28.

## Cause and correction

The previous fit used an oversized elliptical torso guide and pushed the mace
forward. The new fit uses the actual chest and waist geometry, both original
palm grip channels together, and the original Quaternius arm skin. Native
dual-quaternion skinning is reproduced by the guide and calibrated against
Blender before fitting. Convex envelopes of the equipped chest/waist are only
fitting guides: actual saved-model surface checks and complete visual motion
review are separate gates.

Moving the whole arm assembly cleared the torso but exposed a shoulder gap.
That shortcut is rejected. The chosen arms_v9 fit keeps the original torso
mount and adds two clavicle hinge controls, allowing the shoulders to come
forward while the elbows bend near the sides. These controls have a sealed
case-specific 30-degree protraction envelope; this is a conservative authoring
bound, not a claim of certified anatomical limits. Existing R26 shoulder,
elbow and pronation bounds are not widened. Original arm geometry, UVs, weights,
rest matrices, human-authored closed-finger preset and neutral wrists remain.
No finger editing, limb stretching, arm scaling or wrist bending reaches the mace.

Old jacket sleeve caps followed the old body rig, whereas the restored arms
follow their own source-matched rig. The old caps are hidden with a named face
attribute and a post-deformation geometry-node filter. Source CC0 jacket caps
are rebound to the same original arm rig as the arms. The old torso, raw mesh,
weights, UVs and materials are preserved. New caps reuse the existing padded
team material and source UVs; no pixel masks or painted render repairs.

The armored skirt retained thigh influence up to its mounting band. Raising a
leg drove that band through the belt/waist padding. Its concealed upper band now
follows the same lumbar bone as the belt, seated below the chest and inside the
waist pad. Excessive lower-panel thigh rotation also lifted the hem unnaturally;
the final profile caps total thigh weight at 15%, transferring the balance to
the lumbar attachment. This is a first equipped carry fitting, not a universal
skirt rig. Check its actual visual movement before approving.

Raw skirt coordinates below 0.80 m, topology, front-opening topology, UVs and
material assignments are unchanged. The hidden upper radial/vertical fit and
skin weights are explicitly declared edits. Shared collider mesh data is made
single-user before edits, preserving hidden source collision clones.

## Reproduce headlessly

Use art/lord/animation_review/run_review.ps1 with a fresh absolute -Mode
output directory and unique -Tag for each Blender step. Do not overwrite trials.

1. Protected R27 input:
   C:/CodexArtBackups/lord-varangian/carry_waist_r27/candidate_v7/Lord_R27_Carry_Waist.blend,
   SHA256 953f1d25c9faa6f2d8ac28a27b715d6ecf61f523de43147990416539aff729ee.
2. clavicle_fit.py, wrapping build.py: coupled carry fitting with source
   clavicle controls and unchanged arm mount. Do not run standalone build.py
   as the final recipe: its translated mount is a preserved rejected probe.
   SEED_FINAL.json is the numerical seed, not an approval. The frozen chosen
   fit/profile is in arms_v9/candidate.json.
3. skirt.py: selected radial scale 0.70, transition 0.80–0.87 m, upper vertical
   scale 0.55, lumbar blend 0.66–0.73 m. This produces fitted_v10.
4. finish.py: declares and hides obsolete old-rig sleeve caps (fitted_v11).
5. refine.py: original source sleeve caps and 15% thigh-follow cap; chosen
   native candidate fitted_v12/Lord_R28_Carry_Skirt.blend.
6. audit.py: reopen chosen native; 241 half-frame source/grip/clavicle checks,
   121 frame surface checks, protected source comparison and deliberate unsafe
   clavicle-edit rejection tests. It compares the new clavicle envelope with the
   independently frozen arms_v9/candidate.json, not a newly initialized guard.
   recheck_guards.py checks the subsequently added native rotation locks/Euler
   order seals over 241 phases and rejects deliberate unlock/order edits.
7. render.py: four static views and complete quarter/side walks, original
   60 Hz body timing sampled at 30 fps. Native 240–358, repeated endpoint omitted.
8. package.py: actual PNGs, verified two-second/60-frame GIFs and all-frame
   sheets in C:/Users/danjo/Downloads/Lord_Carry_Skirt_R28.
9. freeze.py: exact native/check/media/recipe hashes and row-owned commit spec.

Dependencies: Blender 4.4; repository R26 calibration/FK/guard and rendering
helpers. Quaternius Male_Peasant.gltf and UAL2 Idle_Shield_Loop closed-hand
preset are CC0, already frozen in R26's source receipt. Inherited armor licenses
and attribution are unchanged. Original source actions and body rig are retained.

## Failed probes and implemented lessons

diagnosis_v1 reproduces R27 maxima: 543 skirt/belt, 178 skirt/waist, 135
skirt/chest intersecting triangle pairs over the walk. Counts are surface pairs,
not visible pixels or penetration depths. Skirt probes 1–3 still clip or narrow
visible panels; raising the inset transition preserves the visible panel width.
Full thigh-following remained visually wrong despite zero waist contacts.

Arms probes 1–6 expose forearm contacts or inaccurate clearance guides. Sparse
linear skinning does not model native Preserve Volume. Scalar DQ is accurate
but too slow. Dense vectorized DQ calibration and actual-geometry convex guides
address those two measured problems. Translated-root probes 7–8 pass contact
counts but disconnect the shoulder garment; partial review_v2 is rejected.
fitted_v9 belongs to that rejected translated-root chain, not the selected model.
The chosen arms_v9 instead articulates source clavicles at the original mount.

A stable grip or zero triangle crossings does not certify a complete model.
Inspect shoulder continuity, hands, armor edges and skirt through all phases
from multiple fixed cameras. Retain negative evidence and make one visible
correction at a time. New guards seal actual native controls against frozen
authority and are tested with deliberate unsafe edits; they do not establish
universal biomechanical correctness.

## Review boundary

PROPOSED equipped carry/walk correction. Original full-body walk is unchanged;
the new upper-body carry follows the moving torso. Old cape replays are retained
and hidden because they were solved for a rejected arm pose. A fresh equipped
cape bake follows accepted model fitting; no cloth fix is claimed here.
Other actions, continuous-time garment containment, sprite export, installation
and live acceptance remain open. No game or desktop control was used.

The lower-skirt/pants diagnostic still records surface crossings (maximum 255
triangle pairs in the chosen walk). This is disclosed, not counted as a pass:
the current correction targets the waistband and carry, not a complete armored
skirt/body collision solution. Native previews must determine visible effects;
no blanket claim that all armor or layered garments are collision-free.

# R152: upright lance and two-point body sling

**Source preview only. Author review and garment clearance remain OPEN. No game
installation, sprite export or active-bank change.**

The author accepted the shown R151 carry with “Good”, then requested a rifle-style
strap around the body with two shaft attachments and a more upright lance.
`R151_LIMITED_APPROVAL.json` freezes that limited approval and its exact media.

The current C candidates use `build_clean.py` / `body_sling_clean.py`, retaining
the protected R147 actors and the rigid lance guide from R152A. Horse forward is
-Y, anatomical right is -X. The lower reference `[-0.325, 0.36, 1.20]` stays fixed
in the measured saddle frame beside the horse's right flank/tack. It is not a
certified exact skin-contact constraint. The full canonical lance remains
2.76 m long, with about 18 degrees rest tilt instead of R151's 34 degrees.
Upper/lower shaft cuffs are at 2.17 m and 1.50 m world height: body-height
attachment points, not a strap extending to the lance tip.

The brown leather sling goes over the right shoulder, diagonally across the
chest, around the left side/back and to the lower cuff. It is a new material;
original actor, horse, fist, bow, shield, cloak and clip data remain protected.
This is keyed surface fitting, not cloth physics. Each half-frame fit is saved
on absolute keys driven by the original source clock, including its loop wrap.

## Implemented fitting and limits

The visible outfit's `display_index` maps vertices to the original
`Warrior_Outfit` skin groups. That supplies torso and shoulder labels from real
source anatomy. The displayed actors are captured absolute-key meshes; the
static source skeleton must not be posed to fit equipment.

C builds a coherent 25 mm wide, 3 mm thick ribbon from the fitted centerline.
It subdivides the path into 645 sections and constructs the cross-section from
its tangent and exterior surface normal. Collapsed tangents search neighboring
path points and reject if no finite frame exists. Free attachment spans stay
connected to their cuffs; only the body portion follows the garment envelope.
The original shoulder/arm/fist are never moved to hide strap contact.

The earlier A/B corner-by-corner fitting produced visible folded slivers at the
shoulder. Native close images exposed this after numerical-only probes failed
to give complete clearance. Those candidates and failure receipts are retained;
B is not the current proposal. Extra envelopes, arbitrary vertex pushes and
lowering the route also moved contacts elsewhere. One coherent-band experiment
had invalid tangents and was rejected. Do not repeat those as proven methods.

C is visibly cleaner, but strict original-geometry contact checks still report
some garment/arm/cape contacts. They are not waived or called a pass. Exact
saved-source results are in `saved_audit_clean.json`; a completed audit process
is not clearance acceptance. This remains a preview, with further contact
cleanup and author review required before promotion or installation.

## Reproduce

Use only headless Blender through `../rested_carry_r149/run_local.ps1`, with a
fresh `-Tag`, and wait for actual exit before dependent steps. The runner hides
the process and uses two CPU threads. Saved-source scripts refuse existing
outputs, protecting earlier candidates and failure evidence.

1. `build_clean.py` creates two C candidates from the protected A guide bank
   and writes `fitting_manifest_clean.json` (600-second runner budget).
2. `validate_forward_clean.py` / `validate_rear_clean.py` independently reopen
   original/candidate scenes, assert original mesh/host/material/texture/action
   preservation and nine evaluated actor poses, then check 481 native quarter
   samples each. False strict-clearance results remain false.
3. `render_clean.py` / `compose_clean.py` make two native three-camera loops:
   60 decoded frames, four seconds each, with the whole horse and lance visible.
   Rendering a preview does not certify contact acceptance.
4. `render_proof_clean.py` / `compose_proof_clean.py` make closer torso views.
5. Inspect every decoded-frame sheet and close view; record actual observations
   in `SELF_REVIEW.json`. `finish_clean.py` merges exact audits, verifies media,
   and copies/hash-checks both C scenes into
   `C:/CodexArtBackups/border-rider/body_sling_r152`.

The camera target/orthographic scale are 1.83 m / 4.4 m to fit the tip and whole
horse. Lighting matches R151's sprite preset. Close views use 32 samples and a
1.65 m scale. Composition adds only gray backing, labels and resizing; model
pixels are native Blender renders, with no AI painting.

Coverage is stationary forward and rear shooting only. Other aims/riding,
independent horse/upper clocks, variants/facings, layer composition, exports,
assignments, installation and author in-game QA remain OPEN. Numerical source
checks and local visual review do not constitute the author's approval.

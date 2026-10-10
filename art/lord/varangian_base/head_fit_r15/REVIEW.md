# Lord R15 head and covered-undercoat fitting

Status: PROPOSED for author review. No sprites, game writes or new animation work.

The author rejected the exposed fit in the head close-up: underarmor, ear and
forehead protrusions. The source close-up remains in Downloads as
Lord_Head_Helmet_Closeup_2026-10-09.png. The R13 cloak approval is preserved;
it was not approval of every small fitting detail visible in this close-up.

Protected source: C:/CodexArtBackups/lord-varangian/idle_cloak_r13/sewn_v2/
Lord_Rest_Idle_Soft_R13.blend, SHA256
68d0168cf961e3589bb89bfb4911657a09ef0040ee08aa9165a61ab851e9bbd4.
Use frame 660 for the matching review. All original source files remain intact.

## Current candidate

C:/CodexArtBackups/lord-varangian/head_fit_r15/v4/Lord_Head_Fit_R15.blend.
Front/side PNGs are copied to Downloads/Lord_Head_Fit_R15.

- Exclude 58 actual ear vertices with an additional reversible Mask, before
  skinning. Raw head geometry, UVs and original deform weights remain intact.
- Move all eight helmet components together: four degrees forward, 3mm forward
  and 1mm down; 9% extra radial clearance, without changing crown height.
- Fit only the rear skirt and band vertices around the evaluated head. The
  front mask, crown, materials and ornament remain as in the preceding fit.
- Hide the redundant Quaternius central undercoat and donor padding beneath
  the cuirass using separate masks. Keep visible collar/shoulder padding.
  These are stable bind-mesh selections; no per-frame Boolean or sprite paint.

Actual review found V1 and V2 still exposed the rear head. V3's 6mm vertex
margin reduced but did not eliminate that side protrusion. V4 increases the
rear fitting margin to 14mm; the complete front/side stills were opened and
self-reviewed. A vertex margin alone is not a triangle-contact certificate.
The user must review the resulting shape; no approval is inferred from silence.

The cloak has inherited ragged folds/edges in this source and is unchanged.
Death-cloak simulation remains stopped at the author's request. Do not restart
it as part of this head-fitting scope. Refit affected colliders and check all
motions before this proposed model becomes any sprite-export source.

## Reproduce

Use Blender 4.4, headless, two CPU threads, and the scoped
art/lord/animation_review/run_review.ps1 launcher. Paths are intentionally the
current local backup workspace; port them together if restoring elsewhere.

1. Run head_fit_r15/identify_v2.py on the protected R13 scene. It writes
   C:/CodexArtBackups/lord-varangian/head_fit_r15/anatomy.json and a false-colour
   inspection PNG. The hidden anatomy probe disables MASK and NODES modifiers
   only long enough to resolve original vertex indices, then restores them.
   It never saves its false-colour materials into a model.
2. Run head_fit_r15/fit_v2.py on the protected R13 scene, mode build.
3. Run head_fit_r15/fit_rear_v4.py on the v2/Lord_Head_Fit_R15.blend, mode rear_fit.
   It saves v4 before adding the red preview tint or changing render lights.
4. Run head_fit_r15/audit_v3.py on v4, mode audit. Its JSON records checks and
   contact counts separately from visual acceptance. Do not infer all-action
   validity from the three sampled idle frames (660, 750, 840).

Earlier failed probe/audit scripts and logs remain preserved: the first anatomy
probe overlooked a topology-changing NODES modifier; the first audit attempted
to serialize an fcurve generator; the second broad audit was stopped when its
object_hierarchy lookup mismatch was noticed. The bounded third audit hashes
raw mesh/UV/shape-key arrays and original weights rather than expanding every
cape shape key into a large JSON comparison. It keeps actual source/candidate
surface counts. Check its final receipt, not merely the launch exit status.

## Recorded check coverage

The reopened audit preserves all 182 original actions and the original materials,
images, rig, UVs, topology and deform weights. Only rear helmet/band raw coordinates
change; the ear and clothing exclusions are additional masks. At all three idle
samples, frontplate, mustache and brim intersections are zero. The lower/rear guard
still has 46 upper-head triangle pairs; garment/cuirass pairs reduce from 595/215
to 430/126. The front/side previews clear the reported exposed protrusions, but
these remaining intersections are explicitly unresolved rather than certified
invisible through every action. Full-motion clearance and author review remain open.

## Later author verdict (2026-10-10)

The author said 'Excellent!' after the R15 front/side close-ups and requested
a cloak remake next. Head/helmet fitting is now 3D-APPROVED within that shown
scope; see APPROVED_REVIEW.json. Full-motion clearance remains unapproved.

# Vanguard javelin review R73 — 2026-10-03

**Author review pending. Offline draft; no sprite export or installation.**

This shows the existing complete javelin throw with the current R69 outfit,
including preparation, release and recovery. The two animated views contain all
32 phases at the existing game cadence: three updates per phase at 40 Hz (2.4 s).
The GIF alternates 70/80 ms because GIF timing has 10 ms precision.

## Sources and protected details

- Current appearance: `art/reference_workflow/cases/vanguard-passing-cut-r69/candidate_v2.blend`.
- Motion: `art/vanguard/Vanguard_Actions.blend`, reconstructed with the existing
  look-2 `gear/idles.install_guard` and `gear/kits.throw_action` recipe. The
  historical whole-body donor is Quaternius UAL2 `OverhandThrow` (CC0), with prior
  local ready/recovery and aiming adaptations. This is **not** the untouched UAL
  clip and is not independent evidence that those adaptations are correct.
- The exact local input hashes and all 32 body phases are frozen in
  `throw_source.json` and `manifest.json`. Both input files remain unchanged.
- All 79 current mesh/UV/weight/material-assignment signatures, 85 material-node
  signatures and the original guarded 70-bone bind are preserved. All 40 current
  finger poses are constant: the previous recipe's finger opening was omitted.
- A separate original motion-reference rig drives this review. The existing
  guarded rig is preserved, not reconfigured. The existing split forearm weights
  follow the old full-forearm deformation through a named helper on the review
  rig. This is **not** completed migration into the current native arm controls.
  An exporter must select the explicit review rig/action; blindly using the old
  `Shared_Humanoid_CC0_Rig` would select the wrong rig.

## Equipment correction and checks

The initial equipped review found spare-javelin intersections with the helmet,
and one foot intersection at phase 28. A common local Y rotation of -15 degrees
about each spare's unchanged mount origin removes the sampled intersections.
Only those two object orientations changed. The shield, throwing socket, body
motion, original hands and mesh geometry were preserved. See `spare_mount_fit.json`.

Fresh saved-file verification covers all 32 evaluated body poses and the throwing
javelin's palm position/shaft axis through phase 19. Phase 20 hides the held
javelin according to the existing carrier convention; the game-owned flying
projectile is not displayed here. `surface_checks.json` reports **zero** overlaps
at all 32 phases between the shield/visible javelins and seven named nonempty
boot, pants, torso/lining, helmet and scabbard meshes. Intentional hand/forearm
contacts, containment and continuous collisions are outside that check.

`appearance_preservation.json` independently compares the saved candidate to a
freshly loaded outfit source. Source files and the unfitted checkpoint are hashed
and unchanged. These checks do not certify anatomical limits or artistic quality.

## Visual review coverage and remaining work

- Every decoded phase inspected in quarter and throwing-arm-side sheets.
- Front, shield-side and rear checked at phases 1, 12, 19, 20, 24, 28 and 32.
- Production Cycles materials and `hoplite-b` lights; CPU, two threads, 12 samples.
- The spare-javelin/helmet fitting is now clear in these views.
- **Release needs review:** the held javelin disappears while the right hand is
  still near the head, before the arm's forward/downward follow-through. The
  older aim adaptation holds the shaft along the target direction from phases
  12–20. Reassess that action against the untouched donor before changing motion.
  Do not simply move the hiding frame without synchronizing actual projectile
  release in the carrier.
- The shield rises considerably in the windup. Its artistic suitability is
  pending author review, along with overall timing and recovery.
- Recovery regenerates the held prop at the loop boundary for this isolated
  preview. Ammo/refill transitions and deployment are separate runtime work.
- Hoplite digging and Vanguard digging transfer remain on hold for the Hoplite
  owner's corrections. This review changes neither unit's digging or victory.

The current local scene is `vanguard_javelin_review_r73_fitted.blend` (large Blender
files are ignored by Git). `vanguard_javelin_review_r73.blend`, `frames/` and the
`*_unfitted.gif` are diagnostic checkpoints, **not** the final reviewed candidate.
Use `frames_fitted/`, `vanguard_javelin_quarter.gif` and
`vanguard_javelin_throw_side.gif` for this review.

## Author rejection and replacement scope

R73 was rejected: the thrown javelin clips the shield. Do not export or install
this action. Its surface checker checked equipment against body meshes but
omitted weapon against shield; this is a coverage failure, not collision proof.
The separate R74 case adds a backward step and backswing, preserves original
fingers, aims the shaft along the trajectory, and explicitly samples held
javelin against shield and spare javelins at integer and midpoint poses.

## Reproduce locally, headlessly

Use `../victory_dig_r70/run.ps1`, which launches hidden Blender with two CPU threads.
Run `capture.py` on the original motion scene, `build.py` on the current R69 outfit,
then `fit_spares.py` on the saved unfitted scene. The scripts assert frozen inputs.
Run `review.py` on the fitted scene with `quarter` and `throw_side`; use arguments
`proof 1 12 19 20 24 28 32` for the other fixed views. Run `contacts.py` and
`preservation.py` on the fitted scene. Run `compose.py quarter throw_side` and
`compose_proofs.py` with the bundled Python/Pillow. GIF assembly independently
checks all decoded pixels and the complete 2,400 ms timing.

For a new input or appearance revision, create a new case/output directory:
existing PNGs are reused, so do not mix frames from different frozen scenes.

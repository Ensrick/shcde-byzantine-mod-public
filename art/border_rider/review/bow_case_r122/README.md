# R122 Border Rider horse-mounted bow case

State: **PROPOSED**, equipment review only; no sprites exported or installed.
The author's 2026-10-07 direction is to case the bow on every spear-out
animation, reuse the Mameluk case and its mount-relative orientation, and
stop attaching the carried bow to the moving rider. Baseline: aa8790ed.

## What changed

The Mameluke R40 curved grain-leather case, rolled lip and braced string
are copied from the frozen donor, with the existing real cavalry bow.
Its broad plane lies flat to the left flank, exposed limb aft, 35 degrees
above horizontal. Original case geometry/materials and bow UV/materials
remain intact. Its donor grip height stays 1.38 m and lateral offset
0.475 m; the current moving round shield requires 0.125 m aft clearance.
This was the nearest zero-crossing sampled fit on a 25-mm search grid,
then checked over every integer review frame. Saddle suspension replaces
the donor's rider-sash suspension. No body part is moved to fit the case.

The attachment is transported by the **actual original horse Torso2 bone**,
never rider pelvis/spine/hand. Recorded native frame times are resolved from
each cape receipt's baked source. The entire captured horse surface is
compared to that source at every phase before equipment is added; a phase
mismatch aborts. The new cased bow's local assembly stays rigid. Existing
visible rider-carried bow and string copies are hidden, including keyed
visibility. Drawing/shooting, relaxed bow-in-hand idle, gallop and attentive
bow-in-hand stance retain their current models and actions.

Seven current spear-out actions get separate new scenes: low R117,
downward R118, approved medium R120, proposed high R121, lance salute R112,
ordinary fall R114, arrow fall R115. Their original complete body, horse,
shield, blood/arrows and cached cloak geometry are unchanged. Each was
reopened and compared through the full native cycle. Historical prototypes
are preserved; obsolete code-built R40 is not a frozen export input and
still needs the attack-pair routing decision. Do not render it with its old
hand-carried bow if it is retained: apply this equipment rule first.

During the death actions the case releases as the horse collapses and falls
as one rigid assembly. Native Bullet uses copied animated horse/body
colliders and a floor; only the new mount transforms are baked. This avoids
burying the bow in the ground while preserving the approved fall motion.
Transient surface crossings during collapse are recorded rather than called
clear. The final corpse/grounded case is checked separately.

## Reproduce (headless only)

1. Read inputs.json and verify all source hashes. Preserve original scenes.
2. Supply the private Mameluke R40 donor scene to bow_case_r122.py through
   the existing art/varangian/gear/run_blender.ps1 wrapper, ScriptArgs:
   <donor.blend>[,<action ID>...]. Without IDs it builds all seven actions.
   Donor SHA is frozen in the script. Its recipe/manifest is in the sibling
   shcde-mameluke-design checkout, art/mameluke/design_r40/; the main
   art/mameluke/ACTIVE_DESIGN_BRANCH.md identifies it.
3. Run drop_bow_case_r122.py with death_r114 and arrow_death_r115 separately.
4. Run check_bow_case_r122.py. It reads the actual current receipts and
   checks evaluated native triangles through every complete action.
5. Run render_bow_case_r122.py <ID>,full for the full 30-fps high review,
   and <ID> for start/mid/final boards of the other equipment actions.
   For the complete ordinary fall use death_r114,full,lite (CPU4 samples,
   384 px, one flank view); arrow_death_r115,lite renders three full-unit
   boards at640 px. A stalled owned GPU fall render was stopped; the
   smaller CPU review completed. Both use the production lights/materials.
6. Run compose_bow_case_r122.py using bundled Python/Pillow/imageio-ffmpeg.
   It hashes all input pixels, makes native multi-angle media and decodes
   the full MP4. No repainting or interpolated pose frames.
7. Run compact_reports_r122.py to keep raw contact samples in ignored
   _work while committing their hash and contact summary.

Outputs are immutable: the builder refuses existing final candidate files.
Use a fresh output folder or rename only this round's owned output to a
versioned backup before reproducing. Never remove another session's files.
The .blend files remain in ignored _work, including the private commercial
bow; only source recipes, receipts and rendered images are committed. The
bow's licence/provenance remains in art/shared_gear/recurve_bow/README.md
and CREDITS.md. No new third-party asset is downloaded in this round.

## Review and limits

Review the left flank and rear-left over the full high cycle, then each
other action's equipment board, especially the final falls. The full
30-fps MP4 repeats three times; the cycle sheets span the entire action.
This is equipment fitting, not a new animation-quality approval. R120's
motion approval stands; R121 high motion and R122 equipment await the
user's verdict. Existing cape/armor residuals are unchanged. Native attack
pair/height routing, final eight-facing export, tint/layers/shadows and
installation remain pending.

## Measured result

657 complete saved-frame comparisons preserve all original visible motion/cloth
geometry. Four thrusts and the salute have zero new bow/case/string surface
crossings. Both final death frames are clear, with whole assembly floor minimum
0.484 mm through the native drop. Death-collapse contacts are transient and
remain visible in the raw proof; do not claim a fully clear continuous fall.
The high cycle and ordinary fall videos decode completely, with native phase
sheets inspected over entry, action, recovery and final settle. No game launch.

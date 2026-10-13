# R38: arm fitting and cape drape correction

Author report: “Too stiff now, I'm seeing a lot of clipping around the arms on the scale”.
R37 is a failed author review, not an accepted cloak. Original R34 and all
previous native scenes, samples, rendered reviews and failure receipts remain intact.

## Current work boundaries

The actor authority is the approved R34 gold/purple model and its unchanged
carry walk. Only four identified supporting-cloth coordinate subsets were
adjusted for arm fitting. The cloak is a separate garment experiment. No
rig, fist, action, metal armor, skirt, waist, original material, runtime,
sprite, game-install or desktop change is authorized by this correction.

The selected arm fit is
`C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend`,
SHA256 `33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04`.
See [the arm result](arm_fit/ARM_RESULT.json) and
[independent full captured-static audit](full_static_audit/RESULTS.json).
Complete moving visual review and author acceptance remain separate gates.

## Arm-fit method and regression prevention

1. Compare original equipped surfaces at the same phases before assigning blame
   to a new garment. These arm stains were inherited unchanged from R34.
2. Identify actual visible overlays and their original mesh vertices. A raw
   intersection count between overlapping armor pieces is not itself a defect.
3. Measure each selected vertex's native deformation response. Compute a small
   source-coordinate fit beneath the local metal surface; never shrink the whole
   arm, bend joints, repaint the image or compound changes on a previous trial.
4. Keep cloth in a genuine open elbow connection. The metal behind that opening
   must not be treated as a foreground clipping target. A broader plane fit was
   rejected because it would hide that necessary coverage.
5. Verify the four exact prescriptions, their complements, original source
   displacement caps, joint-sector coverage and selected native metal witnesses.
   Compare all other visible geometry and all rigs across integer and half phases.
6. Compare the full captured original static schemas, admitting only these four
   exact coordinate exceptions. Restoration for comparison occurs in disposable
   audit memory only; no new source capture or source save.
7. Inspect complete fixed-camera motion. Numerical witnesses and limited stills
   are supporting evidence, not an author's acceptance of the full model.

## Cape experiments and what they establish

The old fitted R37 cloth has a nonplanar rest metric. A lower bending-damping
probe did not visibly correct it. Flattening that old mesh also produced
unacceptable strain and slivers; those cases remain rejected.

The new V5 garment has an actual planar textile rest, independent loose initial
placement, exact eight original fastenings, and recorded zero static crossings
against the equipped Arm V2 surfaces. Its full 601-step native walk was saved
without filtering, projection or invented cycle closure. Three rendered
diagnostics show larger folds but an unsatisfactory front strip and gathered
side edges. This is a retained failed visual trial, not a corrected cloak.

A separate mass-only native trial retains the same pattern, exact actor, clock,
wind, damping and fastenings. Its full 601-step run and three guarded stills are
retained, but the stiff sheet, cupped top and front strip remain visually
unsatisfactory. It is rejected as the final cape correction. Mass is a Blender
solver parameter, not a calibrated literal garment weight. Force calculations
must include Blender's time and effector scaling: an early raw wind/gravity
comparison omitted that scaling and was corrected before the trial. Do not
repeat it as a proven physical cause.

The subsequent `fold002_v1` candidate changes only angular damping from 0.02 to
0.002 while keeping that heavier mass, steady headwind and planar rest. It records
481 genuine samples and selects the actual 360–480 cycle. Its measured endpoint
gap is 11.140 mm maximum / 1.706 mm RMS, within the existing 12/4 mm selection
limits; the endpoints were not replaced or filtered and are not identical.
All121 integer saved walk poses have zero measured crossings against39 nonempty
physical surfaces (4,719 observations). Two intentionally empty donor IDs are
explicitly not contact surfaces. Five sampled saved phases also have zero
measured self-triangle crossings; this does not clear every self/subframe contact.
The three stills have less top cupping, but the front strip and waist folds
remain for complete-motion review. This is a proposed review candidate, not a
naturalness, all-action, export or author-acceptance certificate.

See [mass mechanics and corrected units](cape_diagnosis/pattern_native_force/MECHANICS.md),
[the actual common-clock follow-up](cape_diagnosis/fold_trial/RESULTS_EARLY.md),
[saved full-integer contact scope](fold002_audit/full121/README.md), and
[immutable recipe review](fold_recipe_review/POST_COMPLETION_SUPPLEMENT.json).

## New failures caught and hardened

- A new source-loop assertion demanded bit-identical endpoint rig matrices even
  though the approved R34 has the same tiny discrepancy. Both sources reproduced
  that false positive. A distinct V2 restored the already-established visible
  surface threshold; original failures and the 1 mm rejection fixture remain.
- Two broad audits spent their outer caps loading the scene. Their partial
  receipts remain incomplete. New observers budget loading separately from work
  and write actual per-target/per-frame observations immediately. The full observer
  also traversed the same animation three times. Its genuine completed actor121,
  replay241 and27 contact results were preserved before stopping only its owned
  process. A fresh single-pass observer reused each phase's world arrays for
  actual actor checks and contact measurement, referencing the already-completed
  replay proof instead of redoing it; its full121 pass completed in193seconds.
- Original donor feet and torso IDs evaluate to empty meshes. They stay in actor
  preservation checks and are explicitly not physical contact samples. Empty
  selections never count as a zero-crossing certificate.
- Mass4 produced four shell/rim pairs at one local edge fold. Its neighboring
  parent faces share a vertex; this is a local thickness/curvature artifact, not
  evidence of four remote cloth folds. Actual world points and the original
  stricter triangle interpretation remain recorded. The tested Fold002 phases
  do not reproduce it; untested phases are not thereby cleared.
- The initial mass runner omitted three baseline fit-evidence guards. Those
  receipts matched their original hashes during and after the job, but they were
  not retrospectively inserted into its dispatch freeze. `mass_recipe_guard.py`
  now reconstructs the exact permitted recipe change and inherits every baseline
  proof dependency. The fold dispatch uses it; independent corruption fixtures
  reject altered gravity, timing, headwind, damping and evidence.
- One unchanged helper was copied with changed line endings during media setup.
  Its checksum refused the copy before rendering. Exact bytes were copied before
  the new recipe freeze; previous frozen helpers remain unchanged.
- A motion fork inherited diagnostic-only intent fields and refused after60
  valid side frames. A separately frozen corrected bank adopted those exact
  PNG bytes only after full per-image/header/source/frame checks, retaining the
  original contradictory metadata and refusal. An8-versus16 still-sample label
  was then refused before any new pixels. Walk and still render plans must each
  specify frames, dimensions, FPS and samples explicitly before a long job;
  toggling a diagnostic boolean is insufficient. Source scenes never changed.

The final saved Fold002 candidate also passes an independent full captured
original-state audit: both original R34 typed digests match after the verified
four coordinate exceptions and validated four additive cape IDs are accounted
for. Its exact scope is in
`D:/CodexArtWork/Lord_Cape_Arms_R38/fold_static_audit/saved_v1/STATIC_AUDIT.json`.
These schemas do not represent every possible Blender property.

The capeless arm review is available at
`D:/CodexArtWork/Lord_Cape_Arms_R38/arm_media/all_angles_carry_walk.mp4`:
three complete 60-frame views at original 30 fps, 839,723 bytes. All 180 decoded
frames were inspected by the media reviewer. A dark rear shoulder slot was
then compared against R34: all 714 rays through its core hit identical surfaces
and world points. It is inherited shadow/armor opening, not newly missing arm
geometry. Outside that region, 28 rays change at the deliberately trimmed cloth
silhouette; the whole projection must not be called unchanged.

## Required gates before any cloak promotion

- Actual saved replay, fixed oriented connectivity and original fastening targets.
- Protected actor motion and captured static state with declared exact exceptions.
- Actual garment shell against the equipped surfaces, plus explicit self-contact
  and temporal sampling limits. Initial placement clearance is not walking clearance.
- Complete unchanged-speed motion in several views, including neckline and arms.
- Natural weight, drape and smoothness judged from rendered pixels, not just an
  excursion statistic or a solver exit code.
- Actual loop reset measured without replacing either endpoint. A visible reset
  remains an export blocker even if a drape improvement is useful for review.
- Author verdict. Other action cloth, sprites, routing, installation and game
  acceptance remain open regardless of an isolated walk correction.

## Storage and reproduction

Frozen scenes and native samples live under
`C:/CodexArtBackups/lord-varangian/cape_arms_r38`; diagnostics and media live under
`D:/CodexArtWork/Lord_Cape_Arms_R38`. Downloads is not a scratch area.
No GIF or duplicated ZIP was produced. Native jobs use headless Blender 4.4,
two threads, private frozen inputs, owned PID logs and finite bounds. Retain
failed cases without rerunning into an already populated output directory.

Build recipes, freeze files and result receipts in this folder specify exact
inputs and hashes. Never overwrite a frozen recipe while its job or reviewer
uses it. Use a distinct derivation for a correction, recording the semantic
changes and rejecting source, binding or topology drift.

## Complete R38 review checkpoint

[The final review receipt](PROPOSED_REVIEW.json) binds the exact candidate,
proofs, videos and remaining limitations. Three-angle capeless arm motion is
complete; both side and rear-quarter cloaked motion are complete at unchanged
speed. The media reviewer inspected all180 arm frames and all120 cape frames;
root inspected all120 cape frames on chronological sheets and selected arm
views. No sprite repaint or game installation was performed.

The local support fabric now fits beneath the arm scales while keeping the
original rig, fists, walk, colors, weights and armor. The saved cape folds more
freely, but its raised front collar/wing and hard upper/waist folds remain
visible. This is useful progress for review, not a completed natural cape.
U-LORD-01 retains its previous status/approvals; U-LORD-03 remains open.

The next scoped correction is the upper collar/front wing and waist pattern,
not further actor/joint edits. Full self/subframe clearance, loop smoothness,
other-action cloth, sprites/export/install and author acceptance remain open.
## Author approval of shown walk (2026-10-13)

The author accepted this displayed R38 result: "Great! It looks good! What
remains to be done?" [The scoped approval record](AUTHOR_APPROVAL.json) preserves
the exact candidate/media and credits the current arm fit and equipped carry
walk in3D. Earlier pending-naturalness text describes the proposal before this
verdict; it does not keep the shown walk unapproved. Frozen observations remain.

Preserve the accepted walk checkpoint. Missing motions are calm walk, troop
greeting/talking and building inspection; right-diagonal body motion already
has approval. Current outfit/cape must still be checked and baked per action.
Native loop/transition/timing, eight-facing sprites/team colors/portrait/routing,
Lord selection/player-AI/save/load and full in-game acceptance remain open.

# Lord armed walk R19

2026-10-10 PROPOSED complete two-angle armed-walk review; author verdict pending. Author withdrew the apparent cloak objection:
"No actually, looking at an older image, this looks fine", then "Get started
on whatever's next." This retains the R18 idle cape for scoped visual review;
all Lord actions are not thereby approved. R18 original proposed receipt is
retained, with a separate scoped APPROVED_REVIEW.json. No game install exists.

Next action is armed walking with the requested steady front-to-back headwind.
Keep current model/helmet/collar/materials, original fists and complete approved
walk body; no new arm poses. New current appearance source: R18 candidate
8c0221ba856f0ce71d53eb33532099bb0debb223e0cff44fc4c4fa69ddcd7fc6.
Complete walk source: D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Walk.blend,
c41f0733dd575f0219eaa89114f5d6d015146a406b7b23c7e2ad84110737e18e,
original author-approved Varangian_Danish_Walk_R3,0-60 at30fps.

Read-only inventories show identical rest skeleton and joint constraint
name/type/mute/influence inventories. Current scene's archived action of the
same name differs from the actual dressed walk; append the real source action
with its exact slot instead of selecting by name. Independent whole-body pose,
arms and mace comparisons remain required. No new joint keys are authored, so
the old-Lord R16 pose-authoring profile is not applied or reset on this rig.

Preparation V1 unnecessarily evaluated old donor Cloth while reading body
geometry. Intentionally superseded before producing a candidate; exact source,
recipe, log and process receipt retained under prepared_v1. V2 disables only
old Cloth evaluation during donor comparison (in memory), and uses the accepted
R18 native drape rigidly transformed into the walking chest frame. It does not
reuse the older R16 static shoulder edge. Source files remain untouched.

V2 then repeated the complete action hash inventory in a generator for every
original action. That bookkeeping made the diagnostic unnecessarily slow;
intentionally superseded with source/log/process receipt retained. V3 caches
the after inventory once. Complete121 half-original-frame comparisons now
pass: bone matrices0, actual arm surfaces0, mace maximum5.677micrometres.
Actual prepared current model SHA87ed774d20cfe52ef141786a280fbec422a1da0825cadcaca537f8ba37c27608.
Both first-pose quarter/side production views inspected. These prove body
reuse/preparation only, not a completed moving cape.

Native walking recipe derives from frozen R18V4, using accepted R18 garment
geometry (including its improved shoulder) transformed by the complete chest
frame. Only original action copy's time coordinates are scaled2x to60Hz;
Cycles repeats it for warmup. Original30fps action remains intact. A separate
WIND collection affects new cloth only: strength600 (solver units, notm/s),
front-to-back +Y, noise0, flow0. Actual body/equipment collider copies retained.
Native0-360 frames include240 warmup then121 review samples240-360 (two seconds).
Raw simulation/replay and complete motion gates remain required; no unreported
loop closure or filtering is applied. Each new correction keeps raw failures.

## Acceptance matrix

- Current approved appearance preserved; no missing surfaces/materials/grip.
- Complete original walking bone motion, original fingers and grip retained.
- Entire cape is a continuous native simulation; no rigid shoulder patch.
- Moderate steady front-to-back headwind, no noise; facings rotate cameras.
- Saved replay agrees with raw native samples; loops/discontinuities reported.
- Actual arms, chest, collar, helmet/skirt contact coverage over full cycle.
- Complete multi-angle production-material motion reviewed, source hashes pinned.
- Author motion verdict pending. No sprites/export/installation/game/desktop.

Scope is the armed walk and its cloak only. Calm walk, greeting, inspection,
death and attack cloth updates remain separately open. Diagnostics are not a
substitute for natural drape or author's visual judgment.

## Native V1 failure and bounded V2 comparison

The first600-strength native solve is REJECTED at60 after a118.306mm/60Hz
step. Two exact-frame diagnostics confirm cape bunched/raced up behind the
shoulders; hem rose from260mm to573mm. This is an actual visual failure, not
a completed action. Editable setup, latest sample, original recipe/logs and
machine receipt remain under native_v1 and proof_v1 in the R19 archive.
No final saved native candidate was produced. Prior idle/body sources unchanged.

Hypothesis: the old narrower-sheet wind preset is too strong for the current
whole shoulder mantle. Not an independently established cause. V2 changes
only isolated field strength600 to30, preserves geometry/body/constraints,
and adds a raw checkpoint archive at30-frame boundaries so early failure
does not lose all intermediate geometry. No unreported damping, projections,
pin expansion, body edits or bypassed instability limit. It must complete
and be compared visually/contact-wise before claiming success. If the same
failure persists, re-inspect source spring/input/collider motion rather than
continuing arbitrary wind adjustments.

## Actual input diagnosis and V3

V2 also failed at30,127.72mm step; reduced wind is not a sufficient correction.
Saved native-input diagnosis shows pin target error<0.13micrometres and all
collider copies exactly match their actual source surfaces at eight times.
The source seed starts with97 leg,95 boot/glove-background and69 skirt
triangle contacts. Raw spring edges range21.6%-619% of their initial lengths
after30 frames. These observations explain why a wind-only adjustment was
unjustified; they do not establish that every later solver defect is solved.

Independent clock check also found7.89e-3 maximum bone-matrix discrepancy:
per-FCurve Cycles wraps different channels over their own key intervals.
V3 samples each original source curve at the same whole-action phase0-59.5,
two native ticks per original frame, repeats120 ticks, leaves the original
walk action intact and uses no new IK/joint/finger poses. Full saved checks
must prove all displayed poses match that declared source phase, including
wrap. Original source endpoint60 is not substituted for wrapped start0.

Body-clearance input trials are preserved. Vertex-ray fitting misses narrow
calf/boot crossings between vertices; a whole-height rear envelope requires
an excessive531mm displacement because the rear boot reachesY556mm. Face
normals on layered skirt plates are not a reliable whole-body escape guide;
that trial worsened skirt crossings and was rejected. An outward body-frame
correction on actual crossed input triangles clears the fitted first pose;
83 vertices needed up to318mm to pass the rear foot. This initial walking
fit differs from the approved standing drape, not an approved new static cape.
The earlier200mm trial bound was explicitly replaced by a400mm input limit
after measuring the actual rear boot, not by widening anatomy/motion limits.

The scalar outward allowance was spread to neighbors before the new bake,
retaining all37 neckline pins, giving515 affected starting vertices and
zero actual starting arm/body/leg/padding/belt/skirt triangle intersections.
It is an INPUT-ONLY fitting operation, not filtering/projection of raw physics
or displayed animation frames. No body, equipment, original actions, fingers
or material changes. Exact source549c6becb14adb07357e33aa9c24c58de96193bda822a2df0e3bd862624fa2f7
and its report/raw before-after arrays remain in fitted_seed_smoothed_v1.
Covered lower-helmet seam and future all-frame clearance remain open. V3 native
run retains the V2 force/settings for a bounded input/timing comparison.

## Selected V3 solve and saved playback

The complete native V3 run finished361 samples at60Hz, including240 warmup
ticks and121 displayed samples240-360. Steady front-to-back field strength30,
flow0, noise0. These are Blender solver units, not a measured wind velocity.
Original fitted source/action/armature/constraints/equipment remain intact.
The starting fit and shared action clock changed together; do not claim a
separate causal experiment established which was sufficient.

Native replay candidate reopened the fitted source at the end of the bake.
That reopen initially rebound its original0-60 action, which clamps at the
new240-360 timeline. The saved native cape was correct but the saved actor
clock was stale. `bind_saved_clock.py` explicitly appends and binds the exact
clock from Native_Setup without altering raw cloth positions. Action existence
is not evidence of active playback: inspect the actual action AND slot, then
compare evaluated whole-body matrices and surfaces at the displayed times.

Selected saved scene is external `replay_v1/Lord_Armed_Walk_R19_REVIEW.blend`,
SHA c4081bdd9ce03fe1bbb6f45e558018757c49a2e9b32d2ec6aa42849a6492be60.
Its reopened121-time audit proves bone-matrix error0, native cape replay error
14.91nanometres, and exact visible protected surface hashes at13 distributed
times.184 actions present in the prepared checkpoint retained (including
copied protected source actions; this is not184 distinct author-approved moves).
No new joint/finger poses or grip edits. The original walking source's cadence
and whole-action endpoint wrap are retained.

All121 sampled thick cape/actual body checks are clear for arms, torso,
legs/boots, padding, collar, belt and articulated skirt. The lower helmet has
up to46 covered seam triangle pairs;13 sampled nonadjacent self checks find
up to16 pairs. These are unresolved measured contacts, not a general clearance
pass. Native endpoint gap12.326mm maximum/1.899mm RMS, maximum60Hz step17.766mm.
No position closure, smoothing or projection applied. Show the exact motion
and disclose these limits before author judgment. All other action-specific
cloth checks and sprites/install remain open.

## Reproduce this walking review (headless)

Run from the repository root using the protected source files named above.
Each output folder must be new; do not overwrite a failed trial's evidence.
Use `art/lord/animation_review/run_review.ps1` with a unique `-Tag`, `-Scene`,
`-Script` and `-Mode` equal to a new external output folder.

1. `prepare_walk_v3.py` on the approved R18 scene -> prepared current-model walk.
2. `fit_walking_seed_smoothed.py` on that prepared scene -> body-clear initial
   cloth seed. Follow its exact frozen source path and bounded fit receipt.
3. `native_walk_v3.py` on the fitted seed -> complete raw0-360 solve/setup.
4. `bind_saved_clock.py` on the raw saved candidate -> explicit clock-bound
   replay. The script reads Native_Setup from the declared external archive.
5. `review_walk_v3.py` on that replay ->121-time reopened preservation/contact
   audit and61 PNGs each for quarter/side views,30fps,520x560. Its declared
   source phase is `(i%120)/2`; no endpoint60 substitution.
6. Bundled Python `package_review.py REVIEW_FOLDER` ->61-frame GIFs and four
   contact pages per view. Headless `encode_review.py` with `-Mode REVIEW_FOLDER`
   -> exact61-frame30fps H264 previews using Blender's encoder.
7. Inspect every contact page in both views and copy/hash via
   `finalize_review.py REVIEW_FOLDER`. Author verdict is separate from self-review.

The recipes intentionally pin this case's external source paths. Changing
paths/source scenes requires updating their hashes and redoing these gates;
they are not a generic solver for another character. No desktop/game launch.

Complete61-frame quarter and side GIF/H264 previews are in
`C:/Users/danjo/Downloads/Lord_Walk_R19`. All eight contact pages were inspected,
covering every rendered frame: continuous shoulder attachment, trailing hem,
complete body/weapon framing and consistent protected outfit/grip. Small upper
shoulder creases remain; the raw loop seam and measured covered helmet/self
contacts are retained for author judgment. This is still-sequence self-review,
not realtime playback certification or an author approval. Recipes, sources,
native/saved checks, media hashes and limits are in `PROPOSED_REVIEW.json`;
page hashes/coverage in `VISUAL_INSPECTION.json`. No sprite export or install.

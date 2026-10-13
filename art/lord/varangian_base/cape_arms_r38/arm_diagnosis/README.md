# Lord R38 arm clipping diagnosis

The author rejected R37: “Too stiff now, I'm seeing a lot of clipping around
the arms on the scale.” Root owns cape correction. This branch isolates the
equipped arm surfaces with the cape hidden only in disposable render memory.
No source scene, original rig, closed fists, body action or materials are changed
by the diagnosis. All source media/scratch remain on D, not in Downloads.

## Actual source findings

The selected nineteen R34 and R37 arm/torso surfaces have bit-identical world
vertices, native triangles, polygon IDs and material IDs at all121 integer walk
phases240–360. The purple cloth over decorated shoulder plates is therefore an
inherited fitting defect, not the R37 cape modification damaging the arms.

Six personally inspected production-material stills expose the entire chain.
The strongest view is `source_closeups_v1/right_side_240.png`: a broad purple
patch superposes the decorated shoulder and another intersects the upper scales
near the bent elbow. The rear shoulder connection has an older opening; it is
held by this narrow correction. Original scale/underlay/cuff surface overlaps
include deliberate clothing laps, so total contact counts do not identify which
visible regions are defective.

External evidence root:
`D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis`.

- `capture_r37_v1` and `capture_r34_v1`: actual saved121-frame surfaces and
  original anatomy/part names, with source hashes and native polygon IDs.
- `contacts_v1`: actual two-sided inclusive surface crossings over121 frames.
  These include endpoints/tangency, exclude coplanar/volume proof and do not
  certify clearance. Example shoulder/torso maxima:47 pairs left at240 and146
  right at285. Upper scale/torso maxima34 left and76 right at301.
- `visibility_v1`: actual first-hit visibility of support-cloth faces from six
  directions at six phases, with native IDs and persistent source IDs. Visibility
  alone does not classify cloth as clipping.
- `source_closeups_v1`: front, both quarters, both true sides and rear at240,
  original production PBR/light/tint, cape hidden only for diagnosis.
- `fit_proof_v1`: exact matching original R34 versus saved first fit at front240
  and right-side301. The first fit is visibly improved but rejected for residual
  shoulder/neckguard and upper-scale stains.

## Correcting the failed first fit

The first fit preserved all37 other visible surfaces and four full rig poses at
121 integer plus120 half-frame phases. Actual metal-plus-cloth shoulder/elbow
ring patterns have no lost sectors across those241 phases. This proves bounded
preservation and sampled sector continuity, not a visually complete fit.

The next proposal identified remaining visible support vertices with nearby
actual metal behind them. Two broad versions were refused before editing:
`local_plan_v2` lacked a radial response for newly exposed vertices and exceeded
the15mm elbow cap; `local_plan_v3` still required18–27mm changes for lower-sleeve
backing witnesses. Such a nearby metal hit can belong to the other side of a
deliberately open bent-elbow joint. Forcing the support under that surface could
destroy the connection. Those refused plans and inputs are retained.

Root classified the narrow target as cloth superposed over the decorated
neckguard/shoulder/upper scales. Visible cloth in a real joint opening is valid.
The refined `local_plan_v4` excludes lower-scale backing witnesses and keeps the
rear connection. It projects original-source coordinates against actual saved
metal witness planes. `response_v1` measures the native fixed-pose deformation
Jacobian on only those cloth vertices; a separate2.908mm validation offset agrees
within0.819micrometre. Original coordinates are restored exactly before exit;
neither probing nor planning saves a model.

This is a local support-cloth fitting method, not a universal anatomy or
animation solver. New saved native queries and matching pixels must validate
the proposed fit, its complementary coordinates and the full action.

## Reproduce

Run scripts headlessly with Blender4.4, two threads and `--python-exit-code1`.
`capture.py` takes `-- r34` or `-- r37`, requires the exact native hash and writes
a fresh named external bank. The other diagnosis scripts name their immutable
input receipts explicitly and refuse an existing output. No builder is imported
for discovery, no cape solve occurs, and no original source is saved.

The saved fit recipes and their pre-dispatch freezes are in the sibling
`arm_fit` folder. All author acceptance, complete Lord actions, cape fitting,
sprite export and in-game delivery remain separate.

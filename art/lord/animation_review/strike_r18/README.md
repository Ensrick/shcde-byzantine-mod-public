# Lord attack R18 — separate animation candidate

**Current result:** a complete 108-frame attack/recovery scene is saved under
`D:/CodexArtBackups/lord-attack-r18/complete_diagonal/`. Read
[SAVED_REVIEW.md](SAVED_REVIEW.md) for the selected pipeline, preservation evidence,
865 passing core motion samples and explicit limitations. The two rear-waist
contact triangles keep the aggregate outfit audit failed; author approval and
game export are pending. Earlier probes below are historical diagnostics.

Owner: this Lord animation chat. Source: author-approved R13 overhead preparation,
SHA256 `a7f336b6be788820a598e0315931a85527bd49c6645b90b2b79ac5df18dc7511`.
The source, original fists, meshes, materials, rest skeleton, native constraints
and original actions are protected. R16's authority is loaded before any edits.
No game or desktop control, exports or deployment.

New bulky output is under `D:/CodexArtBackups/lord-attack-r18/`: C has almost no
free space. This is new output, not a move or removal of the protected source.
Each mode gets a separate subdirectory. Early probes with the same `probe` mode
shared a diagnostic receipt; their individual logs remain under
`art/varangian/_scratch/logs/lord_r18_*.log`. Do not confuse those early receipts
with a completed candidate.

## Method and actual lessons

- Original human-authored reference: installed CC0 KayKit Knight,
  `2H_Melee_Attack_Chop`, complete action including recovery. Its original contact
  sheet was reinspected. The Lord's proportions, larger weapon and opposite lead
  hand require adaptation. The retained R15 torso/backstep prior is a **local
  adaptation**, not an exact human retarget or a successful benchmark.
- Native two-arm fitting from Varangian R21 was read for implementation details,
  not cited as independent proof. It uses whole-chain FK and measured palm
  channels, native bounds and synchronized body motion.
- R17's tiny one-sided finite differences pass through Blender's float32 Vector
  conversion. An R18 free-target experiment using symmetric 0.001-radian samples
  and adaptive damping reached substantial weapon rotations where the earlier
  version stalled. This is local numerical evidence, not complete animation
  validation. Use an analytic Jacobian or a tested finite-difference scale;
  inspect target attainment as well as contact residuals.
- A stiff palm penalty alone is insufficient. The actual equipped guard still
  rejects torso contact, grasp loss, wrong fist-channel direction or excessive
  grasp rotation before keys are written. Nothing expands the sealed limits.
- Both hands need compliant grasp orientation. Preserving fists does not mean
  forcing identical hand-to-weapon rotation throughout a swing. The additional
  weapon roll is limited to 25 degrees, below R16's unchanged 30-degree budget;
  the original native arm axes remain bounded. The left grip uses a measured
  roll dead band, not an arbitrary independent 165-degree reversal.
- Hand-slide experiments differ: the original probes use 110 mm, the neutral
  carry probes use 60 mm, and the shortened overhead probes use 40 mm. Their
  receipts and scripts are separate; none establishes an accepted slide yet.
  The lower-hand socket is moved nearer the butt to avoid leaving an excessive
  handle below it. These are attachment/pose adjustments, not finger edits.
- Cutting-plane experiments must be checked against actual weapon-head travel.
  A contact-safe pose whose haft stays upright is not a completed downstroke.
  The world-plane and torso-following probes have both produced failures;
  neither is a generally validated solution.
- `neutral_grasp.py` uses a fixed hand-to-haft reference from R11 carry for a
  separate action trial. It does NOT preserve R13's grip orientation, and R11's
  complete equipped pose is not a safe benchmark. The native constraints, rest
  skeleton and original fingers are still sealed on untouched R13. Later fixed
  lower-hand/overhand probes also define different fixed references before the
  motion. They are rejected diagnostics, not published action baselines.
- `outward_elbows.py` samples upper-sleeve triangle interiors/edge midpoints in
  addition to vertices. Vertices outside a convex body bound do not guarantee
  that their triangle misses it. Actual evaluated triangle collision checks
  remain mandatory after fitting. Its safe late poses still miss the requested
  blade angle and do not count as a complete attack.
- `torso_bands.py` / `band_diagnostic.py` tested closed conservative clipped-band
  prisms. Every clipped armor triangle is contained by its prism. This did not
  clear the rejected forearm poses and can be MORE conservative than the global
  hull. The original equipped guard has NOT been changed to use these bounds.
- `pose_first_grip.py` deliberately omits the roll objective to diagnose reach;
  its final original-grasp guard still rejects bad poses. It never writes keys
  or saves an action. Its measurements are not full validation.
- `reflective.py` tests SciPy's bounded Trust Region Reflective solver, with
  original native bounds and fixed R13 grasp. An isolated SciPy 1.15.3 install
  resides at `D:/CodexArtDeps/scipy-1.15.3` (Blender Python 3.11, NumPy 1.26.4).
  Blender's bundled dependencies were not replaced. The FK height mapping uses
  float64 for fitting; final measurements still use actual Blender geometry.
  See https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html.

## Tools and review status

### Earlier bounded shoulder-girdle trial — superseded

`shoulder_girdle.py` fits both native arms together with six bounded clavicle
pose variables. The original rest skeleton, fist matrices, R13 grasp reference
and sealed native constraints remain the authority. Retraction/elevation/axial
rotation are restricted to the small artist trial ranges in that script; these
are not a medically validated universal shoulder model. The anatomical reason
for including the shoulder girdle is documented in
[Motion of the Shoulder Complex During Multiplanar Humeral Elevation](https://pmc.ncbi.nlm.nih.gov/articles/PMC2657311/).
The paper does not validate our rig or prove this particular attack correct.

`girdle_repair.py` obtains three fully checked equipped landmarks with the
original R13 grasp. It fits to the attained endpoint rather than treating a
missed weapon-angle request as success. `build_steady.py` authors the complete
162-frame cycle at 30 fps: preparation, downstroke, brief follow-through and
recovery, with backward foot travel and trunk/shoulder movement. Every quarter
frame must pass the actual complete-pose guard before keys are collected.
The 1.6-degree parameter-step cap supplements the unchanged guard cadence.
The measured source-body prior is a local adaptation guided by the inspected
human-authored KayKit chop; it is not a direct successful motion transplant.

Output: `D:/CodexArtBackups/lord-attack-r18/complete_steady_girdle/`.
`checked_checkpoint.json` contains private accepted fitting/key data only.
It allows the same hashed script to resume under the runner's 900-second bound.
It is not a completed scene, quality certificate or approval. A complete scene
is written only after the entire cycle passes. This earlier bake was stopped
after rendered review revealed an upright shove instead of a forward cut.
The current complete scene uses the selected absolute-pose diagonal route in
SAVED_REVIEW.md. `continuous_keys.py` fixes
quaternion hemisphere signs in only the three new actions; `verify_girdle.py`
reopens that scene and checks actual geometry at eighth-frame intervals.
`preservation.py` compares original mesh/UV/weight/material/rest data read-only.
`render_complete.py` captures the actual full action with five fixed cameras and
production materials. `package_complete.py` creates 1×-speed review GIFs with no
extra endpoint holds. Human review remains required before any game export.

The guard rollback now restores exact authored channels instead of repeatedly
decomposing float32 matrices; its 128-rejection regression prevents accumulated
scale drift. No limits or tolerances were relaxed. The cape is rigid transport
of the preserved frozen source, **not a new cloth simulation**.

`author.py` runs separate complete-pose path experiments; `end_pose.py` searches
for a reachable whole-pose endpoint; `render_probe.py` renders private diagnostic
poses using the actual preserved production materials. Failed probes are not
publishable animations. Read the receipts, not a filename or this plan, for status.

`build.py` is an unrun draft of the full-action baker; its old path prerequisite
is not the current candidate. It must be updated to the selected path, grasp
reference, body timing and sockets before use. Its actual quarter-frame
pre-key checks, ground and head-travel checks must pass before it saves a new
action. Recovery returns to the adjusted overhead guard. Reopened evaluation,
preservation checks and complete multi-angle playback still follow. The cape is
rigidly transported from its preserved frozen shape; that is **not cloth simulation**.

Run headlessly from the repo with `run_review.ps1`, the protected R13 scene,
the selected script, a distinct mode and log tag. Set
`OPENBLAS_NUM_THREADS=1`. The runner remains bounded to two render threads and
900 seconds. No successful complete-action or author-approval claim is implied
by the presence of these scripts.

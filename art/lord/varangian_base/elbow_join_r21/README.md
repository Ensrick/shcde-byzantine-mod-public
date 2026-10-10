# Lord elbow join R21

Author R20 rejection: “There's a gap”; confirmed “At the elbow / forearm armor”.
R20 restored biceps faces but left the adjacent original elbow/forearm faces
masked out. Its face-count gate could pass a disconnected garment. That gate
did not establish complete coverage; R20 remains rejected, with a separate
REJECTED_REVIEW.json and exact failed scene/media preserved externally.
R20's self-review also incorrectly described the sleeve/bracer join as
connected. The visible gap was missed by that review; the original receipt is
retained as failed evidence, not repeated as a valid visual finding.

## Contract and narrow correction

Restore the original continuous arm surface through the elbow into the existing
forearm armor. Keep original raw positions, topology, UVs, deform weights,
fists, bone pose, body clock, weapon and cape fixed. Reuse the existing padded
team cloth shader on arm faces; retain hand material faces. No new tubes,
joint manipulation or sprite painting. No other unit, runtime or install work.

Source is R20 restored_v3/Lord_Upperarms_R20_Sleeves.blend, SHA256
`d15e4837a926deb82eff6920b706f486176dd224aa35acf2b6549ea504f2b6f6`.
Candidate and all test/media hashes are recorded in PROPOSED_REVIEW.json.

## Regression and process correction

The saved-scene audit traces original face identity through the visibility
modifier and derives mask-created boundary edges from the original adjacency.
It checks those edges within80mm of each actual moving elbow throughout121
native walking poses. The old scene must fail; the candidate must have no such
mask cut at either elbow. This checks an actual visibility discontinuity,
unlike the old selected-face-only gate. Original donor seams are separate and
not counted as mask-created holes. Bracer fit still requires visual review.

The same audit compares all saved action curves, raw mesh/UV/skin data, whole
rig matrices, exact cape/weapon samples and other visible surfaces. It also
reports arm/cape contacts. This protects the current walk, not all Lord actions.
Other actions require separate propagation/review after author acceptance.

Review front/side/rear/quarter static close-ups and every frame in both complete
walk contact sequences. Preview is sampled at15fps, native motion remains60fps;
this round tests coverage and preserves motion, not a smoothness certification.
No author approval or in-game acceptance is inferred from the audit.

For future visibility edits, select and inspect the adjoining joint/cuff region
with the requested surface. Check new interior mask boundaries, then multi-angle
full action renders. A restored face count alone is insufficient.

## Reproduction (headless only)

Run run_review.ps1 with the frozen R20 source, repair.py, a fresh external output
directory and unique log tag. Then reopen the saved candidate with audit.py in
a second fresh directory. Render the candidate with render_motion.py, and run
package.py using the bundled Python against the rendered motion folder.
The candidate is saved before render-only lights/team tint changes. Failed
inputs, outputs and logs are retained; never overwrite them for a retry.

Current scope is PROPOSED author 3D review. No sprites, deployment or game launch.

# Sentinel alert stance R36

The author accepted the R35 right-elbow correction ("The elbow seems fixed")
but rejected the complete pose as attention-like, heels together and with the
bow awkwardly to the side. R36 replaces the stance and left-hand bow carry.
The new complete alert idle remains pending author review.

Frozen source: `D:/CodexArtReviews/sentinel_alert_elbow_r35/Sentinel_Alert_Idle_R35.blend`,
SHA256 `85ecb1855e697dcac6ee092a8cd63eca8ac9413a52c1e9e49b5dfb5ecff4bfaa`.
Candidate: `D:/CodexArtReviews/sentinel_alert_stance_r36/Sentinel_Alert_Idle_R36.blend`,
action `Sentinel_Alert_Idle_R36`, eight seconds / 241 native poses at 30Hz.
Candidate SHA256 `81c62317a931343dc17bcf479623f1da97d624bb145a3d59bc460bcfc72b0210`.
Native scene and media are outside Git; recipes, reference provenance and
exact candidate-bound receipts are kept here.

## Change

Ankles are 40cm apart with a 13cm stagger and eight-degree outward foot turns.
The pelvis is lowered 1.5cm; both complete leg chains retain their original
bone lengths. Knees flex about 16.5 degrees on the left and 8.9 on the right.
Actual evaluated boot soles are fitted to the floor rather than simply moving
foot bones. The left elbow bends naturally below the shoulder and carries the
bow diagonally in front, using the original grip, hand-to-bow mount and fingers.
Carry probe: 64.2-degree elbow and 14.45-degree wrist bend, not universal
anatomical limits. The accepted positive right-elbow bend and inward palm are
unchanged. Original slow scan and breathing are retained.

Human benchmark: original CC0 Quaternius UAL2 `Idle_Shield_Loop`; every one of
its 31 decoded frames was inspected in four sheets. Its broad/staggered guarded
footing and gentle knees are a standing guide, not a bow-grip reference. The
source lacks the actual cuirass, quiver, shield and recurve. Its shield arm pose
is not copied onto this archer. Previously auditioned UAL2 `Idle_No_Loop` head
scan is unchanged. Reference hashes and complete evidence are in the case.

## Verification and reproduction

`r36.py stance` and `carry` are sequential authoring probes, starting with a
copy of the frozen R35 `alert_base.json`; they mutate that working recipe. Do
not rerun them on the final recipe without starting from the original copy.
`build` reconstructs the separate native action from the saved final R36 recipe. Source checkpoints and dependencies
are never edited. `review.py fresh`, `scope`, `audit` and `clips` reopen the
saved native action. `hands.py` compares the actual R35 and R36 carries with
identical cameras, reading each version's own bow mount. `diagnostic.py` hides
back shield/quiver only in disposable memory to expose both whole arm chains.
`compose.py` encodes six 15Hz GIFs and creates sheets of every decoded frame.
`finish.py` checks hashes before binding evidence and updating the author tracker.

Preservation covers all 177 pre-existing actions, meshes/materials/UVs/weights,
rest rig and native mounts. Scope compares protected local channels and upper
body transforms relative to the slightly lowered pelvis, including accepted
right arm and original finger locals. Contact coverage is selected dressed
arm/body surfaces and capped volumes, both arms against the quiver, and bow /
string against body, shield and quiver (12cm grip exclusion). Support checks
use nonempty actual boot sole selections, ankle width/stagger, knee angles and
foot drift through every native pose. These are sampled regressions, not
continuous collision, cloth/balance simulation or all strap/leg self-contact.

The R29 recurve is reconstructed in render memory; vendor meshes are not saved
in the native scene or added to Git. Native action channels are the saved data;
previewing the dressed bow uses this recipe and `alert_base.json`. Shooting
approvals remain separate, including the separate accepted direct-down native
checkpoint. Sprite export, installed game changes and live-game testing are
outside this correction. Static decoded-frame inspection is recorded explicitly;
it is not GIF playback or author acceptance.

Final receipts: all 241 native poses pass selected contacts and planted-foot
checks, foot drift is zero and sole minimum is 0.00029983m. Loop error is zero;
maximum native angular step is 0.701089 degrees. All 177 old actions are preserved;
protected local error is 1.02e-06 and pelvis-relative upper-body error 2.4e-06.
Complete six-view decoded sheets and native matched comparisons inspected.
New alert stance remains pending author acceptance.

# Sentinel lowered alert bow arm R37

Request: "Bring the bow arm down more". R36's complete carry remains unapproved;
no further stance approval is inferred. Specific R35 right-elbow approval stays
recorded separately. R37 changes only left upper/lower arm local channels.

Frozen source: `D:/CodexArtReviews/sentinel_alert_stance_r36/Sentinel_Alert_Idle_R36.blend`,
SHA256 `81c62317a931343dc17bcf479623f1da97d624bb145a3d59bc460bcfc72b0210`.
Candidate: `D:/CodexArtReviews/sentinel_alert_low_bow_r37/Sentinel_Alert_Idle_R37.blend`;
action `Sentinel_Alert_Idle_R37`, 241 native samples at 30Hz across eight seconds.
Candidate SHA256 `7117c735a3857dc5717d1fea16918ce30ddecee8d989b70ea44bf11ee8169f87`.
Native scene, GIFs, PNGs and logs stay on D:. Code and exact receipts stay here.

## Change and reference

The actual left hand is about 19cm lower, the elbow about 4.6cm lower. The full
original-length arm is fit to a reachable low carry; original hand/wrist and
finger local channels are preserved. Elbow flexion is about 41.5 degrees and
actual wrist bend stays about 14.45 degrees. The original fixed hand-to-bow
mount is retained. Bow follows the arm into a low horizontal/diagonal waist
carry; keeping the previous upright bow angle at this hand height strained the
wrist. It clears the face in front projection. Actual bow minimum is about
80cm above the floor. These are measured scene values, not medical limits.

Wide planted stance, scan/breathing, specifically accepted right elbow/palm,
geometry/material/UV/weights/rest/native mounts, all 178 source actions and
separate approved shooting checkpoints are protected. No model change.

Reuse the original CC0 UAL2 human scan and guarded standing auditions from
R33/R36, bound to the same original source hash. Source scan is unarmed and
guarded idle has shield equipment rather than this fitted armor and recurve.
They guide human standing/scan quality, not this exact bow grip. The original
source sheets remain evidence; no replacement library action is claimed.

## Checks and reproduction

`r37.py carry` starts from the frozen R36 recipe every time, fits a full arm on
its calibrated natural elbow branch and carries the original hand/bow mount.
Initial fixed-bow trials never passed wrist/reach gates; their empty selection
is explicitly rejected. Initial elbow-height target was too close to maximum
upper-arm length and failed clearance. Entry recipe diagnostics and rejected
trials are retained; none establish native success. Refined reachable targets
were compared against actual dressed geometry before baking.

`build` bakes the final saved R37 recipe as a separate action, without modifying
source checkpoints. `review.py fresh`, `scope`, `audit` and `clips` reopen it.
`hands.py` produces same-camera R36/R37 comparisons, using each version's actual
bow mount. `diagnostic.py` exposes both complete shoulder-to-hand chains with
back gear hidden only in disposable memory. `compose.py` creates six GIFs and
sheets of every decoded frame. `finish.py` binds candidate SHA and evidence
before updating the case and author tracker.

Fresh preservation checks include all old actions and protected scene fields.
Scope allows only left upper/lower local changes; compares original hand/finger
locals, all worlds outside left arm, complete stance and source signed elbow
branch, and measures actual hand/elbow lowering at every native frame. Contact
coverage includes selected dressed arm/body surfaces/capped containment, both
arms against quiver, and bow/string against body/shield/quiver with 12cm grip
exclusion. Nonempty boot selections, ankle width/stagger, soft knees and foot
drift are checked over the full native loop. Complete fixed front, both sides,
rear, quarter and game views plus matched/unobstructed close pixels reviewed.

The recurve is reconstructed in render memory from the protected R29 recipe;
vendor meshes are not saved or added to Git. Direct-down shooting remains a
separate accepted native checkpoint. Static decoded-frame review is not GIF
playback, author acceptance or live-game review. No continuous collision,
cloth/balance simulation or all strap/leg self-contact is claimed. No sprite
export, game installation or desktop control. New carry awaits author review.

Final receipts: all 241 native poses pass selected contacts and support checks;
foot drift and loop endpoint error are zero. Actual left wrist stays below
14.450030 degrees; signed elbow is 41.518610 to 41.518751 degrees. Actual hand lowering
through the scan is 0.18210 to 0.19511m, elbow lowering 0.04164 to 0.04944m. All 178 old
actions are preserved; protected local error 8.29e-07, protected world error 2.09e-06.
Largest native angular step 0.701089 degrees. Six complete decoded views, matched
comparisons and full unobstructed chains inspected. New author review pending.

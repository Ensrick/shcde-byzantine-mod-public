# Sentinel direct down shooting R31

Author approved the displayed paired R31 clips on 2026-10-03: "Good, we can use
this. Next". See approval.json for exact scene hash and scope. This supersedes the
pending author status in the original build notes below. Idle and other actions,
carrier timing, sprites and live-game acceptance remain separate.

The author requested aiming directly up/down while drawing, removing the prior level full draw then height adjustment. The new complete action is 200 native frames at 60 fps, 3.3167 s; the separate 0.6 s adjustment is gone. Down aiming begins 1.4251s and reaches the target 1.8701s before full draw 2.0501s. Local arm/finger/leg channels and source-mapped draw/feet remain protected.

Frozen source is R30 SHA333da0cd89be8bdd698c1440d6c9a5a73b14fa1df5ed6631774d009d3bc418c2, retaining R27 level/R29 upward/R30 downward checkpoints. Accepted R29 bow law SHA219d3514e87d54bf5b3fbd95db41cbc7a958303ab6b90dd33eb09e1186f14c8e is unchanged. Candidate SHA357fddab2c5cf0f98d299e08531268f61a39f838a8ce9614f255dd78a6a183e0. Native save/fresh reopen preserves all 172 prior actions, geometry/material/UV/weights/rest/mounts; vendors remain RAM-only. Maximum native matrix error8.94e-07.

Initial too-early torso aiming during nocking was rejected by actual equipped checks (rejected_equipped_bow_contact); see initial_failure.json, motion_initial.py and initial preservation/scope receipts. The earlier native file is retained locally asRejected_Early_Down_R31.blend. Final aiming starts after nocking while drawing; contact permissions, 12 cm grip/nock exclusions and thresholds were not widened.

Final 120 Hz integer/half-frame audit:399 samples, arm surface pairs0, contained arm points0, bow/string pairs0, tested arrow pairs0; actual nonempty skin/shaft/sole selections. Lowest sole0.0001539m; connected-joint error1.2e-06m. Fixed-string maximum length error5.1e-07m; loaded reverse-turn0.0.

Accepted angled full draw/release/recovery compared at 76 samples with the prior 0.6 s time offset: matrix error5.85e-06, props error5.89e-06; closure0.0. Settled full-draw inclination keeps the previous 0.1-degree check; early draw projection samples remain recorded, because the source shoulder/bow heading is still changing then. Initial broadening of that fixed-heading check to the early draw was corrected, without widening its tolerance or deleting original raw samples.

Arrow-placement audit:159 samples, 40 actual shaft vertices, palm axis error3.29316e-05m, bow-pass axis error0.000330072m. The inherited entering direction handoff 1.30 mm residual remains in the raw audit. Generic inspector samples all 65 bones 399 times; no 30-degree/sample events; generic anatomy/mesh contacts remain not_checked, with actual equipped geometry checked separately.

Pixel review opened every 101-frame decoded sequence for quarter/front/both sides/rear/game camera, fixed phase comparisons, same-camera old/new preparation, shield-hidden chain and enlarged aim/release neighborhoods. Each GIF 3340 ms, under 2 MB. This was static decoded frame review, not watched GIF playback, physical-force certification or live-game acceptance. Author R31 approval pending; historical approvals retained. Historical human-authored sources and pose references are provenance/context from prior cases, not new donor/retarget claims.

Reproduce with headless Blender: package.py build then fresh, scope_audit.py, audit.py full then clips, comparison.py before/after. Run tools/animation.ps1 inspect on the exact scene/rig/action. Bundled Python runs compose.py, extra_sheets.py, inspector_summary.py, alignment_summary.py. After actual pixel review, the paired direct_up_r31/finish.py binds both candidates and tools/animation.ps1 check verifies each case. No sprite export/install/game was performed.

Lesson: changing when a torso bend begins can introduce bow/outfit or arm/torso contacts during nocking even when the final angled pose is accepted. Check the full equipped transition and preserve failed evidence; reach the selected height while the draw continues. This is a scoped local finding, not a universal bow animation validator.

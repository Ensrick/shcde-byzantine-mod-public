# Vanguard cumulative arm roll correction, R82

Author: "Some joint is still spinning or rotating unnaturally."

Frozen R81 is the preservation source, not an approved animation. Its SHA and
the original CC0 Quaternius UAL2 OverhandThrow provenance are in the manifest.
The original donor overview/recovery were reinspected. R82 changes only three
right-arm rotation channels; body, step, shield, fingers, original socket and
all appearance remain preserved. Headless/offline only; no sprite or game writes.

## What the earlier check missed

`joint_diagnosis.json` observes the actual saved R81 chain. Its return phase
accumulates about 112 degrees of shoulder axial roll and 76 degrees of forearm
roll. Its original carry-to-load also accumulates about 183 degrees of shoulder
roll and 128 degrees of forearm turn. Small adjacent-frame quaternion changes
and a correctly hinged elbow did not detect those slow compensating rotations.
The prior numerical pass did not establish a visually natural complete action.

A path audition (`route_probe.json`) found that forcing the old carry frame
through a pure transport could remove its mismatch only with an excessive
direction arc. That route was rejected. The raw library retarget is also not
an anatomical orientation prior: a direct reference-constrained grip trial had
no feasible key poses. Its original human motion remains a qualitative reference,
not authority to apply those incompatible joint matrices directly.

## Correction

Use a lowered, diagonal javelin carry to start and end the cycle rather than
forcing the old carry orientation. The upper-arm frame of this pose is shared
with the lowering endpoint, so recovery does not roll the shoulder about itself.
Raise the complete upper arm, elbow and hand coherently into the accepted loaded
pose. Frames 18-58 retain the exact prior right-arm rotations, including its
loaded grip and release. Every other animation channel is copied verbatim from
R81, retaining the forward step and chest drive.

After release, keep the release's forearm axial orientation while lowering the
whole arm. Do not forcibly neutralize it and then wind it back by 76 degrees.
Recovery changes the elbow angle and eases only a small forearm turn into the
new carry. The first and final model poses match. The original closed hand and
finger poses remain intact; the held shaft always uses the original palm socket.
The short preview flight is still offline illustration, not projectile logic.

## Reproduction and evidence

Use Blender 4.4 via `../victory_dig_r70/run.ps1`. Run `build.py` on the R81 scene
specified by its manifest. Large outputs are on
`D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-r82`; OUT is explicit in
the builder. Reopen that saved output for `audit.py`, `motion_check.py`,
`arm_contact_check.py`, and `check_render.py` with `-ScriptArgs @('check')`.
The appearance/native-bind and all sampled gear/arm contacts must remain clear;
some audit scripts report contacts rather than asserting zero themselves.

`motion_check.py` independently verifies all protected curves, original body,
step/shield/finger poses, exact loaded arm, held grip, elbow plane, wrist,
complete loop and **absolute cumulative axial rotation per phase**. A local
20-degree shoulder phase threshold and 25-degree forearm endpoint-change
threshold reject the old compensation; they are not general medical limits.
`verify_regression.py` verifies the old saved return fails this cumulative check
while the current candidate passes. No limit has been relaxed to force a pass.

Contacts include integer/midpoint held shaft checks and actual visible right
forearm/hand versus torso, helmet, shield and spare poles. The new carry/raising
and postrelease motion are covered; unchanged loaded arm poses are protected
separately. Empty anatomical selections fail. Surface checks do not detect all
possible containment or continuous collisions.

Render `render_batch.py` with `@('quarter')` and `@('throw_side')`; each produces
48 poses for the complete 2.4-second loop and close-ups at 1, 9, 63, 85. Then
run `compose.py gif quarter throw_side` with Python and inspect every sheet and
close-up. `finalize.py` seals hash-linked current receipts/media only after that
review. This remains a candidate for the author's visual review, not a certified
anatomical animation or an installed unit.

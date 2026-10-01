# R28: a readable bow readjustment at rest

R27 (`30b4205`) was still too subtle for the author. Approved neutral remains
R25 (`f7d0cdb`). Inspection found that the inherited mounted idle held the bow
almost fixed in actor space; doubling body/horse amplitude mainly changed the
seat rather than the rider silhouette. Do not repeat amplitude-only tuning as
a substitute for checking the visible gesture at native sprite size.

Start with R27's entire coordinated rider/horse idle at 50 percent amplitude,
including its evaluated saddle orientation and position. Layer a small shoulder
settle, head glance and connected elbow bend over the whole-body clip:

- Distribute 3 degrees of torso yaw across the three spine bones.
- Distribute another 6 degrees of head glance across neck/head.
- Move the bow shoulder 3 degrees in its existing elbow plane, and bend the
  elbow 18 degrees. The wrist/fist/bow follow the connected limb rigidly.
- Use one smoothstep envelope over native phases 12..24. The existing carrier
  plays these forward and backward, returning to the exact approved rest.

The pelvis/legs retain the synchronized underlying motion. No independent
wrist translation, actor-space hand compensation, finger edit, geometry change,
texture change or playback acceleration. This is an additive edit of the
existing procedural full-body rider clip with authored Quaternius horse clips,
not a newly obtained human rider motion library.

Check all 32 samples for source fist shape, local wrist/digit transforms,
connected arm lengths and gaps, evaluated saddle sync, and sampled contacts.
Keep the 71-entry native table at 150 ms per entry (10.65 seconds). Review all
24 displayed phases at 57.37 px/m with the same framing for R27 and R28; also
render the closer loop and front/left neutral and peak views. Use one fixed
crop and palette throughout the GIF; never enlarge only the new version or
recenter separate frames to manufacture a movement difference.

Run `rest_fidget_r28.py` with the established headless runner and uniform source
blend, then `compose_rest_fidget_r28.py`. `--probe` validates all poses but renders
only phases 1, 18, 24; it must not write a final receipt or overwrite a baseline
receipt. Output: `art/border_rider/review/rest_fidget_r28/`.

Review pending. This candidate is not installed. Existing bow thumb-wrap and
shield fit remain separate open work. Sampled contacts do not certify continuous
collision, hoof locking, saddle surface fit, other facings, gaits or shooting.


Completed review evidence: 32 samples pass connected-arm length/gap, original
fist, fixed local wrist/digit, sampled non-grip contacts and saddle sync checks.
Maximum source-fist core error is 1.26 micrometres; maximum saddle position
error is 0.000363 mm with reported rotation error 0 degrees. Native per-entry
steps are bounded at 22.03 mm for the hand, 2.86 degrees for the head and
2.52 degrees for the bow. The phase 12-to-1 loop seam is unchanged. Both GIFs
verify 10,650 ms duration. All 24 close/native poses and front/left neutral/peak
views were inspected; the bow silhouette changes at native size. Author verdict
pending. No installation.

An initial extra 10-degree head turn exceeded the retained 3-degree per-entry
head bound (3.35 degrees); reduce that extra turn to 6 degrees rather than
relaxing the limit. The final bow gesture remains the same. A probe output-path
copy error briefly wrote the R27 receipt; restore that exact receipt from HEAD,
correct the R28 output path and probe guard, and rerun the full final checks.
The approved model/source data were not changed by either probe.


Author accepted R28 resting motion on 2026-10-01: "Ok that is fine."
Next material request is isolated in [R29](TEAM_CLOTH_R29.md).

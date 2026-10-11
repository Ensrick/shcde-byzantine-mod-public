# Cataphract R97 — current scale outfit on protected rest actions

**PROPOSED source-fitting review, not FINAL, exported or installed.** One steel
finish, mace, darker Black horse and the current white-flower small round shield.
The author has not reviewed this new assembly. Earlier source approvals remain
separate and unchanged.

## Review

- `head_turn_all_angles.mp4` / `.gif`: complete gentle rest,3.6seconds.
- `head_shake_all_angles.mp4` / `.gif`: one complete lift/lower/shake burst and
  quiet recovery,3.6seconds. Preview looping does not establish game frequency.
- `head_turn_rider_closeups.jpg` and `head_shake_rider_closeups.jpg`: front, both
  sides and rear. No redundant gilded motion clips.

The same native rider/spine/head channels, original fists, horse body tempo and
full fixed-length head chain from R46/R48 are preserved. The native horse body
keeps1.8seconds while rider/cape keep3.6seconds. Source regression compares all72
original recorded horse-head matrices for each action: exact zero difference.
The capture has145 samples per action at25ms, including the loop endpoint.

Current full original scale torso/boots, R87-sized/seated helmet, R88 tone,
R90 sewn-neckline fit and R91 scale horse materials come from the primary R91
appearance scene. The R81 coupled left arm and current round shield mount are
retained. The existing old rest actors are the motion authority; R91 is only an
appearance donor because it retains archived death tracks and world-space death
armor/plume keys. Using its timeline directly as an idle would be wrong.

## Physics and contact limits

This is an outfit/source fitting, **not a new cloth simulation**. Replay the
original R46/R48 native cloth cache; only30 sewn/transition cage points are fitted
to the current shoulders. All255 free cage points match their source at every
baked phase. Original topology/UVs/materials remain; the current flat tailoring
rest key and disabled static cloth setup are retained for future fitting.

Horse armor uses the original R46/R48 native skin-following rest assembly with
current scale shaders. Do not pretend this is current gait/death physics copied
onto a new action. The current proportional plume is rigid head-following as
the old approved rest; fresh idle plume physics is an explicit remaining gap.
Current-shell geometric/physics comparison, lamellar-outfit propagation, lance
carry and additional shields remain open. Do not promote these clips as a full
production animation bank or a current-kit physics completion.

Reopened145-phase checks per action cover source horse bases/head matrices,
protected rider bases/fists, root coupling, R81 elbow hinge, forearm-mounted
carrier and actual cloak points.25 equipped surface/contact phases per action
are recorded separately. Cape/scale torso seam contacts remain nonzero; finite
triangle pairs are not containment, positive grip or collision-free proof. The
existing approved shield-handle offset is preserved, not certified as new grip.
The added tail-closure check finds up to186 cape/upper-tail triangle pairs. A
read-only evaluation of the untouched original gentle rest matches the fitted
counts at all25 measured phases (`source_contact_comparison.json`). This is an
inherited, unresolved contact gap which the old R46/R48 receipts omitted; it
blocks collision-free/production claims. The new scale torso has up to183
cape/torso pairs, compared with16 on the original torso; these are different
surfaces, so their counts do not establish equivalent clearance. Keep both
contact gaps open for a dedicated fitting review, without silently altering the
protected motion or free cape cache. The rare-shake baseline was not separately
measured against its original tail surface.
All original source meshes/materials/rests remain unchanged; no joint limits are
weakened. `self_review.json` records the actual inspected views and limitations.

## Reproduce without the desktop

All sources and hashes are in `preflight.json` and the two scene receipts. The
legacy evaluator is extracted only through its initialization/functions; its
top-level render/write loops never run. Original files are never saved.

```powershell
& art/cataphract/review/current_rest_r97/run.ps1 -Script preflight.py -Tag fresh_capture
py -3 art/cataphract/review/current_rest_r97/source_regression.py
& art/cataphract/review/current_rest_r97/run.ps1 -Script source_contacts.py -Tag fresh_source_contacts
& art/cataphract/review/current_rest_r97/run.ps1 -Script append_regression.py -Tag fresh_append_check
# Builder/reviewer intentionally refuse existing native/render/media outputs.
# Preserve the existing owned output package before a deliberate reproduction.
& art/cataphract/review/current_rest_r97/run.ps1 -Script build.py -Tag fresh_turn -TaskArgs head_turn
& art/cataphract/review/current_rest_r97/run.ps1 -Script review.py -Tag fresh_turn_review -TaskArgs head_turn -TimeoutSec 1800
py -3 art/cataphract/review/current_rest_r97/compose.py head_turn
# Repeat the last three commands with head_shake, using unique logs.
```

Blender4.4 runs headlessly with2threads, OpenBLAS1thread and bounded owned jobs.
The reviewer uses one scoped OptiX GPU, Cycles16samples and the native Hoplite
lighting; source cameras are fixed through each complete action. Review facing
changes move cameras only. Sprite exports must keep R96's evaluated-mesh snapshot
route; do not rotate a live modifier hierarchy. Composition uses the existing
Python3.13 (`py -3`) with Pillow/imageio_ffmpeg; no packages were installed.
Missing source/hash/object/check refuses the route.

## Continuation

Read `progress.json` and actual `_work/job.json`/owned process command line before
starting work. Both fitting previews have been self-reviewed; no owned job remains.
Wait for the author's fit verdict before promoting this new assembly. Independently
prepare actual idle secondary-motion/current-shell comparisons, lance/shield source
coverage and R96's gait/cloth seam routing evidence. Do not duplicate these previews
to show a different armor color or silently include them in the approved R96 source
manifest. Runtime rare-choice policy remains the old offline one-per-eight/minimum
four gentle intervals reference; it is not installed. The whole unit/game acceptance
and current sprite bank remain open. Failed recipes/native/media/logs are retained
in `INCIDENT.md` and `_work`; do not repeat the failed blanket visibility route.

# R103: current scale medium lance with the shield catalog

**Result: teardrop lance contact gate FAILED; diagnostic preserved, no promotion.**
All nine teardrop styles cross the horse's head/bridle during native frames
11..26.5. Seven small round styles and the original native round have no
measured crossings across201 phases. Actual frame24 close-ups visibly confirm
the failure.197 native views in13 sheets were self-reviewed; two complete
2.5-second single-finish clips were decoded. Source motion and physics remain
byteexact. See `INCIDENT.md` and `contact_summary.json` before further work.

This isolated review applies the 16 gear-only R100 shield libraries to the exact
author-approved R93 full-scale medium-lance action. It does not change the
animation, actor, original fists, lance grip, sleeve binding, armor, textures,
horse, cloak or plume. There is one steel finish for all motion previews.

Protected source:
`art/cataphract/review/scale_lance_r93/_work/Cataphract_Scale_Medium_Lance_R93.blend`,
SHA256 `c020c7b7c876992a68cf5cf08f3c5ed7455f636092455dd9ee2879899d3d01e6`.
Its shown animation approval is in R93 `author_approval.json`; this review does
not approve additional equipment, exported sprites or game behavior.

The complete action is 100 source frames at 40 fps, including preparation,
thrust and recovery. R93 preserves the documented Quaternius UAL1
`Punch_Cross` CC0 motion adaptation and Border Rider R127 lance setup. This is
an existing approved adaptation, not a new mounted motion-capture reference.
No original reference or approved animation is overwritten.

R93 has only its original small round shield. Unlike the R102 walking source,
it does not contain the full hidden R77 shield catalog. Consequently this
review compares every appended shield surface against frozen frame-zero
carrier-local geometry, exact package raw mesh signatures and pinned native
library hashes. It does not claim equality to nonexistent current-source
hidden shields. The forearm-relative mount remains the source's exact mount.

The checker records every integer and half phase through frame 100. It compares
original evaluated actor surfaces, rider and horse bone matrices, carrier and
both weapon matrices byte for byte before and after appending the libraries.
Raw mesh/UV/weight signatures and original shader graph signatures must remain
unchanged. A fresh saved-scene check repeats those comparisons independently of
the original Blender process. Existing source arm controls and the calibrated
left-elbow hinge are checked at the same phases, without widening their limits.

Shield/body contacts use actual evaluated triangles, broad-phase bounds followed
by narrow-phase crossings. Empty body selections are refused. Measurements are
finite surface samples; they cannot certify continuous clearance, containment,
anatomically universal limits or positive palm/strap contact. Original shield
grip offsets are preserved, not newly certified. The separate triangular shield
family remains an inventory gap; these libraries cover the nine approved
teardrop styles and seven approved small round styles only.

Motion review uses fixed native quarter, side and rear cameras with the actor
unturned. The white-chevron teardrop and white-floral small round each show the
complete 2.5-second action at 10 fps. All 16 styles additionally receive native
quarter/rear stills; arm/grip close-ups show rest and early thrust frame 16.
Three dedicated native frame-24 contact close-ups preserve the teardrop failure.
Source
and R100 shaders are untouched. Native shield colors are not a new team-depth
calibration, and the separate R101 mask adapter is not installed here.

Receipts are authoritative about measured coverage and review state:
`checks.json`, `saved_verification.json`, `render_receipt.json`,
`finish_receipt.json`, `media_receipt.json`, `self_review.json`,
`recipe_manifest.json`, `backup_manifest.json` and `progress.json`.
Read `INCIDENT.md` before repeating or repairing a failed job.

First-run commands in a fresh isolated output directory, from the repository:

```powershell
& art/cataphract/review/current_shield_lance_r103/run.ps1 -Script inventory.py -Tag inventory -TimeoutSec 180
& art/cataphract/review/current_shield_lance_r103/run.ps1 -Script check.py -Tag checks -TimeoutSec 900
& art/cataphract/review/current_shield_lance_r103/run.ps1 -Script verify_saved.py -Tag saved -TimeoutSec 900
& art/cataphract/review/current_shield_lance_r103/run.ps1 -Script render.py -Tag render -TimeoutSec 1200
py -3 art/cataphract/review/current_shield_lance_r103/finish.py
py -3 art/cataphract/review/current_shield_lance_r103/media.py
```

The runner refuses reused logs, and native candidate/render outputs refuse
overwrites. Preserve existing outputs and use a separately claimed fresh output
directory for any rerun; do not repeat `setup.py` over this recorded claim.
Blender runs headlessly with two threads, two logical cores, BelowNormal
priority and a bounded owned process. Existing OptiX and FFmpeg are used; no
dependency, desktop or game changes are authorized by these recipes.

Author equipment review, other action/loadout coverage, sprite masks and
facings, timing/atlas/native routing, installation and game acceptance remain
separate. R97 rest-fitting and R98 gait/cloth decisions are still pending.

Process lesson: frozen gear libraries and a full walking pass certify only those
measured conditions. Add per-action contact coverage on the actual current
actor before generalizing the shield catalog. Preserve the source's complete
action and gather native evidence of a failure before changing equipment or
joint targets; pattern changes cannot repair a shape/path collision.

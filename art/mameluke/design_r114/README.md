# Mameluke R114 — remaining relative bow aims

The author approved the shown R113 forward shot on 2026-10-15 and requested the
other seven relative aiming directions on scale mail and lamellar, standing
and riding. Lance variants retain a back-carried lance. This is native art
review, before sprite export or installation. The approved forward bank and
all previous approvals remain intact.

## Inputs and reproduction

`TASK.json` freezes the request,14 exact R164-selected Border Rider sources,
approval hashes,46 sampled indices and output location. The donor files are
read only. `capture_donor.py` discovers the actual visible lance and its guide
dependency, then captures evaluated bow/guide/sling/cuff surfaces. Those donor
scenes animate world-space surface actors: their dormant armatures are **not**
motion evidence.

`capture_motion.py` runs the complete original Mameluke R58 action callback for
each direction and both movement states. It captures the original full-body
65-bone pose, native bow, string and arrow, including the original recovery.
It does not author isolated joint rotations. `common.py` overlays those action
arrays on the approved R112/R113 equipped native. The horse and saddle/armor
arrays are reused unchanged per movement state, rather than duplicated by aim.
The current neck fit is retained; hands, finger poses, UVs and materials are
preserved.

Run from this repository with Blender4.4 headless through `run.ps1`, with a
fresh tag so stdout, stderr and input snapshots cannot be overwritten:

```powershell
& ./art/mameluke/design_r114/run.ps1 -Script capture_motion.py -Tag NEW_MOTION
& ./art/mameluke/design_r114/run.ps1 -Script capture_donor.py -Tag NEW_DONOR
& ./art/mameluke/design_r114/run.ps1 -Script fit_bank.py -Tag NEW_FIT -Case scale_stationary
& ./art/mameluke/design_r114/run.ps1 -Script render_fast.py -Tag NEW_RENDER -Case scale_stationary
```

These are one-shot recipes and refuse existing outputs. Reproduction must use
a fresh owned output/receipt namespace in `TASK.json` and preserve the previous
task and artifacts first. Repeat the bank and rendering stages for
`lamellar_stationary`, `scale_riding`, and `lamellar_riding`. Use the normal
Python runtime for `select_media.py`, then `compose.py`, after all four render
receipts are complete. `select_media.py` freezes separate complete manifests
without replacing raw run receipts. This run also uses two-thread CPU workers
for lamellar riding to reserve GPU memory: the original CPU batch owns aims1–4
and `render_cpu_tail.py` owns5–7. `stop_cpu_after_four.ps1` freezes the first four
complete actions before stopping only its matched original worker. The selector
merges those immutable batches. A sequential all-GPU reproduction can use four
complete `render_fast.py` receipts instead; no CPU split is required.

For one exact sampled pose on an actual saved bank:

```powershell
& ./art/mameluke/design_r114/run.ps1 -Script replay.py -Tag NEW_REPLAY -Case 'scale_riding 4 55 lance'
```

This opens the saved native and verifies its source/cache hashes; it does not
save or install. Index55 is an exact sampled source phase, not frame55 of a
baked timeline. Four reusable packed equipment scenes plus action caches avoid
56 redundant large scene files. They are **not** continuous baked actions or
final game banks. To replay an extracted backup, retain its `art/mameluke`
layout and point `TASK.json`'s output at the extracted `outputs` directory.
The replay resolves missing native paths under `outputs/native`, action/carry
caches under `outputs/motion` and `outputs/donor`, and base caches under the
archive's `deps` directory. Every fallback still requires the original SHA256;
an existing wrong-hash file is rejected. Full regeneration/rendering requires
the pinned companion/shared recipes and original source dependencies; packed
native replay and review images do not require the original donor scenes.

## Checks and limitations

The complete original arm chains, pelvis and40 finger controls are compared at
every sampled phase. Donor/Mameluke actual bow surfaces must match within50µm.
Native raw mesh/UV/material fingerprints are checked before and after actions.
The3.2m Arabic lance geometry is unchanged; a bounded constant mounting offset
is selected around the larger Mameluke equipment, retaining the entire donor
guide-direction trajectory. Actual equipped-surface triangle crossings of the
shaft must be zero at all46 sampled phases, then pass again after native save
and readback. Sling cross-section rings move together; this is geometric drape,
not a new cloth simulation or complete support-contact certification.

The review includes all seven new relative aims, two outfits, two movement
states and two weapon loadouts:56 loadout actions. Each is shown as a complete
four-second quarter-view loop;28 lance actions additionally have rear loops.
Previews sample40 chronological poses at10fps from the30fps source, retaining
the original four-second timing. Six full-draw camera angles and a saber rear
view accompany each outfit/state/aim. These are relative shots while the horse
keeps its facing; eight world-facing sprite sets remain an export task.

Numeric checks do not replace visual review. `SELF_REVIEW.json`, when present,
records actual chronology/angle inspection and its limits. Author approval is
pending until the author reviews these new directions. There is no game write.
Existing cuff/lining observations, independent horse/upper-body clocks, full
sling/cuff finishing and the inherited continuous rear-cloth seam remain open.
The first loader-schema failure and its preserved evidence are in INCIDENTS.md.

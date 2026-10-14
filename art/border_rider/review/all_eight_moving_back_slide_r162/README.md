# Border Rider: eight shooting directions while riding

The author accepted the shown R161 forward moving carry and asked for the other
directions. [Exact forward approval](../moving_back_slide_r161/approval.json).
Its saved scene and native pixels remain unchanged in the comparison.

Seven separate copies retain their complete original four-second mounted draw,
shot and recovery. Each new lance fit uses the torso-local attachment path from
the corresponding approved standing shot, with the lower support following the
actual moving right saddle flank. This is eight relative shot directions while
the horse maintains its facing, not eight camera views of a forward shot.

The full original rider, horse, fists, shield, bow/case, cape, UVs, materials,
original visibility and action curves remain protected. Only the added carry
guide, shaft, sling and cuffs are fitted. The sling is geometric drape, not free
physics. Full sling/cuff/cape contact finishing and independent upper-shot/horse
clocks remain open; a synchronized source preview does not test native clocks.

## Review

- [Full horse overview](eight_full_quarter.gif)
- [Close front-quarter overview](eight_close_quarter.gif)
- [Close rear overview](eight_close_rear.gif)

Each overview plays all80 phases of the four-second actions at20fps. Native
Cycles materials and sprite lights are used. Forward PNGs are reused exactly;
the full-horse overview alone scales480x640 source panels to320x426 for layout.
Close panels retain native400x540 pixels. No AI painting or sprite retouch.

`inputs.json` freezes the original eight moving sources and their eight approved
standing references. `reference_receipt.json` binds239 captured half phases per
new reference. Each new `source_N.json` retains original mesh/host/action
fingerprints and nine evaluated actor poses; `audit_N.json` checks477 reopened
quarter phases against actual rider/horse/bow geometry, shaft rigidity and the
moving saddle bearing. All visible shaft contacts are recorded separately from
hard guards. Native PNGs, source hashes, review pixels, backups and actual visual
coverage are bound by `review_manifest.json` and `SELF_REVIEW.json`.

New seven-direction source verdicts, complete gear contacts, independent clocks,
variants/facings/layers/joins/sprite export/native assignment/install/live QA stay
open. Claude remains general owner; Sol owns this author-directed review. No
runtime, game, desktop, Downloads or installation changes.

## Replay

Use a fresh owned sibling folder at the same depth. `prepare.py` freezes the
sources and derives `native_action.py` from the corrected R161 recipe, with only
per-action paths/reference selection and the new object prefix. It refuses
changed approvals. Run `capture_references.py` headlessly before the builders.

`build_remaining.py` processes all seven sequentially; alternatively the two
workers process disjoint sets1-3 and4-7 with separate results. Do not run both
routes on the same outputs. Batches retain native material types across save/
reopen and reacquire Blender objects by name; no old Object pointer survives a
file reload. Failed preparation/worker wrappers remain in [INCIDENT.md](INCIDENT.md).

Run the corresponding `render_first.py`/`render_second.py` only after that batch's
saved audit completes. `compose.py` verifies every source PNG and reuses approved
forward pixels. Inspect complete decoded sheets and peak proofs before writing
`SELF_REVIEW.json`, then finalize verified private backups and commit only owned
files and additive ledger rows. `_work` and raw local material receipts remain
private except for explicitly committed model/reference checkpoints. No candidate
replaces an approved source or becomes active merely because a guard passes.

The current selected corrections are4B/5B in `selected_trials.json`; their failed
A sources/audits remain intact. `prepare_clearance_B.py`, the corresponding
read-only probes and distinct B builders reproduce the small coherent guide
adjustment. The current render was split into front pair, far-right, rear/left,
and forward-left wrapper jobs so passed sources could render while independent
saved checks finished. Do not also rerun an overlapping renderer on those paths.

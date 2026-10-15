# Next source: original downward lance, current approved fitting

## Current result,2026-10-14

**B is self-reviewed and ready for author3D review; not installed.**
Native `_work/Cataphract_Downward_Current_B.blend`, SHA
`1480270fb15a2a0c314ec1e3f850430e060f813cbfea5043d81732de0368a34b`.

- Complete2.5s original downward thrust/recovery; no attack, rig, fist, horse,
  cloak or plume motion changes.
- Exact original forward/downward bind compatibility proved in `preflight.json`
  before transferring the approved source-local cuff and27-vertex collar fixes.
  Helmet uses the actual approved material graphs; original glove deformation
  is retained, with only80 approved non-deforming visibility entries restored.
- Refit the approved64mm/4mm clasp to this action's actual armor surface;
  measured constant2mm seating allowance. Failed A retained, not promoted.
- Fresh saved401-quarter-frame actual clasp contacts:0 intersecting pairs.
  Unchanged body error0.201-half-phase cuff maxima6.03/7.61mm;91 affected
  collar edges max1.201x length. Original actions/rigs/materials/UVs preserved.
- Actual disk back clearances0.54..23.49mm over curved armor: not a zero-gap
  flushness claim or a continuous collision guarantee.
- All153 chronological decoded panels/endpoints inspected across three views.
  `downward_quarter_full.mp4` includes the entire horse and lance;
  `downward_front_arms.mp4` and `downward_clasp.mp4` show fitting close up.
  Original clipped camera media remains retained as rejected preview evidence.
  Final full-action fixed camera has at least43px alpha clearance in all51 phases.

`self_review.json` records actual coverage/limits; `INCIDENT.md` retains the
original contact RED/current GREEN, framing correction and helper failure.
`backup_receipt.json` records the readback-verified private native/media archive.
No sprite/game acceptance is inferred. Wait for the author's verdict before
recording B as approved or exporting it under the project's3D review gate.

## Reproduce on the same unchanged inputs

Scripts refuse occupied native/render outputs and preserve failed trials/logs.
Run native scripts through `../run.ps1` with a unique log tag:
`preflight.py`, `appearance.py`, `clasp.py`, then `check_render.py` (original A
runner retained under `_work/failure_A`). A failed the actual contact gate;
`diagnose_contact.py` records it, and `seat_B.py` builds the separate corrected B.
The current `check_render.py` reopens/checks/renders B. `check_shoulder.py` is an
offline Python check. Run `compose.py` first to encode the initial camera set;
`frame_whole.py` preserves that receipt and renders the full-action-framed camera.
Then `compose_whole.py` retains the unchanged close-up encodes and replaces only
the cropped camera in the final media receipt. Both encoders actually decode;
`audit_delivery.py` checks original source integrity and alpha framing.
Do not blindly rerun `finalize.py` over a later author verdict: it records this
one proposed candidate and explicitly leaves acceptance pending.

## Source scope frozen before editing

The author approved the shown forward clasp C with “Great, what's next?”
on2026-10-14. The next source consistency step is the already approved complete
downward thrust, not a new attack or retiming. Exact sources are frozen in
../inputs.json; the forward approved update is in ../approved_action_sources.json.

Start with read-only preflight.py: compare actual original raw coordinates,
deform weights, topology/UV/material indices, rig rest and object/armature bind.
Only an exact match may carry the approved source-local geometry/skin deltas.
Otherwise refit the actual target anatomy; do not copy raw patches blindly.
Preserve the target's complete action/recovery, original fists, held equipment,
source physics, textures and other chats. Recompute clasp attachment against
the actual target surface; the forward clasp's action times are not reusable.

One complete downward-source candidate and multi-angle native review are the
next deliverable. Do not export a partial or source-incompatible action. Keep
source approval, current appearance, sprites/playback, first test installation
and author live-game acceptance separate. Game files remain unchanged.

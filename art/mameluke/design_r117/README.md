# R117 — current-outfit deaths and cheers

Twelve editable native candidates exist: two current armor styles × ordinary
death, arrow death and cheer × saber/lance. Sources and exact original native
hashes are frozen in `sources.json`; each `*_native_palette.json` records the
actual resulting file and native pose checks. The original75-bone action rig is
copied intact because the current71-bone rig has a different left-arm hierarchy.
Current meshes bind to the compatible source skeleton; no raw finger edits.

`build.py` copies the actual current OBJECT material bindings onto original
horse/props as well as the current outfit. It preserves source falls, released
kit, blood, arrows and final corpse hold.33 native death phases and25 cheer
phases per candidate check unchanged non-head source matrices and all40 finger
bases. Current neck fit is retained as a constant offset. These numeric checks
do not certify appearance or replace the complete visual review.

Run `run_actions.ps1` for gated, sequential native renders and verified lossless
packing. `-Only scale:ordinary_saber` limits it to one action. Every new case
runs Retention and Check before rendering. Full-action camera bounds include
rendered mesh faces across17 probes, excluding loose bind vertices. The two
views use the original40fps source timing sampled at10fps: deaths5.825s including
the final hold; cheers4.5s. Editable scenes stay outside disposable reviews.
`pack.py` verifies WebP pixels/timestamps, writes complete chronology sheets and
selected full-size stills, then removes only enumerated owned PNG intermediates.

Review media: `C:/CodexArtReviews/shcde-mameluke-r117`. No ZIP backups, game
atlases, runtime changes, install or author acceptance is implied. Rejected
loader/material/camera pilots are recorded in `INCIDENTS.md` and source logs.

After inspecting every complete chronology, freeze their exact hashes in
VISUAL_SIGNOFF.json and run record_review.py. It checks all12 editable files,
their source/appearance hashes, source/finger readbacks and24 complete clips'
hashes/timestamps. make_page.py publishes review.html with replayable clips and
timeline links. Actual author review stays pending until a new verdict arrives.
Receipts and editable files are protected project sources; media expires after
24hours and can be regenerated with the frozen scripts. The loopback viewer
serves this page at http://127.0.0.1:8780/actions/review.html.

# R116 — independent bow/gait clocks and layer proof

The author accepts the shown outfit fit and requests stages1,2 and3. Do not
repair the cuff/underarm as an extra prerequisite. `AUTHOR_DIRECTION_2026-10-15.json`
records the exact instruction. The original R115 source appearance remains intact.

`independent.py` transports the COMPLETE shooting upper subtree, including
spine_01, through its actual parent pelvis frame. Lower bones, horse and tack
come from an independently sampled gait phase. Bow/string/arrow and diagonal
back lance/sling/cuffs follow the same upper transport. Original upper local
bases and all finger controls are preserved.1,024 phase-pair matrix checks and
128 complete actual native readbacks cover both outfits and all eight aims.
Read the two `*_audit.json` receipts and `INCIDENTS.md` for the rejected root-clock
pilot. The two saved native scenes are sampled proof setups, not baked banks.

Native clock review:416 images packed into eight full4s shooting loops, four
held-draw0.8s gait loops, eight-aim proofs and complete chronology sheets. Raw
images are removed after verified lossless WebP delivery. `CURRENT_REVIEW.json`
records the actual media, native hashes, self-review and limits.

Layer partition is authored IN3D. Skin weights alone were insufficient: the
imported full scale suit includes pelvis-weighted neck/chest fragments. Keep
the accepted geometry/weights; use normalized actual deform weights PLUS a
stable rig-rest anatomical landmark. Human deform faces above the spine_01
bind-waist plane are upper; actual upper-limb weights also keep arms/hands upper
when below the waist. Horse/tack/pelvic kit remain lower. Bow, shield, back lance
and supports follow their actual upper attachments. Fully upper meshes are
excluded from camera rays only in the lower pass, with shadow/GI retained;
mixed meshes use native face attributes and camera-ray shaders. No sprite masks
are painted or segmented from images.

Final proof is `*_layer_anatomy_delivery.json`: source rear-relative aim6,
draw55 and independent gait9, both styles/loadouts × eight horse facings.
Full reference / lower / upper / composite are checked at32 combinations.
Flat semantic passes reject upper-color leaks and opaque dark artifacts. Visual
inspection remains necessary: the old small pixel average hid incorrectly
classified dark neck fragments. Initial and transparency-only trials are
rejected; only compact failed comparison sheets and source receipts remain.

`run.ps1` runs the mandatory Retention/Check gates before render scripts. Media
is disposable under `C:/CodexArtReviews/shcde-mameluke-r116`; native sources,
recipes, hashes and approval evidence stay outside. `make_page.py` gates the
review publication; `pack.py`, `pack_layers.py` and cleanup receipts prove owned
intermediate removal. No full per-review ZIP is created.

Scope remains native proof. All64 final exported facing/aim combinations,
continuous baked banks, production2D layer anchors/clock routing, event/pivot
timing and in-game acceptance still require the export/integration stages.

For a clean reproduction after review expiry, verify protected native inputs
with `verify_preparation.py`. Use `run.ps1 -Script render_clocks.py -Tag <fresh>
-Case scale` (and lamellar), then `pack.py scale`. For layers use
`run.ps1 -Script render_layers.py -Tag <fresh> -Case scale:rebuild`, then
`pack_layers.py scale:rebuild` (repeat lamellar). Rebuild renders all four passes
from native sources; it does not require disposable reference images. The
`:anatomy` optimization also falls back to this when its old references expired.
Render/pack only into the current protected review after the mandatory gates.
Inspect actual results and refresh `VISUAL_SIGNOFF.json` with their hashes before
`record_review.py`; changed media invalidates the earlier visual signoff.

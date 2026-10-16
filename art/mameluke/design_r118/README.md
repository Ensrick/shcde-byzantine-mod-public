# R118 — native variant review

The loopback viewer selects two current outfits, five approved armor finishes,
gold/silver trim, saber/lance, all eight game team-color names and five solid
horse coats (white/chestnut/dark brown/black/grey). It never recolors sprites.
All20 armor/trim palettes are copied from the actual approved R41/R97 OBJECT
bindings into one packed material-only native library. R97 leather straps and
gold chest rim remain intact. Body geometry/UV/weights/fists are unchanged.

Team selection changes explicit native team-tint branches and retains fixed
white/yellow textile details. Solid coats reuse the existing CC0 horse UV normal
and roughness maps with a native coat shader, semantic mane/tail/hoof/muzzle
regions and textured dark muzzle. No Bay, pinto or palomino options. These new
team/coat appearances still require the author's visual verdict.

Run `server.py` with the bundled Python. The current review uses port8780;
set `MAMELUKE_REVIEW_PORT=8780` in that process environment. It binds only to
127.0.0.1 and never opens a UI. The author opens the link. One worker runs
Blender headlessly with two CPU threads and OptiX, after Retention/Check for
every requested combination. Selector enums and local paths are validated;
HTTP/path/invalid-selector checks are in `http_probe.json`. No public upload,
external account, installer, game launch or desktop automation is involved.

Every selection generates eight native views. The constrained rig stays fixed;
camera and ALL lights inverse-orbit together, equivalent to turning the model
under fixed illumination. Constant world illumination is asserted; a textured
world requires matching environment rotation and currently fails closed. A
dependency-graph update and camera-target assertion precede matrix capture.
Native surface readbacks verify no joint/horse/prop moves during facing changes.

Only the current recipe version appears in the cache/gallery. Media is kept
under `C:/CodexArtReviews/shcde-mameluke-r118`, with a storage gate before every
job and no more than24 queued selections. Lossless WebP replaces PNGs only after
pixel verification; empty alpha images are rejected. No full-frame render tree
is retained after packing. Do not pre-render the full12,800-image Cartesian
product. The initial20 combinations cover every armor/trim option and every
selector axis; other combinations render on demand. This is selectable coverage,
not a claim that all possible combinations have already been visually inspected.
The completed review has24 cached selections /192 direction images: all20
armor/trim presets plus four crossed weapon/trim requests. All24 eight-facing
sheets were actually inspected; exact hashes are in VISUAL_SIGNOFF.json.

Cache manifests and render receipts live under the protected project sources,
not inside the disposable media root, so they cannot block its24-hour expiry.
The companion clock/action pages use review.html; old index.html links are
served as aliases. The viewer rejects stale asynchronous responses, labels the
selection actually shown and clears an obsolete enlargement on selection change.
The scripted Node state probe checks these cases without browser automation.
A sustained capacity gate waits for5.5GiB free RAM /3500MiB GPU and at most one
other Blender before each new scene; it never stops another session's process.

Editable sources, material library, recipes and receipts are outside disposable
review media. No game export/installation or author acceptance is implied.

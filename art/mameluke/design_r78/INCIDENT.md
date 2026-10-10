# R78 recipe initialization failure — 2026-10-10

Expected: initialize all private recipes and claim before a native probe.
Observed: setup failed on a redundant compose-path marker; motion.py existed
and the caller incorrectly launched its probe despite setup failure. No native
scene save, shared recipe edit, deployment or game/desktop interaction occurred.

Cause (reproduced): replacing `design_r74/lance` also changed the receipt path
`design_r74/lance_media_receipt.json`. The second marker no longer existed.
The original setup recipe is retained in the output directory. recover_setup.py
reproduces RED, performs a single replacement and verifies both paths GREEN.
It only finishes missing compose/inventory files and logs ownership. Native
pose/equipment checks are unchanged. Do not rerun append-once initialization.
Run each dependent phase separately and inspect its result before the next call.

Both mandatory failure policies read before recovery. This is authoring-agent
self-audit, not an independent review. Native visual acceptance remains pending.


## Media size gate

Actual encoded primary GIF is5,628,570bytes,72frames,3600ms. Native scene,
render framing and every original PNG passed; the failure is the presentation
size gate. Exact original GIF/compose recipe retained in output failed_* files.
Preservation script reproduces RED before correction. Proposal: reduce three
preview cells from360 to320px and body height345 to305px, preserve128colors,
all72frames and unchanged native PNGs. Both failure policies read again.
Do not relax size/timing checks or modify native motion to solve packaging.
Final media receipt must prove corrected size/timing GREEN. Author review pending.

GREEN: final960x340 primary GIF4,574,299bytes and original-size1080x570
comparison3,267,804bytes, both72frames/3600ms. Native scene SHA unchanged;
compose verifies hashes of all216 original PNGs and exact approved comparison
PNG source. All17 named review images actually opened. Exact evidence in
media_receipt.json and inspection_notes.json. Authoring-agent self-review only;
author native verdict pending, no game installation.

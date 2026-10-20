# Border Rider export restart — 2026-10-20

RAM now meets the12GiB launch threshold. The base queue had stopped because
`b1_common.py` changed after the recipe freeze. The change adds storage checks
to `render_views`; all other function/class ASTs are identical. This recovery
does not revert or modify that shared helper or weaken the current disk policy.

`frozen/b1_common.py` is one small exact original Git blob, bound to the hash in
the approved pilot's recipe. `bootstrap.py` loads it into the private Blender
process before the original exporter. Its original logical `__file__` anchors
relative source asset paths; actual executed snapshot/hash are logged separately.
Both `render_sprites` and `b2_common` bind to this same module in the actual
Blender import proof. The old review entry is explicitly disabled; this loader
cannot call its unguarded historical review path. No shared helper, original
model, material, camera, animation or runtime/game file is changed.

The launcher adds a process-local factory startup. The first normal startup
showed an unrelated Bitsquid add-on missing `uvicorn`; the clean startup removes
that dependency without editing Blender preferences or installing anything.
An initial probe also attempted to import Pillow inside Blender and stopped
before rendering; the corrected probe compares images with the existing bundled
Python/Pillow outside Blender. Both logs are retained as failure evidence.

The actual Cycles64 probe opens the original equipped forward-shot scene and
renders one existing phase in all eight facings, with32 beauty/material-ID images.
All alpha/ID pixels, camera, seat anchors and resulting projected shadow masks
match the existing pilot exactly.31 images are fully identical; one beauty RGB
pixel differs by one8-bit level. This numerical difference is recorded explicitly
and its cause is unproven; it is not a geometry or team-mask change. The shadow
check compares the rendered silhouette, since the original exporter concatenates
an unordered object set. It does not falsely require incidental triangle-array
ordering. Probe frames/geometry are removed after verification; only scripts,
content hashes and diagnostic logs remain. This is not a new art review, full
action certification or in-game acceptance.

Production exports use the shared storage script's **FreeSpace** mode before
each stage, with the actual output directory. Both output and explicitly owned
child TEMP/TMP are on C:. Base peak estimate40GiB and variant peak36GiB are
conservative total allocation budgets on C:'s small clusters. The current200GiB
reserve is also monitored while an owned child executes. A storage refusal stops
work and preserves partials. No small-file tree is moved to D:. D: remains a
protected source/input volume; no output/temp is sent there.

The existing12GiB stable30s native launch threshold,2GiB live RAM reserve,
single native worker/two CPU threads, complete receipts and all29 scene hashes
are retained. The two plan revisions are explicit in RECOVERY.json; prior plan
and failed queue states are kept as small text evidence, not project copies.
Child environments are copied and process-scoped; PATH is unchanged and the two
.NET first-use safety defaults are forced false in children. No .NET build is
run and no persistent environment setting is edited by this recovery.

The complete base/319 changed appearance-layer exports are still pending.
All6 horse coats and7 approved Sentinel round patterns must be included before
a game test. Full assembled visual and atlas residency review, committed package,
ABI/coexistence, guarded installation and silent installed-candidate launch/menu
verification precede the author's interactive QA. No candidate is handed off as
game-ready here. Final full-frame export intermediates must be removed once their
last comparison/assembly consumer has verified the final assets; the base raw
frames are still required for the planned variant comparisons and shadows.

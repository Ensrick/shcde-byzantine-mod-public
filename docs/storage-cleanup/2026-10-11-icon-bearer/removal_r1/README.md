# Authorized Icon Bearer render-output cleanup

Author: “Go ahead and remove those 3 GB, keeping everything we need to generate
and install the current model, plus the latest rollback.”

Scope is the exact roots and generated-file kinds in the original
[`AUDIT.json`](../AUDIT.json). Native Blender models, rig/actions, animation and
cloth/physics caches, textures, licenses, source code, author references and
compact review evidence remain. The current three packed sprite banks in
`D:/CodexArtReviews/icon_bearer_spathion_sprites_r1/bundle` and the latest
`runtime/icon-bearer/backups/20261009-181119-spathion` rollback are protected.
Raw/finished JSON metadata and original logs are retained as historical evidence.

`cleanup.py prepare` verifies the current source/export/installed/rollback hashes,
tests six real-file refusal cases, and freezes each eligible ordinary file's
resolved location, identity, size, mtime and hash. Counts/bytes must still match
the audited batch. The recipe, compressed plan, protected hashes and gate results
are committed before `cleanup.py apply`. Apply refreshes Git/process protections,
checks each file again, and unlinks only that exact ordinary single-link file.
There is no recursive or directory deletion and no game write. `RECEIPT.json`
and `REMOVED.jsonl.gz` record actual removals and final protected-file verification.

These PNGs and projected-shadow NPZ/topology NPY files are generated render
intermediates, not the saved model's native animation or cloth caches. To render
again, use the unchanged approved scenes and committed
`art/icon_bearer/review/spathion_install_r1/export_all.py` with headless Blender
and a **new output directory**. The retained packed banks support exact reinstall
without rendering. Historical intermediate hash records are deliberately kept;
their absence after this cleanup is intentional. A new Cycles render is not
promised to reproduce every historical pixel hash.

## Completed 2026-10-11

[`RECEIPT.json`](RECEIPT.json) records **71,077 files removed**, totaling
**3,044,718,397 bytes (3.04 GB / 2.836 GiB)**. No planned files remain and none
were skipped. All **512 protected files** passed the final size/hash check.
The current source model, rendering and installation inputs, packed sprite banks
and latest rollback remain intact. No directories were removed and no game files
were written. [`REMOVED.jsonl.gz`](REMOVED.jsonl.gz) is the actual per-file journal;
its compressed-file SHA-256 is recorded in the receipt.

The original audit remains a record of the candidates before removal. Drive free
space is also recorded, but other art chats were active during this operation,
so its net change must not be attributed entirely to this batch. This storage
cleanup does not change the unit's pending in-game review status.

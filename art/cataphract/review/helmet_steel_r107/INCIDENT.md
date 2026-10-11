# R107 receipt helper failure

The original material-only candidate saved, reopened and passed the native
preservation assertions, then its receipt writer tried to read `ob.name` from an
object belonging to the scene discarded by `open_mainfile`. Blender correctly
raised `ReferenceError: StructRNA of type Object has been removed`. The helper
did not finish, so no completed verification was claimed and no native file was
replaced. `_work/build_failed_01.py`, the initial audit, native and build logs are
preserved. A prematurely requested render stopped on the missing receipt before
opening a scene or rendering; its original logs remain intact too.

Correction: use the pinned ordinary string in the case instead of an invalid RNA
reference. A separate `verify_saved.py` reads the exact frozen native candidate
and protected source, checks both again without rebuilding/resaving, and writes
the receipt only after successful preservation and material-slot checks. Later
rendering requires that receipt and an exact candidate hash.

The initial image-payload fingerprint serialized packed bytes as integer JSON;
this was unnecessarily slow. The revised audit hashes the identical packed byte
payload directly with SHA-256. Both methods cover the actual bytes; no texture,
selection or tolerance is weakened. Only owned processes/logs/files are involved.
No source/runtime/export/install/game or desktop operation occurred.

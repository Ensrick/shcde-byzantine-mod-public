# R108 source-reference retention on save

The author found R107 “Still a tad dark”; its native/media/backup are preserved,
and its tone remains unaccepted. R108 permits one gentle final-albedo gamma lift
per private helmet material, protecting original geometry, other shaders, image
payloads and action data. This is a source review, with nothing installed.

The first R108 trial passed its pre-save checks but failed after reopening. The
failed native SHA is `249315dc03c305e14983390a0b8bc0ec16bc9b8c1574a200a3c49bdd85a9dc50`.
Its native, `_work/build_failed_01.py` and build logs remain untouched. The
read-only `save_diagnostic.json` reproduces that exactly the two former R107
private helmet materials disappeared; all remaining original graph signatures
are unchanged. Replacing their sole OBJECT-slot users left those original
shader datablocks unused, so Blender omitted them on save. This is source
reference loss, not evidence of a damaged pose or approved appearance.

Correction: mark only those two original private shaders as retained unused
references (`use_fake_user`) before slot replacement. Their source graphs and
source file remain unchanged. Save the corrected trial as R108B; never overwrite
the failed native. The same full source-preservation/native-reopen gate remains
unchanged, with the source snapshot persisted before saving for easier future
diagnosis. No missing-material filter, selection or tolerance was relaxed.

The material node/edge guard permits only the declared gamma node; full tone
acceptance remains the author's verdict on the actual fixed-light images.
This is a self-audit, not independent review, anatomy certification, action-bank
propagation, sprite export or in-game verification.

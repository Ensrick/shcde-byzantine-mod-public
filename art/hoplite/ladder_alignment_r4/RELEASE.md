# Installed horizontal alignment correction

Installed 2026-10-02 at 11:49:45 -05:00. This removes the static sideways shift
introduced by the R3 tilt: approximately 22 pixels in diagonal views and 31 in
side views, with opposite signs for opposite facings. It restores the original
horizontal body anchor without altering any approved sprite image or motion.

All fourteen shield/beard appearances and the default copy are updated. The
31 changed files are only climb frame tables, their manifests and the Hoplite
asset inventory. All 1,440 frame rows were checked; 1,080 have nonzero horizontal
corrections, with the two views along the shift axis unchanged. Maximum measured
shift error is 3.91e-14 pixels. All other row fields, 362 other Hoplite files and
every phase/rung displacement are preserved. The complete 29,540-frame package
check and runtime PreviewChecks passed.

Current DLL, audio, configuration, other units and non-climbing art were retained.
No runtime build or game launch was performed. Exact live centering remains for
the author's test; offline proofs establish the intended anchor restoration.

The exact hashes and rollback path are in `installation.json`. Backup:
`runtime/preview/backups/20261002-114943-hoplite-ladder-alignment-r4`.
Restore only the backed-up metadata files in `game/` and `repo/` to undo this
centering correction; preserve the current DLL and configuration.

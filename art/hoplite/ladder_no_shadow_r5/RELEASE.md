# Installed shadow-free climbing

Installed on 2026-10-02 at 13:06:47 -05:00, following the author's instruction
to keep the good ladder animation and remove the climbing shadow.

All fourteen appearances and the default copy now omit the projected ground
shadow during climbing. The original body RGBA is retained without the shadow
layer underneath. Opaque body colors, team regions, cutaway ramp, every frame
table, pivot, scale and animation movement are preserved. No other action's
shadow was changed.

All 1,344 unique climb frames were checked, with 1,440 frames delivered including
default. Full package checks cover 29,540 frames and 84 tracks; runtime
PreviewChecks also pass. There are 46 changed page/mask/manifest/inventory files,
with 347 other Hoplite files byte-identical. Runtime, audio, configuration and
other installed files were preserved. The game was not launched; live shadow
removal remains for the author's test.

Receipt: `installation.json`. Rollback copies of the changed files from both
the game and repository mirror are at
`runtime/preview/backups/20261002-130645-hoplite-ladder-no-shadow-r5`.
Restore only the backed-up ladder art and inventory to undo this finishing change;
retain the current runtime and configuration.

# Byzantine animation preview

## 0.1.14 editor preview and editor placement voice (2026-10-16, not installed)

- #2: the editor's troop placement preview (a pixie, not the cursor) shows the Hoplite and both Border Rider layers (EditorPixie, SpriteSwap.IsEditorCursor).
- #3: placing a Hoplite or Border Rider in the editor plays no recruitment voice (Sol's 243281aa); paid Garrison recruitment keeps it. Author verdicts pending.

## 0.1.13 source re-baseline (2026-10-16, not installed)

- runtime/preview/src rebuilds the installed 0.1.12 (4f4908f8) from committed source: the spear_audio_r4 snapshot (with the Lord changes) ported to SE 2.14.1 as AbiMigrate rewrote it, then Hoplite R50, team heraldry, deferred art and the BCrypt hash folded in as C#. ParityGate G1 PASS against 3655b786, 78cadf0e, df670476 and 4f4908f8 (runtime/preview/parity-allowlist.json); AbiCheck PASS, 0 warnings. One version everywhere (was BepInPlugin 0.1.12, assembly 0.1.10, waiting line 0.1.8). No behaviour change.

## 0.1.10 (2026-10-12)

- Install managed callbacks from actual0.1.9 for the temporary Hoplite standing/idle R3 color test. Exact Hoplite PNG/load-folder/name/idle-slot bindings; Border Rider and all original action art preserved. Installed from b2764241ce0b; whole native ABI PASS29/8 pre-existing warnings, author color verdict pending.

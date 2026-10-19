# Garrison original-source recovery — 2026-10-19

The recorded original Garrison 0.5.4 source inputs are present. All 27 Garrison
entries in `stronghold-static-preview/recruitment-installed.json` match the
existing `backups/garrison-native-ui-20261004-171753` snapshot by SHA-256.
Twenty-one retain their relative paths: all 19 production C# files, the project
and info.json. Six check files moved from `native-integration/checks` to
`checks`; their bytes also match. The project's `src/*.cs` set is exactly those
19 recorded production files. No source was copied or changed during this audit.

This corrects the historical claim that the original text was lost. It does not
prove a fresh rebuild equals original DLL `4ccaccd7`, or supply an already
qualified full-source build of current DLL `6e40723b`. The source snapshot is
still uncommitted and uses the old fork API references.

## Recorded chain to the current implementation

| Stage | Exact recorded input → output | Source authority |
| --- | --- | --- |
| Original 0.5.4 | Recorded source → `4ccaccd7` | Original receipt plus the 27 recovered input hashes. No fresh build performed. |
| Official SDK migration | `4ccaccd7` → `644deafa` | `tools/abi/AbiMigrate/Program.cs` at `75da19dd`; ten fork-only API roots retargeted to ByzantineSdk, with its hard dependency. The individual Garrison verifier passed; the historical whole-install receipt had one assembly failure and is not current compatibility approval. |
| Sentinel R78 | `644deafa` → `d06b1fc4` | `art/sentinel/game_ready_r78/{companion_table_delta.json,checks/Program.cs}` at `a37dcd6c`: Sentinel offer 60+bow becomes 20+bow+leather; only the offer constructor constants and versions change. |
| Quiet UI | `d06b1fc4` → `ee6d75d6` | Quiet recipe and `QuietPageTransition.cs` at `ff3cefd2`. It preserves page animation while omitting the explicit sound. The receipt replaced intermediate `8d5261a6`; the candidate was rebuilt from `d06b1fc4`. |
| Click diagnostics | `ee6d75d6` → `6e40723b` | `runtime/garrison-editor-20261009/{recipe.json,Program.cs}` at `f9165933`: one placement method plus two diagnostic helpers and a counter capped at 64. |

The recovered recruitment source's Sentinel 60+bow is correct for the original
baseline. The later committed R78 transform explains the installed 20+bow+leather
bill. Its agreement is a provenance join, not a new purchase or native test.

## Minimal current-source reconstruction

Use the recovered original project instead of the edited sibling tree. An
owner-controlled private port can then carry only the recorded deltas:

1. Reference the owned ByzantineSdk and retarget the ten API roots in the
   migration receipt, preserving ordinary SHCDESE APIs. Add the recorded SDK
   dependency. Reuse the existing SDK port contract; do not put APIs back into
   an SE fork.
2. Apply the exact Sentinel R78 offer and recorded version changes; preserve
   the other seven offers and native payment/receipt logic.
3. Include the committed QuietPageTransition helper and its two page callsites.
   Keep the non-dialogue sound quarantine.
4. Express the existing placement diagnostics from the committed recipe in
   source, including both guarded helper behaviors and the 64-message cap.
   The recipe emits raw IL; no existing complete C# helper is claimed.
5. Compare the resulting actual assembly's protected methods, identities,
   layouts, resources and references against the exact current implementation.
   Compiler/API drift, version metadata and build provenance still need explicit
   qualification before any release.

No reconstruction, compilation, diagnostic replay or installation was performed.
The recovery removes the missing-original-input obstacle. It does not change
Claude's SDK/Garrison ownership, resolve the AI ownership row, or provide the
missing explicit-owner/order/acknowledgement API. Native payment/recovery,
current GUI behavior and author acceptance remain separate.

The finite evidence records all 27 original/recovered path/hash joins, seven
exact Git transform blobs, and the original/migration/R78/quiet/diagnostic
receipts. Existing backups and historical receipts remain untouched. No broad
filesystem absence claim is made.

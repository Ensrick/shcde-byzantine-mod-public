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

## Canonical managed-source qualification — 2026-10-19

The sections above record the initial discovery audit. Subsequent work completed
the reconstruction and managed qualification described there. Commit
`37624b464a7c00f631acfb1491177b267da86640` admits the recovered current source to
[`runtime/garrison`](../../../runtime/garrison/README.md): 21 exact C# files
(147,572 bytes), the portable explicit-list project and provenance documentation.
The sibling's later preview/rally drafts, original backups and Claude's ownership
remain unchanged. No paid-AI API or gameplay change was added.

The actual committed project (`42657225...`) was built once through the existing
held-input compiler route using SDK 9.0.311, installed Script Extender `577f9aab...`
and ByzantineSdk `ed3b4af6...`. All five phases closed with raw exit 0, owned Job
active 0 and typed handle closure. The actual compiler used the 21 committed
sources plus two generated files, 25 references and no embedded resources or
analyzers. Root and compiler input closures held 3,785 and 3,799 files respectively.
The canonical DLL is `a9722351d00ff708adfcff285486d78c392d2d7840df07e8b6b664efe31b35bd`
(95,232 bytes); it has not replaced the installed `6e40723b...` DLL.

The qualified private build `8a284603...` had already been compared with installed
`6e40723b...`. That raw `FAIL7`/exit 2 is preserved: two current dependency-reference
versions, two equivalent diagnostic branch layouts, one logging path operand and
its two literal-census entries. Root accepted those reviewed differences only for
managed-source recovery. A separate actual private-to-canonical PG2 comparison
now preserves raw `FAIL3`/exit 2: exactly one `Publish` observer-error logging
CallerFilePath operand moves into `runtime/garrison/src`, plus the same path's
removed/added literal-census entries. All three raw leaves were read and accepted
at that same managed scope; neither raw report was relabelled PASS or allowlisted.

Both complete canonical-comparison inventories contain all 15 sections. All 54
type descriptors/layouts/attributes, 558 member metadata entries, 13 emitted
AssemblyRefs, 170 external type-reference encodings, assembly/module attributes
and characteristics match. There are no embedded resources, module references or
exported types. The other 255 IL bodies match exactly; the changed `Publish` body
matches in every other instruction, local and handler. Type-definition order
differs with identical membership; the tool's recorded normalization exclusions
remain. Actual emitted versions are Assembly `0.5.5.0`, FileVersionAttribute
`0.5.4.0`, InformationalVersionAttribute `0.5.4` and BepInPlugin `0.5.5.3` on
.NET Framework 4.8.1. Win32 VERSION was not read.

The comparison closed 566 inner and two outer typed handles with stable 565 input
hashes, locked file identities and owned Job active 0. The full report and both
inventory halves were captured under the existing limits. This qualifies the
tracked current source at managed-recovery scope. It does not establish binary
identity, native coexistence, editor/Skirmish placement, payment, GUI, rally,
crash/save/load or author acceptance; those requirements stay open. There was no
game launch, native feature test, installation or issue closure. The sealed
`SOURCE_PROVENANCE.json` remains the original admission snapshot; this addendum
records the later canonical qualification without rewriting its bytes.

Actual evidence pins:

- Canonical compiler `RESULT.json`: `ad1ece9d1f477d26254772fa7bd8027dd7a7c416f4ab4b95213c4bc76df69046`.
- Canonical compiler `CLOSED_READBACK.json`: `7e33f23de731b61b33612491c7d84575739ac7b22396839a82a7489fb3513b2d`.
- Private/canonical raw PG2 report: `f8ae464b5546d7b692104714e578968485240194485d0365e113ab72c41a9c9c`.
- Private/canonical full paired inventory: `8abacb4e1110d1c97776d0585e8fb6fb93457ea7f8b28518e550e38d1191be5e`.
- Complete inventory/closure DATA readback: `47084373c0846df831569d7108610ef3743c4527172a436cf430113a84e94ede`.

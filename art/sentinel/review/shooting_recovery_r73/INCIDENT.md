# Sentinel firing recovery and idle facings — OPEN

Author, 2026-10-07: "He just blinks back into a neutral stance"; preferred
"step in and out of the stance after each shot". Additional report: "as soon
as he stands still he turns around facing forward". Current melee looks okay
in game but a little slow; preserve the approved Varangian R4 overhead and R71
accelerated horizontal. R72 is staged, **not installed or live accepted**.

Failed baseline: installed 0.1.53, source 2e5aa0ee0fb75e17a40ad4a50dc2971b29d34cba,
DLL SHA 9ffa80bd6c8efd843aac2e9c2f0a4ea22e56e11a63cfa803a494ec7fa1f91dd7,
R70 Sentinel manifest e61a66c89745783daba726cf88cea2db8ce521b6604dd3b3abfa4674bd87650a.
Existing receipt, DLL, manifest, info and log were collected locally at
20:32:27 -0500 with identical before/after hashes. No game input or restart.
The preserved log contains live Sentinel placement and melee remapping records;
it does not record a complete shooting/idle-facing trace.

Production audit: R66 slots.py exports alert, relaxed and rest at facing 3 only.
Archer native idle 688–718 has no facing encoded. SentinelSlots preserves those
single-facing frames; UnitSprites already reads actual facing and refreshes
Sentinel remaps, but passes no facing to SentinelSlots. This is a reproducible
routing/export defect, consistent with the author's symptom. Native r_Direction
may itself be changed by Archer idle logic; that remains a separate live concern.

R66 render.py samples the complete approved R27/R31 source recovery in only two
post-release poses and holds the final one for six native table entries. The
native arrow event remains phase six. The corrected candidate must include
every recovery pose at simulation cadence and join the actual relaxed idle.

| Requirement | Evidence needed | State |
|---|---|---|
| Idle retains all eight directions and seven shields | Full bank and exact route output, turning on a held native image | Open |
| Smooth equipped entry, shot, step-back and relaxed join | Complete current-material multi-view action; join measurements | Open |
| Level/up/down native release event and shot cadence stay unchanged | Actual selector tests against native tables, complete trace | Open |
| Cancel/move/death, ID reuse, pause/repaint, missing art stay safe | Production-source regression with named boundaries | Open |
| Existing look, original fingers, approved melee, scale/speed/stats/audio remain | Immutable inputs and narrow diff | Open |
| Author accepts corrected installed version | Versioned install receipt and explicit live verdict | Pending |

Self-audit by Sol; no independent technical review claimed. No deployment yet.
Source approval, numerical checks, export and live acceptance remain separate.
Protected old scenes and R72 package are read-only. A source-preview approval
will be required before a complete new sprite export under ART_PROCESS.md.

Initial disposable probe failed when several historical setup adapters reused
removed Blender mesh-cache references after reopening scenes. The corrected
probe uses a fresh Blender invocation per action, as the R66 exporter does.
Failure log retained externally; no installed or protected source bytes changed.

Completed preview evidence, 2026-10-07 (self-audit): the old source recovery
endpoint differs from the current relaxed idle by 55.625452 degrees at its
largest local joint rotation. The corrected level endpoint differs by
0.000008538 degrees, matrix error 0.000000179. Every one of the 57 draw and
69 release poses was sampled with current equipment. The initial lowering
sample had two left-arm/body triangle crossings; a connected-arm outward
correction of at most two degrees cleared both in the final sampled audit.
The arrow is absent beginning at native release update 45. Thresholds were
not relaxed; canonical native TRS corrected an initial small shear discrepancy.

All 128 decoded complete-shot GIF frames in four views and every phase of
alert, relaxed and rest in eight directions were inspected. The preview uses
the exact 129-update level-shot cadence, plus contextual idle holds. Idle
GIFs show their directional phase banks at 10 Hz for inspection, not a live
carrier playback trace. The 880 finished beauty/mask pairs have matching
alpha and no canvas clipping. Other shooting heights and alert entry/recovery
are supported but are not yet visually certified by a complete preview.

The actual selector fixture passes 121,869 checks; the isolated net481 plugin
build has zero warnings/errors. Comparing its compiled DLL to the preserved
actual installed DLL leaves 816 unrelated methods across 171 types unchanged.
New compiler static-array fields are allowlisted only for the exact native draw
and release table starts. These fixtures establish source routing and narrow
compiled scope; they do not execute Unity hooks or establish live output.
The bounded capability log likewise is not a final rendered-output trace.
Before delivery, record bounded ready/missing-art and final-slot evidence for
the corrected version. The collected failed baseline and frozen R72 package remain
unchanged. Author preview verdict, remaining shot previews, complete seven-
pattern export, corrected install and exact-version live acceptance remain open.

Concurrent-install observation at final verification: another runtime task
installed 0.1.54, source 2c5b21933eab3a7f4e35bbfe58d2ebff99f45c52,
DLL ed50256e9af18923bacc5bc64a9b42744b7f679f80c1556b678382260d6db503.
The Sentinel manifest still matches the preserved R70 hash exactly. R73 did
not perform that installation. Its isolated compile/scope comparison remains
against the preserved failed 0.1.53 baseline; rebase the eventual approved
correction on the latest committed runtime before delivery. The collected
receipt for the separate update is retained externally, not overwritten.

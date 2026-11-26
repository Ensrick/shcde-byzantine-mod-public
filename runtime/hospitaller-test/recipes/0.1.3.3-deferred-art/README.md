# Hospitaller 0.1.3.3: deferred art loading (staged 2026-11-26, not installed)

State: PROPOSED, bundle staged for the lead's install. Owner of the change: Claude (startup-perf
agent, 2026-11-26), at the lead's direction. Canonical `runtime/hospitaller-test` on main remains the
uninstalled 0.1.4 appearance work; this version is built from the installed base instead.

## Source

| | |
|---|---|
| Branch | `claude/hospitaller-0133-deferred-art-20261126` |
| Base | `6f87e43b1c3f5f6c686690d74cbd48f8a1693c24` (installed 0.1.3; 0.1.3.1 is its AbiMigrate) |
| Commit A | `dc3f48a2bb72a9f5a1798f2f77e75b3a8474b930`: the committed 0.1.3.2 recipe patch (`97e38d2a...`, SE owner-field port and single-buffer read); six leaves equal the recipe's `candidateLfSha256` |
| Commit B | `94bfe6b348b40afab4ae29ff14e5f90e4488a407`: 0.1.3.3 (`src/Atlas.cs`, new `src/PngDecoder.cs`, `src/TestPlugin.cs`, version, CHANGELOG, README, `tests/StartupArt/`) |

## Bundle

`_work/startup-perf-20261126/hospitaller-0.1.3.3/` (ignored work area), built twice by
`tools/abi/build_plugin_from_commit.py --commit 94bfe6b3... --project runtime/hospitaller-test/HospitallerTest.csproj --plugin-folder HospitallerTest --sdk 9.0.311`;
both builds byte-identical. `new-files.json` (copy here) names the installed files it replaces:

| Target | New SHA-256 | Replaces |
|---|---|---|
| `BepInEx/plugins/HospitallerTest/HospitallerTest.dll` | `707C7E47...EB33` | `2505103B...5BA5` (0.1.3.1) |
| `BepInEx/plugins/HospitallerTest/info.json` | `B34BA3FD...4404` | `4FC9F076...B95B` |

No art, voice or other file changes. Read-only AbiCheck on the staged DLL against SE 2.14.6:
`OK ... errors=0 warnings=0`.

## What changed

Before: the LibraryLoaded handler (which runs inside Awake, because the Script Extender is already
loaded) read, SHA-256 checked and LoadImage-decoded 44 page files (66,228,234 bytes) and created
7,760 sprites on the Unity thread: 3,163 ms in G0 run-20261126-161827. Now it parses and validates
the manifest only, then a background thread reads each file once, checks its manifest SHA-256 and
decodes it; `TestDriver.Update` uploads one file per frame; a draw that arrives first finishes the
remaining files before drawing. A hash mismatch, decode failure or out-of-page rectangle switches
the whole test off (runtime disposed, error logged, native units unchanged), as it did at startup.
The background decoder is used only after a startup self-check proves it equals Unity's LoadImage
on an embedded fixture, and only for 8-bit RGBA non-interlaced PNGs without colour chunks; anything
else keeps LoadImage with the same verified bytes.

## Offline evidence (`offline-evidence.txt`)

- `tests/StartupArt` (net481, actual production sources against Unity doubles): 144 checks PASS.
  44/44 installed pages byte-identical to Pillow 12.2.0 in RGBA32 and ARGB32 order and to GDI+
  through the full pipeline; 8,982 draws over 7,760 cells identical to the historical 0.1.3 Atlas
  (rectangle, pivot, 64 px/unit, FullRect, texture bytes and settings, material cut-off and mask).
- Mutation controls each turn the suite red: row order, pivot, hash check removed, cut-off,
  readable copy kept, Paeth b/c tie. (The a/b tie mutant is equivalent: it cannot change output.)
- Existing `tests/PolicyTests.csproj` net8 on the installed atlas: 24,557 assertions PASS.
- ESTIMATE (CLR, not Mono; GDI+ standing in for Unity's decoder; GPU upload and Sprite.Create not
  measured): old Unity-thread read/hash/decode 1,381 ms; new Unity-thread constructor 24 ms;
  background thread 1,764 ms; Unity-thread raw copy 1.4 ms per file, one file per frame.

## For the silent launch check

Expect, from `Hospitaller editor test`: `Hospitaller test ready: ...` (unchanged text), then
`Hospitaller art deferred: 22 pages, 14 clips and 7760 cells ... Decoder: off-thread PNG decode,
self-check PASS (...)`, and later `Hospitaller art ready <n> ms after startup: 44 page files
(66228234 bytes) ...; 44 decoded off the Unity thread, 0 by Unity LoadImage; ...; first-use waits 0`.
A `Decoder: Unity LoadImage (...)` note means the self-check fell back (still deferred, but decoded
on the Unity thread one file per frame); report its reason. Any `Hospitaller test stopped` error
is a failure to preserve (FAILED_CHANGE_REVIEW.md).

Not established: Unity's LoadImage output on the real pages (the in-game self-check covers the
fixture only), GPU upload time, Mono timing, the in-game appearance. The author accepts the look.

## Carry forward

When 0.1.4 (or later) is installed it must carry this loader: its `Atlas.cs` differs (outfit banks),
so port the background verify/decode, per-frame upload and first-use completion rather than copying
the file.

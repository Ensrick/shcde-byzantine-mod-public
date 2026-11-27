# Hospitaller 0.1.3.4: deferred art that finishes during play (staged 2026-11-27, not installed)

State: PROPOSED, bundle staged for the lead. Successor of `../0.1.3.3-deferred-art/` (installed 2026-11-27).

## Why

0.1.3.3 (G0 run-20261127-120354 and run-20261127-121519) cut the plugin's load from 3,163 ms to 262-278 ms
and its decoder self-check passed (`ARGB32`), but no `Hospitaller art ready` line appeared before the
game exited. The self-test frame records show the main thread ran frames 2-4 spread over about 15 s of
loading, then the game exited about 5 s after normal frames resumed. 0.1.3.3 uploaded one file per frame
and queued two decoded files, so its worker idled through loading and was still decoding at exit.

## Change

- Two background threads claim page files (at most three decoded files wait); each frame uploads every
  waiting file, up to six within 12 ms.
- A draw needs only its own page. When no thread has that page's files yet, the Unity thread verifies
  them (SHA-256) and decodes them with Unity's LoadImage; otherwise it waits for the thread already on it.
- Each file is drawn only after its own SHA-256 matched. A mismatch on any file still switches the whole
  test off, now restoring native art first (`TestRuntime.Fail` before `Dispose`).
- Progress lines at 11, 22 and 33 uploaded files and the ready line carry read, SHA-256 and decode times,
  threads, frames and first-use waits. ARGB32 copy: one 32-bit rotate per pixel.

Unchanged: art bytes, texture settings, materials, cut-offs, rectangles, pivots, animation timing,
stats, identities, saves, hooks, voices.

## Source and build

Branch `claude/hospitaller-0133-deferred-art-20261126`, commit `d101d78d0505...` on `94bfe6b3` (0.1.3.3).
Built twice with `tools/abi/build_plugin_from_commit.py --project runtime/hospitaller-test/HospitallerTest.csproj
--plugin-folder HospitallerTest --sdk 9.0.311`: byte-identical. Read-only AbiCheck against SE 2.14.6: OK,
0 warnings.

| Target | Version | New SHA-256 | Replaces (installed 0.1.3.3) |
|---|---|---|---|
| `BepInEx/plugins/HospitallerTest/HospitallerTest.dll` | 0.1.3.4 | `9F12B514...8541` | `707C7E47...EB33` |
| `BepInEx/plugins/HospitallerTest/info.json` | 0.1.3.4 | `B4F774DD...` | `B34BA3FD...` |

Bundle: `_work/startup-perf-20261126/hospitaller-0.1.3.4/` (rows copied here in `new-files.json`).

## Offline evidence (`offline-evidence.txt`)

- In the game's own embedded Mono 6.13 (`tests/StartupArt/MonoBench`, no game launch): 44/44 decoded pages
  equal Pillow ARGB32; 95 ms per file (SHA-256 about 20 ms, decode about 75 ms); all 44 in 4.2 s on one
  thread, 2.5 s on two, 2.6 s on three.
- `tests/StartupArt` (net481): 160 checks PASS, including 44/44 pages equal Pillow and GDI+ through the
  pipeline, 8,982 draws equal the historical 0.1.3 Atlas with one, two and three threads and with every page
  realized by first use, a later mismatch refusing even an already usable page, and the progress/ready lines.

Expected in game: ready about 2-3 s after normal frames resume. Worst-case first placement waits about
0.3 s for one page, only in those first seconds (estimate; Unity's LoadImage time in game not measured).

## For the next G0/S1

`Hospitaller art progress: 11/44 ...`, `22/44`, `33/44`, then `Hospitaller art ready <n> ms after startup:
44 page files; 44 decoded off the Unity thread ...`. The per-phase sums in those lines are the in-game Mono
measurement of this loader.

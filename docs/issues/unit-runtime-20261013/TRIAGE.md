# Unit spawning, editor ghost, and selection identity — 2026-10-13

Status: open; no game launch or installation in this triage.

## Main-thread stall (PERF-02, GitHub #61)

Author reports a major slowdown while spawning units and sometimes on move or
other orders. This is a release-blocking gameplay defect, not merely an editor
annoyance. Existing #61 already records first-use atlas work after the 0.1.70
deferred-art startup change. The 2026-10-12 installed `BepInEx/LogOutput.log`
contains `startup-art|stage=page-realized` records of 1,330–1,600 ms for several
Vanguard shield-bank pages and 326–384 ms for subsequent pages. Sentinel and
Hoplite pages also record hundreds of milliseconds to over one second. Those
timings cover page realization; they do not alone measure full frame time or
prove that every order slowdown has the same cause.

The concurrent DDS conversion (`runtime/troop-dds-20261012`) is still a proposed,
incomplete candidate, with no release installed. Do not count its offline parse
measurements as a fixed game stall. On the current install, reproduce cold and
warm first placement, paid recruitment, idle-to-move, turn, attack, selection and
multi-unit orders separately. Record uncapped per-page stages, every frame over
100 ms, unit/loadout/page identity, and memory. Fix without returning the former
three-minute startup or introducing memory exhaustion. The author must confirm
smooth play in-game before closing.

## Editor placement ghost (S-EDITOR-02, GitHub #2)

Before the click that places a Byzantine unit, the cursor/hover preview shows
its donor unit rather than the exact custom unit. This should display a current
idle frame and facing for the armed custom unit, including Hoplite and Border
Rider, without changing stock donor placement.

## Selected-unit identity (GitHub #64)

The selected-unit bar and grouping currently conflate custom units that share
a stock carrier. Author example: Swordsmen, Varangians, and Knight Champions are
shown/grouped as Swordsmen. The known runtime identity scheme tags units by
exact global ID while retaining a stock carrier (`UnitPlacement.cs`); a
carrier-based native selection summary is a plausible cause, not yet proven.
Inspect the actual selection/portrait/count/command callers and preserve exact
identity through multi-selection and save/load. Test pure stock, pure custom,
and mixed groups; show distinct correct icons/counts and do not alter stock
Swordsmen or route orders to the wrong subset. Author live QA is required.

## Test isolation

The host is Windows 11 Home. Hyper-V cannot be installed there, and virtualized
graphics would distort frame-time comparison. The repository already has a
private-desktop, `-batchmode` runner (`tools/selftest/run_headless.ps1`) that is
silent and does not show a game window. Its documented PERF-02 test is only a
batch-mode subset: some hooks are off and rendering/GPU upload are absent.
Use that and offline harnesses for repeatable diagnosis. Final graphical frame
timing and gameplay smoothness remain the author's in-game verdict.

# Hoplite Spearman speed and display size

Author approved the installed combat, then requested Spearman movement and10%
larger sprites. The private ladder remains its current size, explicitly requested
in the follow-up. The display scale becomes.99 from.90; this is a relative1.10
increase, not a10-percentage-point change. All105 non-ladder tracks across the
fourteen appearances and default copy use changed pixels-per-unit metadata.
All60 private ladder files, normalized pivots, rectangles and PNG pixels are
byte-identical. Image and motion source assets are not edited or re-rendered.

The installed movement-only owner becomes v0.3.0. It reads Spearman's live speed
through the extender API and writes only an eligible exact Hoplite's base field
in walking states101/105/122 (ordinary, pursuit and formation travel). The
existing preview's `TryReadTravel` and native Pikeman carrier notes identify
these as foot-travel states. Native0x19B260 starts its wait recalculation from
that field and applies terrain and a formation maximum. The active wait is never
edited. The old alternating3/2 scheduler is no longer used; its legacy class is
retained as history. The first already-pending/saved attempt remains native;
subsequent attempts use Spearman's base. Run/pause modifiers and displacement
gait stay intact. Stock Pikemen, other identities, multiplayer, ladder/melee/
dig/fill/death states and unknown speed overrides are not written.

Primary local evidence: pinned native decompile function0x19B260, `GameUnitManagerAPI`
GetDefaultSpeed implementation, native table RVA0x3230C0, and enum constants from
the actual installed extender DLL. Stock Spearman ID24 has delay1; Pikeman ID25
has delay2. The plugin reads live defaults and does not modify the type table.
Five other installed movement-owner source inputs remain byte-identical. The
separately installed audio R4 Preview DLL is retained, not rebuilt.

Release build and full candidate package/runtime checks pass. Engine simulation
covers native pending/load waits, terrain/formation/run modifiers, identity reuse,
stock and action-state isolation, multiplayer, and Spearman-pace gait/stall.
Native table/enum measurements are actual-file checks; the simulated movement
and expected-size image are not live gameplay observations. New speed/size needs
author live verification after restart; the previously installed combat is approved.

`prepare.py`, `apply.py` and `check.ps1` freeze/prepare/check the candidate.
`test_installer.ps1` exercises success and a post-copy failure on workspace copies.
`install.ps1 -DryRun`, then `install.ps1` install with the game closed and create
a scoped backup. `rollback.ps1` restores only this install before any later update.
Decisions and installation receipts are saved here and in `../APPROVALS.md`.

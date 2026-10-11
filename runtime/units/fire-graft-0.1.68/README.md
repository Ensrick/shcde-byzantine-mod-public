# Units 0.1.68: F-07 Fire Siphoner planner fix grafted into installed 0.1.67

Claude (Opus 5.5), 2026-10-11. Author: "Install it".

## Why a graft

The F-07 fix (`FireSiphonerRange.cs` + `FireSiphonerPlanner.cs`, commit 40426427, rebased as
0.1.61 at 23e72f29 and independently reviewed) was never installed. Every units release after it
(0.1.58, 0.1.60.x, 0.1.66, 0.1.67) copied non-owned method bodies from the previous installed DLL,
so the failed .57 startup guard stayed in the game; the 0.1.66 receipt even names a source commit
that contains the fix. 0.1.66 and 0.1.67 are themselves IL-patched (audio quiet recipe, Sentinel R80
ArtSlot, Vanguard R139 gait), so no source tree compiles to them. The fix is therefore grafted into
the installed 0.1.67 bytes, the same way 0.1.67 was produced.

## Recipe

1. Donor: Vanguard r137 frozen source (`vanguard-game-r137-runtime/src`, recorded source 940052eb)
   with `FireSiphonerRange.cs` and `FireSiphonerPlanner.cs` from 23e72f29 and version 0.1.68, built
   with `dotnet build ByzantineUnits.csproj -c Release --no-incremental` (0 warnings). The r137 Range
   file equals the 0.1.60 frozen Range, so the fix applies without merge. Unmodified, that source
   compiles method-identical to Sol's 0.1.66 compile (da5e9f37).
2. `dotnet run --project Graft.csproj -- fire <installed 0.1.67 dll> <donor dll> <out dll> <game> 0.1.66,0.1.67,0.1.68 0.1.68`:
   adds `FireSiphonerPlanner` (+ closure), removes `FireSiphonerRange/PlanDelegate` and `planMove`,
   adds `planner`, replaces Range `.ctor`/`Acquire` bodies, sets plugin/assembly version and the
   one inlined version literal to 0.1.68. It re-reads its output and refuses unless non-Fire code is
   identical to installed and Fire types are identical to the compiled donor.
3. `diff` mode compares two assemblies member by member (versions normalized).

## Checks on the candidate (C86D8818...)

- Graft self-verification PASS (non-Fire identical to installed 9773471B; Fire types identical to donor 3594BEDD).
- `fire-stream-scope-check` PASS: 872 unrelated methods / 183 layouts preserved, exact references, no attack audio.
  One normalization added for this run only: installed 0.1.67 kept assembly version 0.1.66 with plugin attribute 0.1.67.
- `fire-startup-check` PASS 118/118 (93 startup + 25 planner) on the candidate; the same gate on installed 0.1.67
  FAILS with the in-game error `approach site already changed at 196280` (RED control).
- `fire-stream-incident-check` PASS 4542 assertions; native range harness 6 cases, burn harness 17 cases PASS.
- AbiCheck: candidate PASS (2 existing shared-site warnings, 9C120 and 196280); whole stack with candidate 27 assemblies PASS, 5 warnings.

Not run: `UnitsChecks` installed-asset preflight (no asset changes), a new independent review of the graft.
Live acceptance is the author's.

# Approved angled climb installation

Author approved the Round 3 review with "That looks right, get it in-game" on
2026-10-02. Installed at 11:05:27 -05:00. See `installation.json` for the exact
file hashes, preservation checks and backup path.

The game now has the reviewed 30-degree leaning climb across fourteen shield/
beard appearances and the default plain copy. There are 1,344 newly rendered
climb frames. The original local limb and finger poses, materials, source scenes,
other animation tracks and existing display scale are preserved.

Native research establishes one 12-pose climb cycle, reversed for descent.
Native height moves 30 screen pixels per rung, with facing-dependent horizontal
movement. Delivered pivots distribute that translation across the cycle; the
reviewed figure rises during each cycle and continues through the rung boundary.
The packed two-rung review is in `../review/ladder_installed_r3_2026-10-02/`.

Validation passed all sixteen native ascent/descent offset cases, the full
29,540-frame / 84-track / fourteen-appearance decoded package check, and runtime
PreviewChecks with the current installed DLL. Only 61 ladder art/inventory files
changed. Runtime, audio, configuration and all other installed files were checked
for preservation. LadderMode remains Enabled. The current runtime retains the
previous delayed-image and climb-exit continuity correction.

The game was not launched. These checks establish package integrity and native
movement matching; exact alignment and live playback remain for an in-game test.

Rollback copies of the changed files from both the game and repository mirror
are at `runtime/preview/backups/20261002-110525-hoplite-ladder-art-r3`. This is an
art-only rollback; preserve the current runtime DLL and configuration.

For recipe reproduction, save the native fixture output before staging:

```powershell
dotnet run --project runtime/preview/ladder-checks/LadderChecks.csproj -c Release *> art/hoplite/game_ready_ladder_r3/native_checks.log
```

The frozen export receipt documents the candidate before installation; the
separate installation receipt records the completed installation.

# ByzantineTeamHeraldry 0.1.7.2: standing files read once in the background

Built on the installed 0.1.7.1 (`4dc56a85`, side branch) on `claude/heraldry-01072-standing-warm-20261127`
(`e329a695`); DLL `220EB25C...` replaces `8BD29A77...`; assembly identity 0.1.2.0 unchanged (consumers need no
rebuild). Staged in `_work/perf02c-20261127/bundle` with Units 0.1.77.4, Preview 0.1.18.5 and CataphractTest
0.1.1.4. Main's uninstalled 0.1.8 line (f3e261f0, 42be2db5, 15950157) must carry this change.

After the standing registry loads, one below-normal background thread reads every DDS file of the package once and
keeps nothing, so the Unity thread's unchanged header and verified reads find them already opened and cached.
Reason, measurements and estimate: `runtime/units/recipes/0.1.77.4-perf02c/README.md`.

```text
dotnet build warm-check/WarmCheck.csproj -c Release
warm-check/bin/Release/net481/WarmCheck.exe --heraldry <built ByzantineTeamHeraldry DLL> --game "<game folder>" --files 60
```

Copies real installed standing files twice to a fresh temporary folder (deleted afterwards): set A is header-read
cold, set B is read by the built DLL's real `StandingPreview.Warm` first. Results: `warm-check-output-1.txt`,
`-2.txt` (4/4 PASS each).

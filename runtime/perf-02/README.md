# PERF-02 offline read/hash probe

This probe is a narrow, reproducible cost split for [placement freeze
#61](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/61). It reads
the **installed** Vanguard shield-bank `page0.png` and `page0_m.png` pairs and
verifies their manifest SHA-256 values using the same `File.ReadAllBytes`,
`SHA256.ComputeHash` and hex formatting pattern as the installed deferred loader.
It does not launch the game, call Unity, render, upload textures, or write assets.

From the repository root:

```powershell
dotnet build runtime/perf-02/ReadHashProbe.csproj -c Release --nologo
dotnet runtime/perf-02/bin/Release/net9.0/ReadHashProbe.dll 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\BepInEx\plugins\ByzantineUnits\units\Vanguard\shields' > _work/perf-02-read-hash.json
```

One warmup pass and two measured passes cover all 18 shield-bank page-zero
colour/mask pairs. The output includes each bank, byte count, read time and
verification time. A mismatched manifest hash is an error. The resulting times
are host .NET 9/file-cache observations, **not** the game's Mono/Unity times or
the cold-disk path. They isolate only the read+hash work; they cannot by
themselves attribute the remainder of the 1.3–1.6 second live page-realization
time to a particular Unity operation. The installed loader additionally calls
`Texture2D.LoadImage`, creates materials and a sprite, and invokes heraldry
capture; GPU upload is not separately timed and may occur during or after
those calls.

The next useful test is an instrumented production candidate with uncapped
per-stage timings and a frame logger, plus cold/warm placement and movement
orders. Keep that work in a distinct candidate from the concurrent DDS
conversion and preserve its full fidelity and dependency gates.

# Offline checks for 0.1.3.3 deferred art

Build and run from this folder (copied child environment; nothing is installed):

```text
dotnet build StartupArtChecks.csproj -c Release
py -3 reference_digests.py "<game>/BepInEx/plugins/HospitallerTest/art" <out>/pillow.json
bin/Release/net481/StartupArtChecks.exe "<game>/BepInEx/plugins/HospitallerTest/art" <out>/pillow.json --estimate
```

Without arguments only the decoder and synthetic checks run. The project compiles the actual
production `Atlas.cs`, `PngDecoder.cs`, `Manifest.cs` and `Policy.cs` against `UnityDoubles.cs`, next to
`BaselineAtlas.cs`: the historical 0.1.3 `src/Atlas.cs` from 6f87e43b with only its namespace changed
(`namespace HospitallerTest` becomes `using HospitallerTest;` plus `namespace HospitallerBaseline`).

What it establishes:

- The managed decoder's bytes equal Pillow's for all 44 installed pages in RGBA32 and ARGB32 order,
  bottom-up, and equal GDI+ (the doubles' LoadImage) through the full pipeline.
- Every one of the 8,982 draws over the 7,760 cells (frames and chop values past both clamps) gets the
  same sprite rectangle, pivot, pixels per unit, mesh type, texture bytes and settings, material
  cut-off and mask as the 0.1.3 Atlas; each cell's Sprite is created once.
- Hash mismatch, LoadImage failure, rectangle outside the page and every manifest refusal fail with
  the 0.1.3 messages; a mismatching file never becomes a texture; draws refuse afterwards.
- Unity calls happen only on the calling (main) thread; the worker holds at most two decoded files;
  Cancel stops it; the self-check adopts ARGB32 when LoadImage yields it and falls back on any
  byte, format or failure difference.

What it does not establish: Unity's own LoadImage output (the in-game self-check line covers the
fixture), GPU upload cost, Mono timing, or anything visible in game. `--estimate` prints CLR
timings with GDI+ standing in for Unity's decoder; label them as estimates.

`make_fixture.py` rebuilds `Atlas.Fixture` and the expected Unity-order bytes with Pillow.

`MonoBench/` (0.1.3.4) runs the production `PngDecoder.cs` in the game's own embedded Mono through
`run_game_mono_bench.py` (no Unity, no game): a correctness pass against Pillow's ARGB32 digests, then
1, 2 and 3 thread timings. Run it at below-normal priority when the desktop is in use.

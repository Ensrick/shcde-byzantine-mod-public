# CataphractTest 0.1.1.1: ByzantineUnits 0.1.77.1 binding checks

```text
dotnet build BindingChecks.csproj -c Release
bin/Release/net481/BindingChecks.exe --cat <ByzantineCataphractTest.dll> --old <ByzantineUnits 0.1.77 DLL> --new <ByzantineUnits 0.1.77.1 DLL> --unqualified <other Units build> --game "<game folder>"
```

Part 1 (Mono.Cecil, read-only): every ByzantineUnits type and member the CataphractTest DLL references at compile
time, every member its `UnitsBridge` binds by name (`UnitSprites.placement`, `.bindings`, `.cheerActive`,
`.IsEditorCursor`, `UnitSprites/Binding`, `UnitPlacement.TryReadTag`, `.CataphractAppearanceFor`, `.ArmedVariant`,
`UnitVariant`, `CataphractAppearance` and its `Weapon` enum) and every Units method that writes `Binding.UnitId` or
`Binding.Chimp` must be identical in old and new: signature, attributes, locals, normalized IL and handlers. The
full list of changed and added Units methods is printed for review.

Part 2: a child process per case runs the actual CataphractTest `UnitsBridge` constructor by reflection with the
installed file pin (`units.sha256` = 0.1.77): the 0.1.77.1 and 0.1.77 DLLs must pass the bridge's own contract checks,
another Units build (the control rebuild of 0.1.77, byte-different) must be refused with "installed Units hash
changed", and a changed file pin must unlock neither DLL. No Unity call is made.

## Result 2026-11-27 (side branch `claude/cataphract-01111-units-binding-20261127`, f5c59e5f)

Why the pin is in code: `CatDdsBank` rebuilds the original frame/page inventory, including the `units.sha256` entry,
and requires its hash to equal the compiled `SourceInventory` (f7f2654a); `art_dds` is the selected root. A data-only
re-pin of `art*/units.sha256` would therefore refuse the art bank. 0.1.1.1 leaves every art and metadata file
unchanged and lets `UnitsBridge` accept exactly 9b16af35 (Units 0.1.77.1) when the file pin is 442ae56e (0.1.77).

- `checks-output.txt`: 22/22 PASS. One compile-time type reference (`UnitVariant`); every bound member, the four bound
  types and both `Binding` writers (Install lambdas 3 and 4) identical; 10 changed / 26 added Units methods listed,
  none bound. Actual bridge: 0.1.77.1 and 0.1.77 accepted with the installed pin, the byte-different control rebuild
  of 0.1.77 (15e32bab) refused, a zero pin unlocks neither.
- `lifecycle-regression.txt`: the plugin's own `build_check.py` (production build, installed-metadata Checks,
  Lifecycle normal/delay/hash/missing) all exit 0 on the 0.1.1.1 source.
- Build: DLL B2E48C96 (two identical builds); ParityGate against a control rebuild of 0.1.1 shows only the version,
  the two new constants, the `UnitsBridge` constructor and the version string in `Runtime.Begin`; AbiCheck PASS
  (SE 2.14.6, 0 warnings).
- `bundle-new-files.json`: the combined six-row bundle staged at `_work/perf02-20261127/bundle-combined`
  (Units 0.1.77.1, Preview 0.1.18.2, CataphractTest 0.1.1.1).
- `dependency-pins.txt`: `tools/abi/find_dependency_pins.py` over the installed set: the only files pinning the
  Units, Preview or CataphractTest DLL hashes are CataphractTest's two `units.sha256` files.

Not established: installation, silent launch (G0/S1) and Cataphract presentation in game.

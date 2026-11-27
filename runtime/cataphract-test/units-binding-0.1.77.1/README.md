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

# ByzantinePreview 0.1.18.8: cold-session diagnostics and read paths

Built on 0.1.18.7 (`49c65051`) on `claude/preview-01188-cold-20261203` (`28869000`); DLL `CCEBB87A...` replaces
`5EE023CF...`. Same shared changes as ByzantineUnits 0.1.77.8: every `lock (engineLock)` in the Preview route classes is
`using (EngineScope.Enter(engineLock))` (engine-wait and engine-hold rows), `prefetch-wait` rows, and the first-use
fallback that waits for pending background reads. When map-editor mode opens, the default Hoplite's and the Bay Border
Rider's first-use page files are read once on a low-priority background thread. Record:
`runtime/units/recipes/0.1.77.8-cold/README.md`.

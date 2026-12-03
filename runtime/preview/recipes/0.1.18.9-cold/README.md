# ByzantinePreview 0.1.18.9: cold-session diagnostics and read paths, on PRV-05

Built on 0.1.18.8 PRV-05 (`d6115c35`, Hoplite special-victim kill cue, inert under the sound quarantine) on
`claude/preview-01189-cold-20261203` (`1f75953b`); DLL `A11694CE...` replaces the installed 0.1.18.7 `5EE023CF...`. It
carries PRV-05 and, through it, 0.1.18.1 to 0.1.18.8.

The same shared changes as ByzantineUnits 0.1.77.8: every `lock (engineLock)` in the Preview route classes is
`using (EngineScope.Enter(engineLock))` (engine-wait and engine-hold rows), `prefetch-wait` rows, and the first-use
fallback that waits for pending background reads. When map-editor mode opens, the default Hoplite's and the Bay Border
Rider's first-use page files are read once on a low-priority background thread.

Checks:
- Two builds identical. AbiCheck PASS (the pre-existing warning only).
- ParityGate against the earlier, unstaged cold build 0.1.18.8 (`28869000`, `CCEBB87A`): only PRV-05's
  `SpearKillMix.AcceptsCueTile` and `SpearKillAudioRoute.OnSound` and the version members.
- spear-audio-checks PASS, including the 23 PRV-05 kill-cue tile cases.
- First-use checks 43/43 with ByzantineUnits 0.1.77.8.

Record: `runtime/units/recipes/0.1.77.8-cold/README.md`. (`0.1.18.8-cold/` described that superseded build, whose
number belonged to PRV-05.)

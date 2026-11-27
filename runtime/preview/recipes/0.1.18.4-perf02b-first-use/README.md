# ByzantinePreview 0.1.18.4: PERF-02b first-use art pages over frames

Built on 0.1.18.3 (`6c81fc5b`: APIShared identities; carries the 0.1.18.2 prefetch and the 0.1.18.1 voice route) on
branch `claude/preview-01184-perf02b-first-use-20261127` (`897e3210`); DLL `B7B062C2...` replaces `60AF9D20...`.
The Preview half of PERF-02b: a Hoplite, Border Rider, Lord or editor cursor that has not shown preview art yet keeps
its stock frame while its page realizes (background read, one texture upload per Unity frame shared with
ByzantineUnits); renderers already showing preview art stay synchronous. `[Performance] FirstUseArtBudget = false`
restores 0.1.18.3. Staged with Units 0.1.77.3 and CataphractTest 0.1.1.3. Attribution, design, estimate and checks:
`runtime/units/recipes/0.1.77.3-perf02b-first-use/README.md`. The 0.1.19 candidate is not carried forward.

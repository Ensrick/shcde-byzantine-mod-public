# ByzantinePreview 0.1.18.7: PERF-02e page buffers reused by size class; newest prefetches first

Built on 0.1.18.6 (`d70b11d6`) on `claude/preview-01187-perf02e-20261127` (`49c65051`); DLL `5EE023CF...` replaces
`A9ECD7B8...`. Same shared loader change as ByzantineUnits 0.1.77.6: a page file reuses the smallest free buffer at
least its length and only its own length is hashed, checked and uploaded; pages prefetched for a unit just armed or
tagged are realized first. The shared FramePhases gains a Units-only collector-mode row (Preview writes none).
Record: `runtime/units/recipes/0.1.77.6-perf02e/README.md`.

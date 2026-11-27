# ByzantinePreview 0.1.18.6: PERF-02d editor cursor never stock; page buffers reused

Built on 0.1.18.5 (`9f9da025`) on `claude/preview-01186-perf02d-20261127` (`d70b11d6`); DLL `A9ECD7B8...` replaces
`84422C6C...`. The editor cursor never defers; the Hoplite and Border Rider ghost pages are queued when the editor menu
opens; same shared page-buffer reuse and `alloc_bytes` rows as ByzantineUnits 0.1.77.5. Record:
`runtime/units/recipes/0.1.77.5-perf02d/README.md`.

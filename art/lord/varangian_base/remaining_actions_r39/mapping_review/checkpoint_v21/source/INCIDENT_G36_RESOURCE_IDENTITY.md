# G36 resource identity startup refusal

The exact V12 observer did not run. The G36 startup5 R3 wrapper launched
owned Blender PID 28208 at 2026-10-14T01:55:18.9618681Z, then its immediate
`.NET Process.Path` lookup returned an empty path. `GetFullPath` refused;
the cleanup path stopped the child. It exited -1 after 0.2009709 seconds.
No native phases, keys, candidate or source save were produced.

The unchanged actual receipt and empty stdout/stderr remain in
`D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review/native_overhead_v12_startup5_r3/`.
The fresh startup sample was 6,563,061,760 bytes. Resource acceptance was
false, owned identity was not established, and cleanup_error was null.
The protected original source retained SHA
`33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04`.

The R3 lifecycle fixture had passed but did not emulate early Windows
main-module initialization. That fixture therefore did not prove actual
executable identity at process startup. Preserve the original R3 wrapper,
freeze and failure. Do not add another PowerShell ownership implementation.

The separate Python dispatcher reuses the previously exercised Windows
retained-Popen monitor in `cloth_pipeline/dispatch_v5/owned_process.py`,
unchanged at SHA
`8ec262d2f5b94e98a6966b57a8ab84dfd634af701ea97bdd4e2b372e83ccc800`.
Its executable identity query uses `QueryFullProcessImageNameW` on the
original Popen process handle instead of `.NET Process.Path`. The caller
waits up to 300 seconds for 5 GiB sustained for 15 seconds, resets that
window after a startup dip, validates frozen inputs, and samples again
immediately before Popen. No retry is permitted after an actual child exists.
The original live 2 GiB reserve, 600-second owned-child bound, BelowNormal
priority, two threads and explicit clean final resource outcome remain.

Controlled caller regressions cover startup dips, timeout, resource refusal
and complete-output requirements; independent source review found no caller
blockers. These are not actual Windows/native acceptance. The new dispatcher
is unlaunched, pending a fresh exclusive root grant. The exact V12 observer,
model, controls, human limits, source fists and all geometry gates are unchanged.

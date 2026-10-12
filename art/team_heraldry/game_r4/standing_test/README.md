# Standing/idle color test

Author scope: "Standing/idle color test first". Temporary color review,
provisional until the author tests the installed bytes. No animation approval
is superseded. Idles are held at the first approved source pose; movement,
combat, digging/filling, climbing, Cheer and death banks stay unchanged.

111 gold and65 white source groups cover1408 native projections: Hoplite six
patterns/two beard choices/two idles; Sentinel seven patterns/two idles;
Vanguard nine patterns/two shield shapes/four idle kits; Icon Bearer idle.
The original751 asset files and143 track tables remain read-only.

Runtime is a scoped graft into actual installed Preview0.1.9, Units0.1.68
and IconController0.1.7. Planned versions:0.1.10,0.1.69,0.1.8; helper0.1.0.
The graft verifies every unrelated method, type layout, field, resource and
assembly reference, and existing native hooks. It adds only managed atlas
capture and final output callbacks; no native memory access or hooks.

Production-source checks simulate Unity image upload/object lifetime. They
exercise source-hash/carrier/idle isolation, all eight facings, mask/pivot/PPU,
cutoff/fade, ownership-color changes, repeat refresh and the actual Icon Bearer
95% scaling source. They cannot prove Mono activation or native rendered
pixels. Read-only installed BepInEx resolver inspection confirms recursive
plugin-folder assembly resolution; its live execution remains author QA.

Actual Preview/Units atlas owners have no Dispose and persist for the process.
The helper follows that lifetime, prunes destroyed owners during capture,
and uses the actual private Icon art Dispose callback. It does not invent a
cleanup method. All clone ownership is internal; shared originals stay intact.

Self-review by Sol, October12: source approvals preserved; exact hash/name/slot
scope; stock/non-idle pass-through; source-only artwork changes; paired native
mask/crop/pivot; no native writes; unrelated compiled-method preservation;
bounded failure/assignment diagnostics; isolated committed builds; dependency,
closed-game/lock/rollback/whole-install ABI/readback gates. Remaining live
uncertainty: helper activation, final screen output/overwrites and author color
judgment. This is a self-audit, not an independent review or acceptance.

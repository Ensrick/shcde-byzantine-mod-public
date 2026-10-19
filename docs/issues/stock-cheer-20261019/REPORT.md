<!-- byzantine-defect: E-02 -->
# Stock developer Cheer native selection

State: SOURCE CORRECTED / OPEN; not installed or accepted. This maintained
report describes the proposed source admission. E-02 and H-08 still require
integration and the author's visible timing, facing and interruption verdict.

The stock draw path used the shared private-art selector's coordinates while
loading actual native sprites. Archer stock lookups now add three slots and
Knight stock lookups add one, preserving their private replacement remaps.
Archer sitting idle slots 704–714 and odd Knight idle slots 1200–1207 are also
eligible. Spearman, Swordsman, Maceman and Arabian Swordsman keep their existing
slot formulas. `EditorCheerSequence` and `SlotRemap` are unchanged.

Ordinary troops do not populate `Chimp.rotation8TargetFacing`; the managed
game uses it for siege rotation. Stock Cheer instead reads a live, alive,
untagged unit of the matching carrier under the existing engine lock. Its
global ID is pinned only after the final stock sprite assignment. The named
SE `r_Direction` field already contains camera-relative direction: exact
official SE 2.14.3 metadata places it at GameUnit +0x50 and the unit array at
manager +0x65C, matching the native +0x6AC field. It must not be rotated twice.

Invalid or lost stock context restores an owned cheer through the latest
recorded native request once, then stops queueing invalid unowned stock
paints. A separate expiry edge is corrected too: a native/private paint may
display Cheer before its first refresh, so a first refresh arriving after
3.5 seconds must replay the native request even if the remembered step is
still −1. One stack boolean permits that final pass without another per-frame
allocation. Private slot, art, timing and eligibility policies remain intact.

This remains a 140-update, 40-Hz, 3.5-second visual audition. It does not write
AI state, orders, simulation timers, stats, save data or sound. It deliberately
does not reproduce full native Archer 155-entry, Knight 36-entry or Arabian
Swordsman 96-entry timelines. Existing short phase choices remain explicit.

## Offline evidence

The private source and proof packet is
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/stock-cheer/native-stock-selector-1/FINAL_HANDOFF.json`.
The exact old and proposed `TryDrawStockCheer`, `RefreshCheer` and context
methods were extracted verbatim into a controlled fixture. The final proposed
source passes 1,877,258 checks; the old selected methods fail 11 groups. The
grid covers every supported native idle slot, eight directions, four camera
rotations and every audition update. Negative cases include stale generations,
wrong carriers, dead units, absent contexts, foreign sprites, cursor exclusion,
lost ownership, stop and delayed expiry. A failed first candidate expiry run
is preserved. An independent reviewer checked source, exact snippets and
recorded results without executing the fixture.

The existing UnitsChecks project also compiled with zero warnings/errors and
60 captured inputs unchanged. Only its actual `CheckEditorCheer` family ran:
the two prior checks and the new independent native-coordinate check passed.
Shared Program/project edits are narrow additions, preserving concurrent
EditorPixie checks. This is not a full plugin build or a whole-suite verdict.

The fixture supplies declared Unity, clock, binding, native-unit storage/API,
tag lookup, sprite lookup and native paint-record doubles. It does not execute
the whole paint hook, plugin initializer, menu, scheduler, real native memory,
real sprites/materials or Unity. Generation protection starts with the first
successful stock draw; actual spawn/remove/rebind integration remains open.

Native authority is CrusaderDE.dll SHA-256
`fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2`.
The retained native decompile and current managed game metadata are pinned in
the packet. All 89 update-table pointers and selected official SE enum names
match; the 13 military victory-state handlers match the prior bounded audit.
Individual physical sprite metadata was reused only for GM195. Declared group
ranges and controlled dictionaries do not establish every real slot or pixel.

## Remaining stock coverage

The six Units routes are Archer, Spearman, Swordsman, Maceman, Knight and
Arabian Swordsman. Preview's Pikeman is the seventh mapped route and requires
a separate stock-only correction: its draw gate excludes idle 222–253 and it
also reads the siege-only facing field. This Units change does not edit Preview
or any private Hoplite art, timing or ladder behavior.

Of the 13 native victory-state troops, Arabian Archer remains unmapped: its
876–900 victory slots overlap shooting slots 840–935, so appearance and policy
cannot be inferred from the table alone. Camel Lancer, Eunuch, Skirmisher,
Sapper and Demolisher only replay idle art in their native victory states.
The pinned military audit finds no victory state for Crossbowman, Ladderman,
Engineer, Monk, Tunneler, Slave, Slinger, Assassin, Horse Archer, Fire Thrower,
Healer, Ambusher, Heavy Camel or the eight siege engines. New visible gestures
for those carriers need a separate author decision; this source correction
does not make literally every stock troop cheer.

Committed provider build, ABI/coexistence, installation and actual editor
acceptance remain pending. No runtime DLL, game file, configuration, art,
dialogue or balance changed during this private qualification.

## Earlier GM195 correction

Commit `4d806184` added Arabian Swordsman idle 320–335 to native victory
304–319. The table at RVA 0x330500 repeats a 32-pose motif three times. Its
28-pose audition removes four redundant opening phase-1 holds and preserves
all later phase changes and the terminal pose. The prior maintained old/new
selector proof checked 17,920 supported combinations, 29,061 refusals and
430,080 protected responses. This newer stock-path correction preserves it.

# Sentinel arrow-death live report, 2026-10-11

Author: "Somehow the Sentinel in-game dying to arrow doesn't seem to have an
arrow in him on death, possibly missing blood too." Clarification: "Backward
with bow". **Open live defect; no correction or acceptance claimed.** The
approved R57 motion and attachments remain unchanged.

The actual installed Units0.1.68 assembly and the complete Sentinel bank were
captured with the existing session log before any game write. All70 preserved
files matched before/copy/after hashes. Evidence lives at
`D:/CodexArtWork/team-heraldry-game-r4/sentinel_death`.

The installed final arrow-death sprites contain the chest arrow and red blood
pool in all seven shield banks/eight facings. First/middle/final death and the
separate melee/bloodless blocks were extracted directly from the installed
atlas, using the actual bottom-left frame rectangles, and visually inspected.
Blood appears only in phase24 in the approved source. This establishes asset
presence, not visibility in the author's running game.

The actual compiled installed SlotRemap, SentinelSlots, SentinelMeleeAnimation
and SentinelRangedAnimation were invoked in7000 cases: all24 phases plus corpse,
seven pattern banks/eight facings, states111/113/114/115/116, entering from an
initialized shot with a living ranged target. Every case retained its native
death phase and correct shield bank. Native identity/state reads, hook activation,
Mono lifecycle, material clipping and final rendered output are outside this
fixture. There is no baseline RED reproducer of the reported live symptom yet.

The R4 candidate observes the final sprite/material assignment at phases1/13/24
of the Sentinel arrow block. It records requested/selected slot, facing/bank,
foot clipping, actual shader cutoff, fade/renderer alpha, rect and PPU. It logs
at most64 deduplicated session lines, performs no pixel capture or native
reads/writes, and changes no output. Marker: `sentinel-death-r4`. Absence of an
observation remains unknown. This observer is **INSTALLED2026-10-12 in
Units0.1.69**, source `b2764241ce0b`, with the standing-color test. Its7000
compiled selector cases pass on the exact candidate. No death art/motion changes
or live symptom correction are claimed.

Acceptance requires an installed-version trace and the author's confirmation
that the backward bow death shows its arrow and final blood. Keep source
approvals, native timing/corpse fade, all other deaths/actions, stock identity,
sound quarantine and other units intact. Diagnosis of clipping, selection or
visibility remains open; no speculative motion/arrow/blood edit has been made.

<!-- byzantine-defect: V-15 -->
## Report

**CRITICAL (author, 2026-10-12).** "Despite repeated attempts, the new Vanguard graphics are incomplete in-game and
mixed with the old ones. This has resulted in low quality jarring differences in sprite animations depending on the
animation. Despite about 12 attempts to fix this, the issue remains, indicating some possible combination of an
architectural and engineering failure, failed standards and documentation, or willfully ignoring instructions."

Latest verdict before this report, R138 / Units 0.1.66 (2026-10-11): "turns into the old model when throwing
javelins... also... attack animations... death animation is still the old death animation".

## What the installed game draws (Units 0.1.71, frames.tsv, decompile, author log 2026-10-12 19:06)

| Art | Actions (slot ranges) |
|---|---|
| Current (R135 appearance, R138 export, 2026-10-10) | walk and run, both kits (0-511); thrust 512-639; overhead 640-767; passing cut 3200-3327; dig/fill 768-887; cheer 3328-3551; idles |
| Overridden | every idle range is replaced on screen by the TeamHeraldry R4 colour test, held at one pose (log: scope=idle-only) |
| Legacy look 2 (base pages 0/1, 2026-09-28), silently filled into all 18 shield banks | climb 888-983; throw 1496-1751 (log baseBankReuse=true); arrow death 1752-1943; backward death 1944-2135; forward death 2172-2363; ladder fall 2364-2427 (waived) |
| Stock | javelin projectile (no body_javelin installed); any null slot |

Measured gap: 16,704 required keys (18 banks x 928) resolve to legacy art (art/vanguard/game_ready_r139/AUDIT.md,
coverage_red.json). Approved but never exported: climb R94, arrow death R95-R97, melee/forward deaths R98/R99, throw
R111-R113; all predate the R125-R134 appearance and need it re-applied. The "old melee" report is unexplained: every
melee key is current (lead: a close-range throw read as melee).

## Attempts

15 Vanguard art rounds since 2026-09-26 (9 wrote pixels to the game, 1 rolled back, 1 gait-only, 4 staged only). Since
2026-10-08: R122 (0.1.56, melee and cheer only; FAILED "It was the old one"), R123 staged, R124 (0.1.60, gait/idle; "looks
good" but no painted shield, runs instead of walking), R125/R135/R137 staged, R138 (0.1.66, FAILED as quoted above),
R139 (0.1.67, gait only), TeamHeraldry R4 (0.1.69, idle colour test). Full table with citations:
[EVIDENCE.md](EVIDENCE.md).

## Why it keeps failing (cited causes)

- Architecture: sparse overlays with silent legacy fill. UnitsPlugin.Load copies base FrameArt into every null
  overlay slot (r137 UnitsPlugin.cs:220-225; installed 0.1.71); HasFrameAt cannot tell current from legacy. Four art
  sources reach the screen with no single owner. Installed routing lives only in round folders and IL deltas.
- Engineering: scope inherited instead of derived (R135 prepare.py asserts 12 groups; approved throw/death/climb never
  entered an export queue). Gates prove preservation, not coverage (R138 verify_package.py; 407 checks passed). The
  coverage audit (audit_coverage.py, RED) is not wired into guarded_install.py or preinstall_gates.py. The R123 failure
  review named the cause, then its own matrix kept dig/climb/throw/death legacy.
- Standards/documentation: no machine-readable coverage manifest; GAME_STATE_CHECKLIST.md is prose; approved_art.json
  stale; art/ART_PROCESS.md rule 8 (render the whole unit once) not applied; trackers stale (V-01, V-03, GitHub #9).
- Communication: R122 shipped melee and cheer only and its install notice omitted the retained legacy actions; R138's
  scope cut was disclosed 16 hours after the author said "I think that covers everything now". The default-walk
  instruction (2026-10-09) was not implemented in R138 ("I've said this probably about 7 or 8 times now"). No evidence
  supports intent; recorded as failures to carry out and disclose agreed scope.

## Acceptance

1. One machine-readable coverage manifest (art/vanguard/COVERAGE.json) maps every reachable native slot range of every
   bank (base + 18 shields, both kits, private and idle slots, projectile) to action, approval, appearance version and
   export receipt, or an author waiver with quote and date. READMEs, QA lists and install notices are generated from it.
2. A coverage gate checks provenance on the candidate and on installed bytes, is wired into guarded_install.py and
   preinstall_gates.py, and refuses install if any reachable slot resolves to legacy or stock art without a waiver.
   Target: 16,704 -> 0.
3. No silent fill: the loader logs per-bank filled/legacy/stock counts at startup and the provenance of each action's
   first draw (uncapped, deduplicated per action).
4. Every install notice's first line lists any action still legacy or stock; the author OKs a non-empty list first.
5. A whole-unit sheet (every action x 8 facings x both shield shapes) rendered from installed bytes before review.
6. The fix must not worsen PERF-02.
7. Closes only when the author confirms in game that every action shows the current model.

The same manifest and gate apply to U-BOR-06 and any unit on the overlay loader. Related: U-VAN-07, U-VAN-11, PERF-02.

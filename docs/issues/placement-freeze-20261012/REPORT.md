<!-- byzantine-defect: PERF-02 -->
## Report

**CRITICAL (author, 2026-10-12).** "Placing certain units such as the Vanguard causes a massive freeze and delay that
lasts for a couple seconds. In a game where you may produce hundreds of a type of unit, this is unacceptable."

## Evidence (author session 2026-10-12 19:06-19:11 CDT, Units 0.1.71)

Preserved: `_work/critical-20261012/evidence-1906/` (LogOutput.log sha256 215198668d55..., Player.log 318a2be1...).
Installed ByzantineUnits.dll sha256 178aedb3bfcd... (receipt runtime/startup-hash-20261012/INSTALL.json); version
strings in info.json and the log disagree, so cite the hash.

- Vanguard: the first 7 placements (units 8-14, player 1) were each followed by a main-thread realization of a different
  shield bank's page 0: 832, 910, 840, 840, 834, 874, 869 ms (LogOutput lines 1340-1499), 5,999 ms total. Six page 1
  realizations (251-334 ms, 1,681 ms total) followed on first movement.
- Fire Siphoner: page 1 (514 ms) on first placement, page 0 (711 ms) after the 7th.
- Realization notices stop after 16 (DeferredArt.cs `readyNotices++ >= 16`), so later stalls are unlogged. The Icon
  Bearer heartbeat (fires once 10 s have passed, main thread) shows a further gap of at least 0.587 s at 19:10:47.9,
  after the cap.

## Second author session (2026-10-12 20:43-21:33 CDT, same installed bytes)

Preserved: `_work/critical-20261012/evidence-2043/` (LogOutput.log sha256 0ADBC14B..., Player.log C72A940D...; clean
quit 21:33:37, no game crash dump). Units 178aedb3 and Preview 4f4908f8 unchanged since the 19:06 session. Editor
placements logged: Varangian 67, Fire Siphoner 20, Vanguard 16, Sentinel 7, Icon Bearer 2, plus Hoplites (Preview).

| Art realized on the main thread (log line) | elapsed_ms | Total |
|---|---|---|
| Vanguard page 0, 6 shield banks (1492-1577) | 1463, 1330, 1417, 1394, 1600, 1392 | 8,596 |
| Vanguard page 1, 3 banks (1596-1609) | 384, 358, 326 | 1,068 |
| Sentinel pages 2, 21, 1, 0, 18, 17 (1655-1676) | 890, 878, 794, 816, 839, 799 | 5,016 |
| Icon Bearer page 0 (1181) | 748 | 748 |
| Hoplite (Preview) body page 0, 6 banks (1850-1901) | 1274, 1238, 1109, 1327, 1399, 1367 | 7,714 |
| Hoplite alert/rest/run pages (1852-1916) | 93-167 each | - |

- Each Vanguard page 0 took 1.33-1.60 s here against 0.83-0.91 s at 19:06 on the same bytes; the cause of the
  difference is not established.
- PERF-02 is not Vanguard-only: Sentinel, Icon Bearer and Preview's Hoplite stall the same way.
- Both notice caps were hit (Units and Preview each stop after 16, `reads=32`), so later realizations are unlogged.
- Decoded art kept resident, as each plugin estimates it after its 16 logged pages: Units 1,845,493,760 bytes, Preview
  957,087,744 bytes. A Vanguard page 0 adds about 131.6 MB.
- Diagnostic gaps: the label leaves out the bank (all Vanguard shield banks log as `Vanguard_body_skirmisher_page0`),
  realization lines carry no timestamp, and there is no per-stage split.

## Mechanism (from installed code)

Units 0.1.70 (installed 2026-10-12 14:01, PERF-01 startup fix, commit 2acfd54b "Defer troop artwork allocation until
first use") moved all troop art decoding from startup to first use. `DeferredArt.EnsureFrame` reads, hashes and
`LoadImage`-decodes the colour and mask PNGs (20-21 MB per Vanguard page 0) on the main thread, then creates materials.
The Vanguard has 18 shield banks (R138, installed 2026-10-10) chosen per placement from a shuffled per-player bag, so
successive placements hit unloaded banks. Pages are kept for the session. Before 0.1.70, all 520 PNG references were
decoded at startup (PERF-01's 3-minute launch).

Leads, not established: TeamHeraldry hashes each texture twice more (managed SHA-256); GPU upload on the render
thread is outside the stopwatch; first throw/death loads the 6-page legacy base bank; GC from 15-21 MB allocations.
The BC7/DDS work (runtime/troop-dds-20261012) is not installed and keeps load-on-first-use.

## Required diagnostics

Uncapped realization logging; per-stage stopwatch inside EnsureFrame (read, hash, decode colour, decode mask, capture,
materials, upload); a frame logger for every frame over 100 ms with UTC and `Time.unscaledDeltaTime`; per placement:
unit type, player, bank. Same coverage for paid Garrison recruitment.

## Acceptance

1. Fresh launch, Map Editor: place 25+ Vanguards quickly for 2+ players and 10 each of every Byzantine unit; no visible
   freeze on placement, first move, first throw, first death or first climb.
2. The same for paid Garrison recruitment in a skirmish.
3. The uncapped log of that run shows no Byzantine-art frame over the agreed threshold (proposed 100 ms; author to
   confirm).
4. No PERF-01 regression (startup, memory).
5. Installed under the lock with a receipt; closes only on the author's in-game ACCEPTED.

Full evidence: [EVIDENCE.md](../vanguard-legacy-art-20261012/EVIDENCE.md). Related: PERF-01 / #60 (startup), V-15 (same 18-bank art architecture), DDS work (Codex).

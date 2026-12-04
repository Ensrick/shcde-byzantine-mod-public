# Changelog
## 0.2.0 (2026-10-28, candidate)

Expand the accepted Cataphract appearance to six horses, twenty-three shield
designs, matching lamellar/scale rider and horse armor, steel/fire-gilded finishes,
and both weapons. Assign balanced saved appearance bags at recruitment, preserve
existing first-test units, and compose native source parts through bounded worker
and texture caches. Retain the approved seventeen actions, team fields, shadows,
gameplay, sound and first-test fallback. Full export, guarded upgrade, actual
native launch and author acceptance are required before this becomes a release.


## 0.1.1.12 (2026-12-03, main reconciled with the installed line; Sol's main-only fixes; Units 0.1.77.11 binding; built from main b43f167e, DLL 3DB60705, installed 18:46, receipt 20261203-184655)

- Main now holds the installed lineage: 0.1.1.11 (`d86ac3c2`) plus the six CataphractTest commits that existed only on
  main: fa54d4a5a (PNG pair cleanup on a failed read, page capacity), 8ce25c614 (action literals without per-call
  strings), ec26a1fe0 (capped camera-diagnostic formatting), 0b51fc99c (clock retention without repeated allocation; its
  warm-trim part is covered by 0.1.1.11's port), 6671c9a3d (bounded diagnostic history) and 2d892bddc (typed camera
  sample keys). Codex's deferred-page draw path, pending-action trim and HasArt skip are kept.
- Shared sources: DdsTexture is the Units/Preview line's (0.1.77.10 / 0.1.18.12), its two classes made `partial`;
  Codex's ready-only hand-off (`TryTakePrefetched`, `TryTakeReady`) moved into this plugin's `src/DdsReadyHandOff.cs`
  (CAT_DDS only), so the other DDS owners compile their installed loader code. FirstUseBudget is the line's newest (this plugin uses only its constants,
  `TryConsume`, `Consume` and `MaxWaitFrames`). Record: `runtime/units/recipes/0.1.77.11-main-reconcile/README.md`.
- `UnitsBridge` accepts, under the unchanged 0.1.77 file pin, exactly Units 0.1.77.1 to 0.1.77.11 (`6b064b9a`, built
  from main 39b94c59).

## 0.1.1.11 (2026-12-03, Codex trim-snapshot fold and Units 0.1.77.10 binding, installed 18:07, receipt 20261203-180731)

- Built from `claude/cataphract-011111-codex-fold-20261203` (`d86ac3c2`, DLL `32B94A2F`) on 0.1.1.10 (`44bdd559`).
- Codex 737bf99a7 (made on 0.1.1.7), ported onto 0.1.1.8's deferred pages: the bank builds the active-action snapshot only
  when resident plus pending bytes exceed the 384 MiB budget; the eviction itself is unchanged, and the active set still
  includes each binding's pending action. Its WarmTrimDemand check is in dds-checks. The resident and pending byte totals
  are plain checked loops: the first port kept 0.1.1.8's LINQ `Sum`, whose boxed enumerator failed that check.
- `UnitsBridge` accepts, under the unchanged 0.1.77 file pin, exactly Units 0.1.77.1 to 0.1.77.10 (`0b9ac789`).
- Not folded: 398ce0477 (the same change on the main base), 165297d4f (full-variants-v1 only, not in this DLL),
  6413fca09 (admits a Codex Units build never staged). Record: `runtime/units/recipes/0.1.77.10-codex-fold/README.md`.

## 0.1.1.10 (2026-12-03, Units 0.1.77.9 dependency binding, installed 17:17, receipt 20261203-171738)

Requalify 0.1.1.9 (c61935e5) for ByzantineUnits 0.1.77.9 (`993cdcf6`), built on side branch
`claude/cataphract-011110-units-binding-20261203` (44bdd559); main's source is unchanged. `UnitsBridge` accepts, under
the unchanged 0.1.77 file pin, exactly 0.1.77.1 to 0.1.77.9. Evidence: `units-binding-0.1.77.1/checks-output-0.1.1.10*.txt`
(26/26 each) and `lifecycle-regression-0.1.1.10.txt`.

## 0.1.1.9 (2026-12-03, Units 0.1.77.8 dependency binding on Codex's 0.1.1.8, installed 16:44, receipt 20261203-164431)

Requalify Codex's 0.1.1.8 (CAT-PERF-01, `ffd5f61c`, installed 2026-12-03, receipt 20261203-154433; its own record is on
that commit) for ByzantineUnits 0.1.77.8 (`cd98444f`), built on side branch
`claude/cataphract-01119-units-binding-20261203` (c61935e5 on ffd5f61c); main's source is unchanged. `UnitsBridge`
accepts, under the unchanged 0.1.77 file pin, exactly 0.1.77.1 to 0.1.77.8; nothing else changes. Evidence:
`units-binding-0.1.77.1/checks-output-0.1.1.9*.txt` (26/26 each) and `lifecycle-regression-0.1.1.9.txt`.

## 0.1.1.8 (2026-11-30, CAT-PERF-01 candidate; not installed)

Read and verify first-use DDS pages on the bounded background workers; reuse
logical-length page buffers and share the Units/Preview upload-frame budget.
Publish a colour/mask pair atomically, retaining the previous Cataphract frame
while its next page waits. Owner/team palette, transparency and foot cutoff
continue to follow the current native request during that wait. Pending live
units and editor ghosts retry through the existing driver. More than45frames of
budget starvation permits one ready Cataphract texture upload; no synchronous
read/hash or second Cataphract upload is introduced in that frame.

The accepted17-action first-test bank, DDS/metadata hashes, team masks, source
motion, saved identities/weapons and exact Units0.1.77–0.1.77.7 binding remain.
This is loader work, separate from the held full-cosmetic export. Managed bank
and real Runtime boundary regressions plus a genuine installed-dependency
production compile are required; actual silent S1 performance/ABI/coexistence,
installation/rollback and author visual acceptance remain pending. No frame-time
improvement or complete cosmetic bank is claimed by source qualification.

## 0.1.1.7 (2026-11-27, Units 0.1.77.7 dependency binding, installed, receipt 20261127-174318)

Requalify 0.1.1.6 for ByzantineUnits 0.1.77.7 (editor tab click rows, `85bdccda`), built on side branch
`claude/cataphract-01117-units-binding-20261127` (635ab2ac on 0.1.1.6 696897f8); main's source is unchanged.
`UnitsBridge` accepts, under the unchanged 0.1.77 file pin, exactly 0.1.77.1 to 0.1.77.7. Evidence:
`units-binding-0.1.77.1/checks-output-0.1.1.7*.txt` (26/26 each) and `lifecycle-regression-0.1.1.7.txt`.

## 0.1.1.6 (2026-11-27, Units 0.1.77.6 dependency binding, installed 17:25, receipt 20261127-172508)

Requalify 0.1.1.5 for ByzantineUnits 0.1.77.6 (PERF-02e, `3597deee`), built on side branch
`claude/cataphract-01116-units-binding-20261127` (696897f8 on 0.1.1.5 f613ade6); main's source is unchanged.
`UnitsBridge` accepts, under the unchanged 0.1.77 file pin, exactly 0.1.77.1 to 0.1.77.6. Evidence:
`units-binding-0.1.77.1/checks-output-0.1.1.6*.txt` (26/26 each) and `lifecycle-regression-0.1.1.6.txt`.

## 0.1.1.5 (2026-11-27, Units 0.1.77.5 dependency binding, installed 16:11, receipt 20261127-161116)

Requalify 0.1.1.4 for ByzantineUnits 0.1.77.5 (PERF-02d, `dc9174e8`), built on side branch
`claude/cataphract-01115-units-binding-20261127` (f613ade6 on 0.1.1.4 ebb72a5d); main's source is unchanged.
`UnitsBridge` accepts, under the unchanged 0.1.77 file pin, exactly 0.1.77.1 to 0.1.77.5. Evidence:
`units-binding-0.1.77.1/checks-output-0.1.1.5*.txt` (26/26 each) and `lifecycle-regression-0.1.1.5.txt`.

## 0.1.1.4 (2026-11-27, Units 0.1.77.4 dependency binding, installed)

Requalify 0.1.1.3 for ByzantineUnits 0.1.77.4 (PERF-02c frame-phase rows, `42fe5134`), built on side branch
`claude/cataphract-01114-units-binding-20261127` (ebb72a5d on 0.1.1.3 d5d505bd); main's source is unchanged.
`UnitsBridge` accepts, under the unchanged 0.1.77 file pin, exactly 0.1.77.1 to 0.1.77.4. Evidence:
`units-binding-0.1.77.1/checks-output-0.1.1.4*.txt` (26/26 each) and `lifecycle-regression-0.1.1.4.txt`.

## 0.1.1.3 (2026-11-27, Units 0.1.77.3 dependency binding, installed)

Requalify 0.1.1.2 for ByzantineUnits 0.1.77.3 (PERF-02b, `28e13b34`), built on side branch
`claude/cataphract-01113-units-binding-20261127` (d5d505bd on 0.1.1.2 4069f815); main's source is unchanged.
`UnitsBridge` accepts, under the unchanged 0.1.77 file pin, exactly 0.1.77.1, 0.1.77.2 and 0.1.77.3. Units 0.1.77.3
adds a field to `UnitSprites/Binding` for its own use; the check now compares that type by the two fields the bridge
reads (UnitId, Chimp) and lists added members. Evidence: `units-binding-0.1.77.1/checks-output-0.1.1.3*.txt` (26/26
each) and `lifecycle-regression-0.1.1.3.txt`.

## 0.1.1.2 (2026-11-27, Units 0.1.77.2 dependency binding, installed 14:43)

Requalify 0.1.1.1 for ByzantineUnits 0.1.77.2 (APIShared exact identities, `c1eca5d8`), built on side branch
`claude/cataphract-01112-units-binding-20261127` (4069f815 on 0.1.1.1 f5c59e5f); main's source is unchanged.
`UnitsBridge` now accepts, under the unchanged 0.1.77 file pin, exactly 0.1.77.1 (`9b16af35`) and 0.1.77.2
(`c1eca5d8`), so either Units rollback step keeps the Cataphracts. Every Units member this plugin references or binds
by name is unchanged between 0.1.77 and 0.1.77.2. No art or metadata change. Evidence:
`units-binding-0.1.77.1/checks-output-0.1.1.2.txt` (24/24) and `lifecycle-regression-0.1.1.2.txt`.

## 0.1.1.1 (2026-11-27, Units 0.1.77.1 dependency binding, staged, not installed)

Requalify the installed 0.1.1 (source 23010213) for ByzantineUnits 0.1.77.1 (PERF-02 page prefetch), built on side
branch `claude/cataphract-01111-units-binding-20261127` (f5c59e5f); main's source is unchanged. The art banks bind
`units.sha256` into their closed source inventory, so the pin file stays at 0.1.77 and no art or metadata file
changes; `UnitsBridge` accepts exactly one more Units DLL when the file pin is 0.1.77: the requalified 0.1.77.1
(`9b16af35`). Every Units member this plugin references or binds by name is unchanged between the two; any other
Units build is still refused. Evidence: `units-binding-0.1.77.1/README.md`.

## 0.1.1 (2026-11-03, candidate; offline qualified)

Add lazy BC7 DDS pages with checks bound to the accepted first-test source,
frame layout and native team-colour policy. Retain both weapons, all seventeen
actions, 12,032 facing/pose records and 106 colour/mask page pairs. Stage the
closed DDS bank in sibling `art_dds`; preserve the accepted PNG `art` bank and
use the maintained transaction and rollback for the DLL/metadata upgrade.

Full conversion, 278 managed boundary checks and the shipping build/ABI gates
pass. Installation, silent native launch and page-upload verification, loading
and RAM comparisons, and author acceptance remain pending. The full cosmetic
0.2.0 candidate is separate.

## 0.1.0 (2026-10-22)

First isolated Cataphract art test: one steel-scale/Black-horse/round-flower
appearance, both saved weapon choices, seventeen complete source-time tracks,
all eight facings, native team masks and projected shadows. Preserve approved
motion and the existing shared unit, gameplay and sound packages. Guard exact
saved identity/dependency contracts, lazy-load atlas pages and restore current
native art on cleanup. Committed-source qualification, closed installation and
rollback receipts, and an actual supported silent launch precede author testing.
Full cosmetic pools and author in-game acceptance remain separate work.

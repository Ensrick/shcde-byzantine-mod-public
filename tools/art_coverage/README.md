# tools/art_coverage: which art does every reachable slot actually draw?

Written 2026-10-13 for V-15 ([docs/issues/vanguard-legacy-art-20261012/REPORT.md](../../docs/issues/vanguard-legacy-art-20261012/REPORT.md),
acceptance 1, 2 and 4). The installed Vanguard drew current art for walking and melee and old "look 2" art for
climbing, throwing and dying, because the loader silently fills every empty overlay slot from the base bank and
every earlier gate checked that keys exist, not which bytes they resolve to. This gate checks the bytes, and the
ranges those bytes were registered for. Hardened the same day after an adversarial review (FP-1 to FP-5, RU-1
to RU-6, EV-1 to EV-3; the regression tests carry those names).

Offline and read-only. It never starts the game and never writes into the game folder.

## What it checks

1. **The file view the game will load.** The installed tree under the manifest's `installRoot`, or, with
   `--bundle`, that tree overlaid with exactly what `tools/abi/install_abi_migration.py` would write: every
   `new-files.json` row (target from the bundle `source`, hash-checked as the installer does) and every
   `<Name>.receipt.json` (bundle `<Name>.dll` onto the receipt's input path). Paths are case-insensitive, as on
   Windows: a write onto an existing name in another case replaces that file. A target spelled through a Win32
   alias of the root (8.3 short name such as `BYZANT~2`, a trailing dot or space, `:` stream syntax, a junction)
   is refused, because Windows would write through it while a spelling match would miss it. The bundle format has
   no deletions, so a bundle that shrinks a bank (fewer pages) leaves the old `pageN.png` in place, and the
   loader, and therefore the gate, refuses it.
2. **The banks, with the loader's own rules** (decompile of ByzantineUnits 178aedb3: `Json.Parse`,
   `AtlasManifest.Parse`/`ReadVerified`, `FrameTable.Parse`). `manifest.json` is read with a port of the
   loader's JSON reader (it rejects `NaN`/`Infinity` and nesting deeper than 64) and then with Python's strict
   JSON (duplicate keys). Then: schema, unit and file; `page<i>.png`/`page<i>_m.png` names; every page and mask
   present, the size in the manifest and the SHA-256 in the manifest; no extra `page<N>.png`; `frames.tsv` hash,
   header, 10 columns; numbers read like .NET does (ASCII digits only, white space only U+0009-U+000D and
   U+0020, Int32 range, floats rounded to single precision, non-finite refused, ppu that rounds to 0 refused);
   slot range, alt 0/1, page index, rectangle inside the page, no duplicate key; normal/alternate counts. Overlay
   banks found on disk must be exactly the manifest's list (`expectedOverlayCount`, 18 for the Vanguard). Where
   Python is stricter than the loader (for example the JSON numbers `+1` or `.5`), the gate refuses: fail closed.
3. **Resolution, per bank, per slot, for a normal and an alternate request**, as the installed loader and draw
   hook do it: null overlay slots are filled with the base bank's frame (`fill:
   "base-into-null-overlay-slots"`, decompile :11166-11177), then `Alternate[s] ?? Normal[s]` (:12408). A slot
   takes the worse class of its two requests.
4. **Provenance by bytes and by range, never by page number.** A resolved frame is
   - `current` when ONE `current` provenance source registers both its colour page and its mask (by SHA-256)
     AND lists the slot's range in its `supplies` (for that bank);
   - `legacy` when its colour page is registered by a `legacy` source, or its pixels equal a registered legacy
     page's `pixelFingerprint` (SHA-256 of IHDR plus the decompressed scanlines: a re-save of look-2 pixels with
     new bytes is still look 2);
   - `stock` when the slot resolves to no Byzantine frame (the game draws its own art);
   - `unknown` otherwise: unregistered bytes, or registered bytes serving a range their source does not supply.
     Unknown always fails and can never be waived or accepted (fail closed).
5. **Citations.** Every `path:line` in the manifest is opened and its lines counted. Load-bearing ones must hold
   or the gate refuses (exit 3): `reachEvidence` of every `required: false` range, `banks.evidence`,
   `baseDrawn`/`drawn` evidence when `false`, every provenance `ref`, `supplies.ref` and page `ref`, the
   `approval.ref` of every supplied range, and each waiver's and interim acceptance's `ref`, where the quote must
   appear at the cited lines (white space collapsed, quotation marks folded, JSON escapes read). Other
   citations are listed in the report when missing. Absolute paths are refused anywhere.
6. **Decision.** Only ranges with `required: true`, only banks that are drawn. PASS when no slot is unknown and
   every legacy or stock slot is covered by a permanent waiver or an interim author acceptance for exactly that
   range, bank and class. Otherwise RED.

## Running it

```powershell
py -3 tools/art_coverage/coverage_gate.py --manifest art/vanguard/COVERAGE.json --game <game> --out <report.json>
py -3 tools/art_coverage/coverage_gate.py --manifest art/vanguard/COVERAGE.json --game <game> --bundle <install_bundle> --out <report.json>
py -3 tools/art_coverage/coverage_gate.py --manifest art/vanguard/COVERAGE.json --game <game> --out <report.json> --render art/vanguard/COVERAGE.md
py -3 tools/art_coverage/coverage_gate.py --fingerprint <page.png>     # pixelFingerprint of a legacy page
```

| Exit | Meaning |
|---|---|
| 0 | PASS: nothing un-waived, or everything left is under an interim author acceptance |
| 2 | RED: at least one required slot is legacy or stock without a waiver/acceptance, or unknown |
| 3 | REFUSED: invalid manifest (schema, ranges not tiling 0..maxSlot, a waiver on an inexact range, an unreachable range without evidence, a current source without `supplies` or supplying a range whose appearance or approval disagrees, duplicate JSON keys, an absolute citation), a load-bearing citation that does not hold, a wrong overlay set, anything the loader would reject, a Win32 alias target, a receipt or fingerprint that differs from the manifest, unreadable files, internal error |

The FIRST output line is the install notice line (REPORT.md acceptance 4):

- `COVERAGE RED (<unit>): still legacy or stock: climb 888-983 legacy (1824 slots in 19 banks); ... | uncertified bytes: ... | permanent waivers: ladder_fall_112 2364-2427 legacy (1216 slots, waiver ...)`
- `COVERAGE INTERIM (<unit>, author interim acceptance <id> <date>): still legacy or stock: ...` (exit 0)
- `COVERAGE: complete (<unit>; permanent waivers: ...)` or `COVERAGE: complete`
- `COVERAGE REFUSED: <reason>`

The report JSON (`byz-art-coverage-report/1`) holds per-bank, per-range counts for normal and alternate
requests and per slot (`current`, `legacy`, `stock`, `unknown`, `waived`, `interimAccepted`, `failing`, and
why requests were unknown), totals for the scopes `all`, `overlays`, `base` and `extra` (plus `unwaived` and by
request), the manifest SHA-256, every page and mask hash with its class, sources and how it was classified,
unreferenced pages, the applied waivers and acceptances, `resolutionSha256` (which page bytes every slot
resolves to), the inputs and the citation check. `--render` writes the human document (COVERAGE.md) from the
manifest and that report; it holds no timestamp and no machine path, so it changes only with the manifest or
the art. Never edit it by hand.

## Installer hook: parked (2026-10-13)

The hook is written and tested but NOT applied: it is [installer_hook.patch](installer_hook.patch) against
`tools/abi/install_abi_migration.py` and `tools/abi/README.md`. The troop-dds PERF-01 transaction
(`runtime/troop-dds-20261012/release/transaction.py`) refuses while `install_abi_migration.py` is dirty
(:1805-1808) and binds its bytes to a reviewed plan (:1816-1817), so applying the hook would stop Sol's reviewed
DDS install and force a re-export. It lands after that install, or earlier with Sol's agreement, through a
WORK_LOG.md claim; `git apply tools/art_coverage/installer_hook.patch` then re-enables the skipped
`InstallerHookTests`. Until then the gate is a manual check: run it on the candidate (`--bundle`) before any
install that writes Vanguard art, and on the installed bytes after.

With the patch applied, `tools/abi/install_abi_migration.py` calls `installer_check()` for every install (the
import is lazy, so a script that imports the installer only for `game_closed`/`no_other_installer` runs no
gate code):

1. **Every install** first needs `tools/art_coverage` committed and clean: its code and `registry.json` decide
   whether the gate runs at all, so an uncommitted edit (an emptied registry, a misspelled root) would switch it
   off. This is the same rule as `tools/abi` itself. Then the registry is read; a broken one refuses with
   "art coverage registry unreadable". A target spelled through a Win32 alias of a registered root refuses.
2. When a planned target lies under an `installRoot` listed in [registry.json](registry.json) (case-insensitive,
   on a path-segment boundary): the gate runs on the candidate view (installed tree + bundle) before the lock;
   its first line is the installer's first output line, and `--dry-run` runs it too. The manifest must be
   committed, and so must every repository file its load-bearing citations point at (git-ignored evidence such
   as `_work/` logs cannot carry a certification).
3. Again under the lock, before the first write (report written to the backup folder).
4. After the write, on the installed bytes, re-using the manifest bytes and provenance read under the lock (a
   later edit by another session is recorded as `manifestChangedSinceLock`, never a reason to undo): it must
   PASS and give the same `resolutionSha256` as step 3, otherwise the installer restores like any other
   post-write failure. Steps 3 and 4 are recorded as `artCoverage` in the install receipt, with the registry
   SHA-256 and the `tools/art_coverage` commit.

Any exit other than 0 refuses, with the gate's line first and a second line saying whether the RED comes from
the art already installed (the bundle changes no resolved slot, for example a `button.png`-only install) or from
the bundle, and the two ways out: register the export that replaces the listed ranges, or record the author's
interim acceptance. Gate I/O failures say "art coverage gate I/O error (<phase>)". Installs that touch no
registered root are otherwise unaffected (`artCoverage: []`). Not gated: `ByzantineUnits.dll` itself, although
it holds the fill rule and routing; the manifest declares the fill rule it was written against (`banks.fill`,
`banks.evidence`), so a loader change must update the manifest.

**Writers that do not run this gate:** `tools/abi/rollback_abi_migration.py`, the windowless self-test restore
path and the troop-dds PERF-01 transaction (`runtime/troop-dds-20261012/release/transaction.py`, which imports
the installer only for its process guards). Its reviewed plans bind the bytes of `install_abi_migration.py`, so
they need re-export after the hook is applied, and its binding list should name `tools/art_coverage` too
(owner of that transaction, through WORK_LOG.md).

**Line endings:** repository text files (manifest, receipts, registry, the decompile excerpt) are hashed over
LF-normalized bytes (`text_sha`, the git blob form), so a checkout with or without `core.autocrlf` gives the
same hashes. Game files and pages are hashed raw.

## The manifest (`byz-art-coverage/1`)

| Field | Meaning |
|---|---|
| `unit`, `displayName` | Variant key and title |
| `installRoot` | Game-relative folder of the unit's art, e.g. `BepInEx/plugins/ByzantineUnits/units/Vanguard` |
| `maxSlot` | Last slot of the variant (`UnitVariant.MaxArtSlot`; 4575 for the Vanguard) |
| `banks.file`, `banks.atlasUnit` | Atlas `file` and `unit` the loader requires in each bank manifest (`body_skirmisher`, `Vanguard`) |
| `banks.base` | Base bank folder under the root |
| `banks.fill` | `base-into-null-overlay-slots` (installed loader) or `none` |
| `banks.evidence` | `path:line` of the loader code for the layout and fill (load-bearing) |
| `banks.baseDrawn` | `{value, evidence}`; `false` needs code evidence that the base bank is never drawn |
| `banks.overlayRoot`, `banks.overlays`, `banks.expectedOverlayCount` | The overlay discovery rule: every `<overlayRoot>/<name>/<file>/` folder; the set must equal `overlays` |
| `extraBanks[]` | Independent banks with their own slot space, e.g. the javelin projectile: `{name, path, file, maxSlot, absent: "stock" or "refuse", drawn: {value, evidence}, ranges[]}`. An absent bank resolves to stock |
| `provenance.sources[]` | `{id, class: current or legacy, appearanceVersion, ref}` plus either `receipt` + `receiptSha256` (+ `filesField`, default `installedFiles`; `targetPrefix`, default `installRoot`; `targetSuffixes`, default `[".png"]`) or `pages: [{sha256, maskSha256 (required for current), ref}]`. A **current** source also has `supplies: {ranges: [names], banks: "*" or [names], ref}`: every range its pages carry, by name (no wildcard); each must have an `approval` and the same `appearanceVersion` as the source. A **legacy** page may carry `pixelFingerprint` (from `--fingerprint`; re-verified whenever that page is present) |
| `ranges[]` | Tile 0..maxSlot in order. `{name, lo, hi, reach, required, action, approval: {round, ref} or null, appearanceVersion, exportReceipt, reachEvidence}` (+ optional `supportingEvidence`). `reach` is one of `native`, `private`, `private-relaxed`, `native-unassigned`, `private-unassigned`, `unknown`; `native`, `private` and `unknown` are always required; `required: false` needs `reachEvidence` citing the code that makes the range unreachable |
| `waivers[]` | Permanent: `{id, ranges: [{range, lo, hi}], banks: "*" or [names], classes: [legacy and/or stock], quote, date, ref}` |
| `interimAcceptances[]` | Same shape; temporary (see below) |
| `gaps[]` | Honest unknowns, rendered into COVERAGE.md |

Citations are `path:line` (`path:line-line` and comma lists allowed). A path is repo-relative, `<game>/...` (the
game folder), `./...` (the manifest's folder), `git:<rev>:<path>` (a committed version, read with `git show`) or
`~/...` (local context such as a session transcript: never read, never load-bearing). Absolute and personal
paths are refused (CONVENTIONS.md section 6). Evidence that lives outside the repository goes in as a committed
copy first: [make_excerpt.py](make_excerpt.py) writes a line-preserving excerpt of a decompile
(`evidence/ByzantineUnits-178aedb3.decompiled.excerpt.cs`, line N = decompile line N) with a sidecar holding
the DLL and decompile hashes; `make_excerpt.py --check [--source <full decompile>]` verifies it. Quotes are
verbatim; the gate checks them against the cited lines.

## Registering a new export

Provenance is the bytes plus the ranges they were exported for. A re-export or re-pack produces new page
hashes, which are `unknown` until the manifest registers them, so the gate stays RED until then. Before the
install:

1. add a `current` source naming the export receipt that lists the new page and mask files (`receipt` plus its
   `receiptSha256`, `filesField`, `targetPrefix`, `targetSuffixes`), or a cited `pages` list with `sha256` and
   `maskSha256` for each page;
2. give it `supplies`: exactly the ranges the export rendered, with a `ref` to where the export records that.
   **Never list a range whose frames were carried over from older pages.** R138 "retained" climb, throw and the
   deaths (install_receipt.json:1141); a re-pack that copies those frames onto new pages must not supply them,
   or the gate would call look-2 pixels current. The look-2 pixel fingerprints catch a byte-different re-save of
   the same pages, not a re-pack, so `supplies` is a reviewed claim;
3. update each supplied range's `approval`, `appearanceVersion` (must equal the source's) and `exportReceipt`;
4. run the gate with `--bundle` on the install bundle; it must PASS (or list exactly what the author OKs);
5. commit the manifest; the installer refuses an uncommitted one.

**A format change is not a registration.** The gate mirrors the installed loader, which reads `page<i>.png`
only. The PERF-01 DDS conversion (`runtime/troop-dds-20261012`) renames every Vanguard page to `.dds`; once that
is installed the gate refuses every Vanguard bank (exit 3) until it gains a page-format mode pinned to the Units
version that loads DDS, and the conversion's transaction calls `installer_check`. Coordinate that with the
transaction's owner before PERF-01 promotes.

## Waiver or interim acceptance

- A **permanent waiver** records that the author does not want new art for a range (for the Vanguard, the
  ladder fall; the author's words are checked against DESIGN.md at commit 02d85c89). Waived slots pass; the
  notice still names them under "permanent waivers".
- An **interim author acceptance** records that the author OKed installing while the listed ranges are still
  legacy or stock (REPORT.md acceptance 4: "the author OKs a non-empty list first"). The gate passes but the
  first line stays `COVERAGE INTERIM ... still legacy or stock: ...`. It covers only its exact ranges, banks
  and classes; anything else still fails. Remove it when the art lands.
- Neither ever covers `unknown` bytes. Both need the author's verbatim quote, the date and a committed place
  where the quote can be read (the gate checks the quote is there).

## Tests

```powershell
py -3 -m unittest tools/art_coverage/test_coverage_gate.py -v
```

Synthetic fixtures (tiny PNG pages and `frames.tsv` banks, citation files under `cite/`) are written under
`_work/art_coverage_tests/` (git-ignored) or `$ART_COVERAGE_TEST_ROOT` and left there. The installer is exercised
only through `--dry-run` on a fixture game and through its hook functions. `InstalledParityTest` reads the
installed game with [testdata/vanguard_installed_parity.json](testdata/vanguard_installed_parity.json) (a test
fixture, not the coverage manifest) and must reproduce the V-15 audit: 17,856 legacy slots over the 18 overlays,
1,152 of them the waived ladder fall, 16,704 un-waived; the real manifest must give the same numbers. They are
skipped when the game folder is absent (`$ART_COVERAGE_GAME` overrides the path). With
`$BYZ_DECOMPILE_178AEDB3` pointing at the full decompile, the excerpt test also compares every kept line.

## Other units (U-BOR-06 and later)

Nothing here is Vanguard-specific. The Border Rider (U-BOR-06) or any unit on the overlay loader gets its own
manifest (`art/<unit>/COVERAGE.json`) and one line in [registry.json](registry.json), committed together. Banks
that do not follow the base + overlay model go in `extraBanks`; a different loader rule needs a new
`banks.fill` mode here first.

## Limits

- It certifies files on disk, not what is on screen: a plugin that replaces sprites at draw time (the
  TeamHeraldry idle test, V-15 EVIDENCE.md:161) is invisible to it.
- Reachability comes from the manifest's cited evidence, not from running the game.
- It does not render or compare pixels beyond the look-2 fingerprints; "current" means "bytes registered by a
  named source for this range".
- .NET Core and .NET Framework (Mono) parse borderline floats differently (Core rounds an over-range value to
  Infinity, Framework refuses it as overflow). The gate refuses any float beyond 3.4028234e38 and any ppu at
  or below 1e-30, so it is stricter than either runtime there, never more lenient.

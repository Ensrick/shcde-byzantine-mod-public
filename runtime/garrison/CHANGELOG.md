# Imperial Garrison (StrongholdStaticPreview) changelog

Earlier versions (0.5.4 to 0.5.5.3) are recorded in the [source-recovery report](../../docs/issues/garrison-source-recovery-20261019/REPORT.md),
the [diagnostic transform recipe](../garrison-editor-20261009/README.md) and the installation receipts.
The BepInPlugin version is the release version; the assembly version channels stay as the README describes.

## 0.5.5.4 (2026-11-27; PROPOSED, staged, not installed)

First release built from the committed source (runtime/garrison) instead of a transformed
binary. Installed 0.5.5.3 (`6e40723b...`) = the recovered source; this release adds the three
source corrections committed since the recovery and the identity-history codec:

- **Fire Siphoner can be recruited again** (d8f486776). 0.5.5.3 billed the Fire Siphoner with
  refined pitch (`eGoods32` 8; installed IL `ldc.i4 350; ldc.i4.8` in `GarrisonRecruitment::.cctor`)
  instead of the stockpile pitch players actually hold (raw, 7), so the SDK query refused the
  purchase whenever only stockpile pitch was available. Installed ByzantineUnits 0.1.77 (source
  b9413082, which contains the same commit) already expects raw pitch in its receipt contract, so
  the two plugins disagreed. Gold stays 350; the other seven offers are unchanged. The cost label
  names raw pitch "pitch".
- Fresh Garrison placement admission (2484f6c9b): both cursor start methods require fresh SDK and
  callback admission, empty capture snapshots are skipped, and the carrier ground value is an
  immutable entry; two warmed 10,000-call placement loops allocate zero bytes (were 320,000).
- Each recruitment observer gets its own receipt copy (c5bd1751a): one observer editing or
  retaining the receipt or its GoodsPaid dictionary cannot change another observer's evidence.
  Installed Units and Preview only read the receipt.
- Saved identity history no longer stops loading at a row count (builds-repo issue #68, Garrison
  and Ruins part; Sol's codec commits 6ea46360 and 4bdd3e2c, adopted for their Garrison files
  only). 0.5.5.3 wrote every Ruins/Garrison identity it ever recorded but its loader refused more
  than 4,000 building rows or 100,000 unit rows (the load handler throws, so the store stays as
  the world reset left it), so a long-lived map lost every Byzantine ruin or Garrison identity on
  the next load, and a later save no longer carries them. The readers keep the V1/V2
  formats and now bound the record by bytes (8 MiB) instead of rows; decoding stays private and
  the decoded store is published in one step. Older plugin versions still refuse histories past
  their old limits. Native pre-effect capacity and protected archive enrollment remain open.

Checks (GarrisonChecks default and Pitch modes from the commit export, RED runs against the
installed-equivalent sources, candidate AbiCheck, dry run) are recorded with the staged bundle in
ISSUES.md S-GARRISON-02 / builds-repo #68. The S4 self-test pins the 0.5.5.3 binary
(runtime/selftest/src/S4GarrisonBindings.cs) and needs its pin moved with this install.
Native stockpile debit, real purchase, rendered UI and the author's in-game check remain open.

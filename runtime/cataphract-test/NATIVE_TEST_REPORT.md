# Cataphract first test0.1.1 — installed2026-11-03; native QA pending

Current state: **INSTALLED_NATIVE_QA_PENDING**. The accepted single appearance
now uses the committed0.1.1 lazy BC7 loader and sibling `art_dds` bank: all17
source tracks/12032 facing-pose records,106color/mask pairs and212DDS files.
Saved mace/lance choices and original animation inputs are retained. The original
232-file PNG `art` bank remains byte-for-byte intact. Full cosmetic pools are a
separate candidate; this installation does not establish the under45-minute goal.

The maintained locked transaction wrote235files (233new art files and2replacements)
from source `23010213592674f1af108d102e726c2bbe78bfef`. Installed DLL SHA-256:
`e50623df2acd67edba180638e640d99d3e97785581bd0323919d66f1f4f0e4b0`.
Actual managed278checks/8cases and shipping qualification passed. Whole-install
native ABI passed before/after:34assemblies,0broken/0errors,14existing warnings,
370/370SEpatterns. This proves the offline/installation boundaries only.

Receipt: `_work/cataphract-first-test-dds-20261103/install_20261103T180400Z/receipts/20261103-120117.json`.
Independent audit: `_work/cataphract-dds-20261103/release_source/INSTALL_230102_AUDIT.json`.
All235installed hashes,232originalPNG hashes,234config hashes and243dependency
DLL hashes match the expected post-install state. Both replaced originals are
preserved and hash-verified for the maintained rollback recorded in `INSTALLED.json`.

The actual silent graphics startup attempt
`_work/cataphract-first-test-dds-20261103/benchmark_dds_g0_1/run-20261103-120406`
is **OVERALL FAIL**: the RAM watchdog killed the game with exit123 when available
RAM fell to3.9GiB, below the unchanged4GiB reserve. The run also retains5Unity
exception blocks and2native crash artifacts; their attribution requires diagnostic
review. This is not successful startup or DDS-upload proof. Game peak working set
was4,526,837,760bytes and job peak commitment8,872,685,568bytes. All6restoration
steps/32actions succeeded,5490protected hashes matched, no file/list differences
remained, the lock was released and the post-run ABI passed. No user-desktop
window hits were reported. The exact failed run remains available for investigation.

A fresh PNG baseline was not admitted for availableRAM; historical0.1.0measurements
below are from a separate cohort. No loading-time or RAM improvement is claimed.
Native DDS upload/page/placement coverage and successful startup remain pending,
followed by the author's visual/feel review. The candidate is not ready for handoff.

## Historical accepted PNG installation0.1.0

The following records belong to the previous DLL/PNG bank and do not verify0.1.1.

---

# Cataphract first test0.1.0 — installed2026-10-22

One appearance: regular steel full-scale rider/horse armor, Black horse,
small round white-flower shield. Mace/lance follow the existing saved choice.
All17 source tracks/12032 facing-pose pairs preserve approved native animation
curves and original fists. Source approval and author in-game acceptance remain
separate. Full cosmetic pools are deferred; existing saved axes are untouched.

## Actual installed-candidate verification

The committed e09e59fd2c executable (SHAfa8e2cc339cc36033e48987c80dde70f1d01d7faac836033c06a75e5c107249b)
was launched on an isolated private desktop, with no input or desktop control.
All three games exited normally, all6 restore steps succeeded each time,
5251 plugin/config hashes matched afterwards, no game window appeared on the
user's desktop, and whole-install native ABI remains PASS (33assemblies,
0errors,14baseline warnings). The install added only234 owned files and
preserved5017 other plugin/config files. See INSTALLED.json for exact receipts.

| Session | Actual covered result | Limits and raw verdict |
|---|---|---|
| G0 graphics startup | Menu18.4s;81Unity Updates and60later Present-hook callbacks; exact new plugin constructor/contracts load | Whole run FAIL: existing Animals refusal and Border Rider exception blocks retained. No unit pixel proof. |
| S1 batch editor |3/3 Cataphracts placed through the existing editor button, exact identities retained; actual saved mace/lance source banks and rare idle/cheers selected; no Cataphract errors | Whole run105PASS/2FAIL/7optionalSKIP. Cold Cataphract placement window138.57ms/3frames over100ms, cause not isolated from shared legacy art. Post-camera callback samples absent; strict camera gate remains unmeasured/FAIL. Ghost hover also unmeasured for Cataphract and stock controls. |
| S2 batch movement |8clean Cataphract travel legs, Knight-relative pace1.000, arrivals and speed-field consistency PASS; actual lance_canter bank selected while moving; no Cataphract errors | Whole run76PASS/1FAIL/8requiredSKIP: Animals and other-unit pace/gait coverage remain. Not visual/feel/audio/input acceptance. |

No errors, required skips or broad harness FAILs were hidden or reclassified as
whole-mod success. No foreign runtime or sound repair was attempted. The
100ms placement-performance work remains open; this is an installed first art
test, not whole-unit completion. The native tests establish considerably more
than a build or plugin-ready line, while author pixel/feel acceptance is pending.

## Author review

Place several new Cataphracts so both weapons appear. Review their idle and rare
head shake, all8 facings, walking/canter, melee and complete ordinary/arrow deaths.
Check team tint, shield grip, cape/plume, shadows and corpse blood. The source
clips are unchanged; report runtime transitions or visual issues against0.1.0.
No forced preview approval or additional source redesign is required first.

The editor uses the existing Byzantine troop button. No original Knight identity,
shared Units/Preview/SDK DLL, stat, dialogue, sound or DDS asset was replaced.
The first bank uses the regular neutral3D team recipe; the extra Black-owner
depth bank belongs to the deferred full appearance/owner-bank expansion.

## Evidence and rollback

- Export: art/cataphract/production/first_test_20261022/EXPORT_RESULT.json.
- Installation: _work/cataphract-first-test-20261022/install1/receipts/20261022-223427.json.
- Actual G0/S1/S2 runs: _work/cataphract-first-test-20261022/native/run-20261022-223703,
  run-20261022-224038 and run-20261022-224820. Raw logs/dumps remain local.
- Rollback: `py -3 tools/abi/rollback_abi_migration.py --receipt
  _work/cataphract-first-test-20261022/install1/receipts/20261022-223427.json`.
  It checks every owned current hash before moving only this candidate aside.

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

# Sentinel R78

R77/0.1.57 failed the author's inter-shot review. The native Archer changes AI
before replacing its displayed image; the old managed selector rejected these
handoffs and briefly drew legacy art. See [incident](INCIDENT.md).

R78 preserves the approved archery stance through retained draw/aim/release
images and native decision waits. Completed release holds its last dense pose.
Real exits, cancellation, recycled identities, session resets and missing art
keep their fallbacks. The two actual sprite routes pass raw native AI in addition
to the generic effective state. Up to eleven one-time diagnostics report final
paint assignment, including unexpected legacy archery fallback. No per-pose I/O.

The exact Sentinel profile becomes17,000 HP (previously15,000), with light/heavy
melee16/14 (previously14/12). Recruitment becomes20 gold, one bow and one leather
armour (previously60 gold and one bow). Crossbowman walking,85% scale, ranged
damage, native timing, other unit profiles and the entire atlas stay unchanged.

Companion recipe uses guarded static-table edits over the exact deployed roster
and ABI-migrated Garrison DLLs. This avoids rebuilding other sessions' dirty
companion source. Only three profile constants, two recruitment constants and
version metadata change. Actual compiled offers, consumer equipment rejection,
profile/melee values and unrelated method bodies are checked. Payment, UI,
save/wound migration and native hook algorithms remain unchanged. Future owner
rebuilds must carry these same table edits and the updated paid consumer contract.

`build.py --commit <commit>` produces a normal deployment plan only when fresh
official dependency currency/full-stack checks pass. `--offline-candidate`
records the outdated dependency explicitly and creates an unpromotable diagnostic
plan. `install.py` refuses such a plan. Installation otherwise requires a committed
recipe, exact baseline pins, game closed, install lock, six-file rollback,
protected plugin/config fingerprints, staged/current production checks and
whole-install ABI. Historical receipts are immutable.

The actual compiled old selector reproduces9744 failures in109368 handoff calls.
The corrected selector passes the same sequence, seven shield patterns, three
heights and eight facings, plus cancellation/exit/reset/identity/missing-art and
calm idle tests. This is offline evidence; it does not execute Unity or the native
recruitment routine. Source approvals remain credited. In-game acceptance stays
OPEN until the author reviews the corrected installed version.

Current gate: official2.14.1 release appeared during this work; at09:44 CDT its
runtime package was still unpublished. Current shared game remains0.1.57 with
SE2.14.0. No R78 bytes have been installed. This pending dependency cannot be
bypassed by the diagnostic build.

Final candidate c303a1bcf990: expanded real baseline RED11424/112056; candidate0 failures; actual compiled values/receipts PASS;407 production checks PASS; whole candidate ABI25 assemblies/0broken/5 existing warnings. Offline promotion refusal verified with nine current file/receipt hashes unchanged. Source/method/resource scope preserved. Full officialSE2.14.1 package is now staged/compatibility-approved by Fire Siphoner owner (23 assemblies,11 SDK contracts, no new native collisions); version-specific author go/update/fresh rebuild still pending. No R78 installation or native/Unity execution.

Deployment self-audit: committed698980e5 transaction tested in11 isolated filesystem cases, including failures after each of six replacements, post-write ABI, journal, running-game refusal and changed-owner refusal. Units/roster canonical receipts and plugin bytes restore; misleading success receipts become ROLLED_BACK. Native/Git/process/CLI boundaries explicitly stubbed. Read-only R78 bundle gate against officialSE2.14.1 now PASS for25 assemblies and11 SDK contracts; five existing warnings only. Live game still .57/SE2.14.0, author dependency go/update/rebuild pending. Use latest actual source/version at deployment; simultaneous Vanguard/Fire candidates may advance baseline, which requires rebase rather than overwriting.

2026-10-08 deployment authorization: author approved officialSE2.14.1 update and installation. Guarded updater/fresh R78 build queued behind cdt-economy shared install lock and live tests. No dependency or R78 game bytes changed yet. Canonical units receipt will record the actual rebuild dependency version;11 installer filesystem scenarios rechecked after that metadata change.

2026-10-08 deployment: approved officialSE2.14.1 full bundle installed; current whole-install ABI23/0broken/5existing warnings and11 SDK contracts pass. Configs/other plugins preserved. See dependency_install_receipt.json. Units are still .57 until fresh committed .58 production build/install completes; live acceptance remains open.

Installer preflight hardened after actual Windows checkout refusal: Git LF/CRLF conversion is permitted for source comparisons/tested source SHA only. Real temporary-Git integration accepts both checkouts and rejects a material change, in addition to11 actual filesystem transaction/rollback cases. Installed binaries/dependencies remain exact-byte pinned. No R78 game writes occurred during refusal.

Current deployment2026-10-08: INSTALLED0.1.58 froma37dcd6c88a2 againstofficialSE2.14.1. Installed routing112056/0failures,407 production checks,actual compiled values andwhole23-assembly ABI PASS/5existing warnings.4273 protected files andwhole atlas preserved. Corrected real-Git source guard and11 filesystem rollback cases passed. See install_receipt.json anddeployment_gate_receipt.json. Lock released;game not launched. Author inter-shot/recruitment/combat acceptance remainsOPEN. Future runtime owners must use theactual installed .58 source snapshot andpreserve companion_table_delta.json;dirty sharedsource is notthe baseline.

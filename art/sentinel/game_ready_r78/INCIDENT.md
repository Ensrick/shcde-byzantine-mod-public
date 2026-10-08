# Sentinel R78 failed inter-shot handoff

Status: R77 FAILED author review; R78 candidate in progress. Exact-install live acceptance OPEN.

Author report2026-10-08: fast, obnoxious return to normal stance between attacks; native archers appear to hold a waiting/last shot frame. Requests20gold, bow+leather, slightly increased health and melee.

Failed baseline:0.1.57, d270e0d7ae0574f721da9e444e07f0ef2e12d0b8; DLL887916911c05929675f862448ead6a949c80dbceb742cb777193de4fa6a9e8ec. Stable preserved log cdc3d944296e06995c3b528a82adf758c2eb177679aa9453542e494c75379bd5. External R78 failed_baseline includes exact source, DLLs/info/receipts and config; collection time and hash stability in capture.json. No restart/game input. Camera observation is incomplete.

| Requirement | Gate | State |
|---|---|---|
| No neutral flash all heights/seven patterns/eight directions | Actual compiled native handoff sequence, final assignment diagnostics, author review | OPEN |
| Preserve exits/cancellation/identity/session/missing-art behavior | Production negative cases and lifecycle scope | OPEN |
|20gold + bow + leather | Actual compiled native offer and consumer contract, rejection cases, preserved payment route | OPEN |
|17000HP from15000;16/14 light/heavy melee from14/12 | Actual compiled profile/melee and scope, author combat | OPEN |
| Preserve walk/Crossbowman pace,85% size, sounds, atlas, other units/plugins/dependencies | IL scope/byte fingerprints/full bundle/ABI | OPEN |

Reproduced defect: ArcherUpdate changes AI before replacing the body image. AI5 retains draw/release images, AI6 retains aim; release event can change6to5 with the phase-six release image still on display. Native AI0 is hidden by generic EffectiveState(0,last). The old selector rejects these owner/image pairs and returns legacy art. Actual .57 DLL fails9744 of109368 handoff-sequence calls. Tests cover all banks/heights/facings. Previous R77 suite assumed only8/11 inter-shot waits; this omitted the real production transitions. Raw-state0-only hypothesis was incomplete and is superseded by this audit.

Narrow correction: pass raw native AI alongside effective owner; continue dense release recovery for retained6to5 image, hold completed release, preserve aim/draw transition frames and ready decision wait only with exact live target and existing chain. Movement/melee/death/cheer and invalid requests reset normally. Native counters/projectiles/damage timing untouched. Bounded one-time paint diagnostics include raw/effective AI, native/art slot, exact global/facing and target. No per-pose logging.

Companions: actual Garrison is ABI-migrated; Garrison/roster source is not completely committed/reproducible and shared stats source has unrelated changes. Committed hash-pinned Cecil recipe changes ONLY deployed Sentinel recruitment/static-profile constants and version metadata. Payment/provider/UI/wound/save/native hook algorithms remain identical. R78 recipe must accompany future owner rebuilds; historical receipts remain immutable.

Reviewer: Sol self-audit; no independent review claimed. Native-engine/Unity execution and live author acceptance remain unavailable.

Final native audit extension: state0 writes8/11 or4 without replacing the preceding image. R78 now also gates retained shot images in8/11 and retained idle in4 on an existing ready chain and live target. The regression includes these real waiting/new-shot handoffs and cancelled-target negatives. Original9744/109368 result remains historical; expanded suite recorded separately.

Final candidate c303a1bcf990: expanded real baseline RED11424/112056; candidate0 failures; actual compiled values/receipts PASS;407 production checks PASS; whole candidate ABI25 assemblies/0broken/5 existing warnings. Offline promotion refusal verified with nine current file/receipt hashes unchanged. Source/method/resource scope preserved. Full officialSE2.14.1 package is now staged/compatibility-approved by Fire Siphoner owner (23 assemblies,11 SDK contracts, no new native collisions); version-specific author go/update/fresh rebuild still pending. No R78 installation or native/Unity execution.

Deployment self-audit: committed698980e5 transaction tested in11 isolated filesystem cases, including failures after each of six replacements, post-write ABI, journal, running-game refusal and changed-owner refusal. Units/roster canonical receipts and plugin bytes restore; misleading success receipts become ROLLED_BACK. Native/Git/process/CLI boundaries explicitly stubbed. Read-only R78 bundle gate against officialSE2.14.1 now PASS for25 assemblies and11 SDK contracts; five existing warnings only. Live game still .57/SE2.14.0, author dependency go/update/rebuild pending. Use latest actual source/version at deployment; simultaneous Vanguard/Fire candidates may advance baseline, which requires rebase rather than overwriting.

## Deployment preflight line endings

2026-10-08: committed7192f709 fresh build passed, but actual staging refused before any R78 writes. Checkout install.py had131 CRLF lines while Git stored LF; all other content was identical. Prior filesystem fixtures stubbed Git with checkout bytes and missed this real boundary. Source/log/six unchanged baseline pins frozen in preflight_source_refusal. Guard now permits only Git LF/CRLF conversion and still rejects every other source-byte change. A real isolated temporary-Git integration checks LF acceptance, CRLF acceptance and material-change refusal before the11 transaction/rollback fixtures. Runtime logic/art/stats unchanged; fresh committed rebuild required. Single-agent self-audit; live acceptance remains open.

The same newline canonicalization also applies to the tested source SHA (binary/dependency/installed-file hashes remain exact). Initial new real-Git fixture on D: correctly hit Git ownership refusal because that filesystem records no ownership; retained evidence, then placed only the small fixture on NTFS task Temp. Global Git trust/config remains unchanged.

Current correction installation: R78/0.1.58 sourcea37dcd6c88a2 onofficialSE2.14.1. Actual installed112056 calls/0failures,compiled equipment/profile/melee and407 production checks PASS;whole23-assembly ABI0broken/5existing warnings. Six file transaction and4273 protected files verified;rollbackreceipt andfull gates linked ininstall_receipt.json/deployment_gate_receipt.json. Game not launched,original live failure notyet author-accepted. U-SEN-07/10 stayOPEN.

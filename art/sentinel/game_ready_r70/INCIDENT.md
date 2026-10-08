# Sentinel melee playback failure and requested live review

Status: OPEN. Author rejected the R67 / 0.1.48 installed melee playback as
choppy/low-framerate, with repeated vertical chops and unclear horizontal motion.
Latest direction approves the shown R69 vertical ("Much better, next?") and
requests installation: "I want to see in-game I think if that's all".
No corrected live-game verdict exists yet. Review is by Sol, a self-audit.
Delivery records: `PROJECT_WORK_ITEMS.json` / `ISSUES.md` items U-SEN-02
(native axe playback), U-SEN-05 (sprites/routing), U-SEN-03 (deferred dig).

The retained R67 install receipt records its hashes and rollback. Current runtime
baseline is 0.1.49, commit 496e1e5e, installed DLL
`A4289025483D1566E725F9FB2E9A06058FC707AC172A5E4558EF78F8D55B140D`.
That unrelated release removed Fire Siphoner custom attack audio. Preserve its
exact source snapshot and compiled methods; do not restore that withdrawn audio.
R70 records the current installed/log evidence separately before replacement.

| Requirement | Correction and verification | Live acceptance |
| --- | --- | --- |
| Complete readable vertical attack | Approved Varangian R4 transferred in R69; 64 forward phases / 1.6 s | Shown preview approved; game pending |
| Complete horizontal attack | Approved R53, 88 forward phases / 2.2 s | Game pending |
| Smooth switch between attacks | 16 fitted intermediate guards each / 0.4 s; compare transforms and inspect pixels | Game pending |
| Adequate timing in actual route | Compiled Sentinel-only selector at 40 Hz, ignore native reversed/held images | Game pending |
| All spawning appearances/directions | Seven shield banks, all eight facings, alpha/mask/pivot and atlas roundtrip checks | Game pending |
| 15% smaller size | Preserve installed 85% PPU on old and new frames | Game pending |
| Walk at Crossbowman speed | Preserve installed exact Sentinel walking hook, terrain and formation behavior | Game pending |
| Approved stats and axe kill sounds | Preserve installed gameplay and roster; no audio changes | Game pending |
| Deferred dig/fill | Preserve visible stationary placeholder | Authorized deferral |
| Other units/plugins/config/save behavior | Compare unrelated compiled methods, installed files and plugin/config fingerprints; scoped rollback | Offline proof plus game pending |

R67 compressed the primary into six poses and fed them through the Archer's
ping-pong table, repeating/reversing the complete action. The alternate compressed
2.2 seconds into six 100 ms entries and omitted much of delivery/recovery. Asset
coverage and static contact tests did not establish temporal quality. The R68
regression suite reproduces and rejects those sparse/reversed/accelerated traces;
the R70 actual selector emits two complete forward pairs. Native damage, combat
counter/RNG and firing cadence remain untouched. Only the cosmetic art clock changes.

R69 also caught a separate imported-action export failure: Blender assigned no
legacy action slot, leaving the checkpoint pose. Explicit slot binding and
per-phase saved-action/export comparison prevent recurrence. Source motion,
source approval, shown playback approval and corrected live acceptance are
separate evidence. R70 retains full attack/recovery sources and current kit.

The guard length increases from 8 to 16 because the selected vertical guard's
right wrist differs by 44.45 degrees. All controls change by at most about
2.62 degrees per update. A proposed exclusion for terminal finger controls was
rejected by the actual weight audit: those controls do deform the hands. R69's
older original-finger helper omitted ten terminal finger bones. R70 restores all
40 original finger controls in a separate native scene, preserves every body
control and retains both approved complete attacks. The R69 baseline fails this
expanded finger regression; R70 must pass it. First R70 outputs were archived in
`D:/CodexArtReviews/sentinel_game_ready_r70_failed_leaf_fingers`, never installed.
Recorded sampled contact diagnostics are not a continuous anatomy certificate.

Release requires actual compiled timing/source checks, complete banks, frozen
inputs, complete equipped pixel inspection, atlas roundtrip/pivots/masks, a
versioned committed delta over the actual installed source, unrelated compiled
preservation and pre/post production checks. The explicit request authorizes
installation for live review without inventing approval of an unshown paired GIF.
The separate in-game-review gate still enforces all asset/agent-review checks.
Do not close this incident until the author verifies every in-scope live condition
on the corrected installed version. Never launch or control the game for them.

## Evidence and ranked findings

Baseline collection: `installed_baseline/evidence.json` in the external R70 root,
2026-10-07 18:04:05 -0500. Receipt, DLL/info, Sentinel manifest and existing log
were stable during collection. Log SHA256 is
`ef18827bd2cfa91b37ae731ded14fd95bbd0286857ad6825f4676a9007735a37`.
The log predates the latest runtime install; its exact session boundary is
unknown and it cannot verify behavior of 0.1.49. No new session was started.

| Severity / finding | Production location and evidence | Confidence / correction / remaining gap |
| --- | --- | --- |
| High: sparse/reversed native melee | Frozen R66/R67 render samples and native Archer ping-pong table; author's rejected installed playback; `tools/test_animation_playback.py` RED fixtures | Reproduced temporal defect; full source/40 Hz selector rejects reversal/acceleration. Engine/display integration still needs author test. |
| High: imported action silently static | R69 native exporter lacked an explicit Blender 4.4 action slot; decoded phases caught the checkpoint pose | Observed; explicit slot binding, changing-arm assertion and independent saved-action/export comparison now run per phase. |
| Medium: donor fingertip controls transferred | R69 original-finger helper selected 30 controls; actual skin weights show ten terminal controls are active | Reproduced RED on R69; R70 restores all 40, max error about 1.1e-6, body error zero. Pixel review includes hands; original scenes unchanged. |
| Medium: mismatched resting grips cause guard snap | R70 measured wrist endpoint difference 44.447 degrees | Reproduced transform mismatch; 16 guards limit every bone step to 2.615 degrees and translation to 0.000291 m. Full decoded guard pixels inspected; game readability remains pending. |
| High if unrelated installed behavior changes | Shared checkout has unrelated dirty Garrison code; actual 0.1.49 withdrew Siphoner audio | Mitigated by installed-source snapshot plus committed Sentinel delta, 801 unrelated method comparison, protected source and installed-file hashes. Do not rebuild shared dirty runtime. |

Production audit: installed atlas loading verifies page/frames SHA256, dimensions,
slot bounds and masks. Exact saved identity selects Sentinel; native paint stores
the original file/image in each binding. `UnitSprites.SetBodySpriteHook` and the
Sentinel refresh pass both call the same actual selector using completed
`GameTimeManagerAPI.OnTick` updates. Refresh re-reads identity/state and schedules
paint after binding enumeration; native callback forwarding and existing conflict
guards remain intact. Native state 106 is melee, 107 building attack; both are
allowed only for Archer melee slots 792..887. Other states and editor ghosts
fall back immediately. Cached state belongs to each binding; global/owner changes,
re-entry and rewind reset it. Pause/repaint never advances source time. The update
changes managed sprite selection only, with no new native detour, damage/memory
write, save field, audio event or multiplayer mechanism.

Diagnostics: complete machine-readable compiled traces identify selected action,
phase/slot and timing at the controlled test boundary (pattern zero, owner 106,
facing three; the fixture also asserts both owners/all banks/facings against
native ping-pong inputs). Render manifests record source hash, phase/facing/mask and actual rig
error. Production loader and existing capped `LogFailure` report asset or paint
errors; no per-tick disk logging was added. These offline traces do not prove
that a particular live unit was drawn. Read the existing author session log after
testing; absence of a live sample is unknown. Pixel review found full delivery
and recovery, distinct horizontal/vertical paths, stable grounded pivots and
continuous grips through both transitions. Sampled body/armor intersections
remain in the diagnostics (up to 680 selected surface/containment hits during
guards, also present at the approved source endpoints); they are not reported as
zero clipping or a continuous anatomical pass.

Regression evidence: 19 gate tests include baseline sparse/ping-pong/accelerated
RED cases, missing recovery/source/slot, stale trace/media, freeze mutation,
separate author-verdict versus explicit live-review-request branches. The actual
selector fixture passes 82,903 assertions across both owners, all facings/banks,
pause/repaint, cancellation, recycled identity, rewind and missing banks. It
controls the engine boundary and cannot certify actual native walking, combat
cadence, rendering callbacks or save/load. Committed-source build, complete-bank
asset release gate, atlas roundtrip and pre/post installed production checks are
mandatory before installation. Author's corrected-version verdict is the remaining
acceptance gate. No independent review was requested or performed.
### Packing metadata assertion, 2026-10-07

The first full pack stopped before installation on an incorrect recipe assertion that the retained baseline had 336 unattributed frames. Reproduction against the preserved installed manifest found 15,064 actual rows and exactly 15,064 attributed origins: the gap was zero. This was a packaging assertion defect, with no pixel or runtime mutation. The failed pack, log and frozen recipe hashes are retained in the external R70 evidence folder under `failed_pack_origin_metadata`. The correction preserves all existing origin entries and requires their sum to equal the retained row count before appending the new dense origins. The prior assertion is red on the actual baseline; the corrected complete pack must pass crop roundtrips, preserved pages/rows and exact total origins. Existing playback tests did not cover this legacy manifest bookkeeping. Self-audit: Sol. Live incident remains open pending author testing.
Full corrected pack passed: 10,304 new crops and masks round-tripped; all 15,064 retained rows/pivots/PPU and six old pages matched. Exact frame-origin sum is 25,368. Final manifest SHA256 E61A66C89745783DABA726CF88CEA2DB8CE521B6604DD3B3ABFA4674BD87650A. No installation occurred before these checks passed.
### Staged suite/source mismatch, 2026-10-07

The first committed dry run stopped before any installation: four FireStreamChecks assertions expected newer seven-tile/scale behavior while the preserved installed 0.1.49 source retains its original rules. Actual compiled preservation had passed (801 methods/168 types), and the Sentinel playback gate/82,903 assertions passed. A file-by-file comparison found only the check project Sentinel-selector reference and unrelated Fire Stream checks/harness differed from the installed snapshot. Cause: the scoped builder exported the entire current checks directory, accidentally pairing newer unrelated tests with intentionally preserved runtime sources. Failed build and staging logs are preserved externally as failed_staging_build.json and failed_staging.log; the run folder preserves the failing production log. No check is waived. The narrow correction layers only the committed UnitsChecks.csproj reference change, retaining and hashing every other installed production-check source. The same full production suite must pass against the staged atlas before copying any game files. Self-audit: Sol; live verdict remains pending.

## Corrected installation, live QA pending

R70 / 0.1.50 installed from 24c26a2c5f304dff729488dc6c07b1ec30bff188 with 404 staged and 404 installed production checks passed. Protected owned files: 132; external plugin/config files hashed: 4039. Receipt records DLL/atlas/trace/release hashes and rollback. Committed assembly comparison preserves 801 unrelated methods/168 types. No game was launched. Incident remains OPEN until the author verifies the corrected installed version and every in-scope acceptance condition.

Corrected baseline-paired staged suite passed all 404 production checks and the actual installation repeated all 404 successfully. No failed check was waived.

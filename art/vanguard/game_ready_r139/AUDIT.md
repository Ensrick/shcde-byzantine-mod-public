# Vanguard R138 failed live review — October 11, 2026

**Installed: Units 0.1.66 / R138. Author live review: FAILED. Correction not installed.**
The historical [installation receipt](../game_ready_r138/install_receipt.json)
remains unchanged. Source motion approvals remain valid for the specific scenes
reviewed; they do not approve the installed runtime or incomplete appearance set.

## Author report and required result

The author reports default running, three javelins on spawn, automatic/native
rearming, the old model during throwing and death, possible old melee appearances,
pink/sky-blue team colors, mismatched shield backs, and reversed/unequal triangular
stripes. The author requests a real audit of how approved actions reach the game.

| Requirement | Acceptance and forbidden result | Current evidence |
|---|---|---|
| Default movement | Crossbowman pace uses approved **walk** in both weapon kits and all eight facings. Run only at faster configured speeds; no changes to stock Skirmishers or other units. | Installed selector has no Vanguard speed input. FAILED author review. |
| Ammunition | New editor/recruited Vanguard starts at zero; capacity three; each successfully created javelin consumes one exactly once; no automatic refill. Save/load, cancellation, recycled IDs and mixed selections preserve count/identity. | Installed Units lacks the supply bridge; depot plugin is disabled and absent from deployment. Native carrier cooldown is not an ammo count. |
| Supply building | Placeable placeholder Imperial Arsenal in the military buildings menu; resize icons to make room. Same-owner arrival restores javelins and supplies Fire Siphoner fuel. Preserve ordinary Oil Smelters and military menu actions. | Disabled source prototype exists; its controller currently refuses all initialization without a Fire backend. Building placement, native menu composition and complete lifecycle not proven. |
| All appearances | Every required throw, melee, death, walk, idle, climb, dig and Cheer slot uses the current approved actor/equipment, correct alternate frames and eight facings. No silent old-model fill. Explicit author-approved exceptions remain separately listed. | R138 exports only 13 action groups. Installed loader fills absent overlay slots with legacy base sprites. Throw/death omissions reproduced from code/data; live melee cause unconfirmed. |
| Team color | Deep red/blue comparable to native units, with retained cloth/paint grain. Set regions and mask strengths on the **3D material**, not by painting sprite masks. Compare actual native shader output. | R134 gain=.80 means a small displayed reduction. The retained native equation multiplies base RGB by tint; the initial idea that tint replaces/overwhelms RGB is not supported. A stronger source-material correction and actual comparison remain necessary. |
| Shield back | Triangular rear uses the same wood/leather texture and tone as teardrop kite rear; preserve straps and approved attachment/pose. | FAILED author review; source material comparison pending. |
| Diagonal stripes | Same diagonal and colored/noncolored width ratio on both shapes; no distorted art, lost grain, bosses on cross shields or white Chi-Rho. | FAILED author review; source UV/material correction and equipped preview pending. |
| Release evidence | Gate actual action coverage/provenance, production selector/assignment, initialization, dependency coexistence, identity, persistence, native ABI and readback. Author reviews corrected installation. | Prior numeric packing gates verified selected files and explicitly permitted legacy actions. They did not prove full current-model coverage or active ammo/gait behavior. |

## Frozen failed baseline

- Installed DLL SHA256: `eb57a0a55fd6ca439e6d5da5d1b00a1ed98fac2d1422ff390f6a1f35c90f223c`.
- Runtime provenance: `3132995fe58c6879d65f24795ea324fa53df60c8` (exact Sentinel R80 rebase).
- Source/art provenance: `13782498c6160e80c4e8af5a1be0113ec92946be`.
- External local capture: `C:/CodexArtWork/vanguard-r139-audit-20261011`.
- Capture at `2026-10-11T17:14:19.749126Z`, game running; 162 files / 583,774,521 bytes.
- Log hash before and after capture: `401856244d929b2396c15005d16a376d5a47c370a718aedf5d07d58382d39ef6`; unchanged during collection.
- Capture contains installed actor banks, Units/SDK/Garrison assemblies, configs,
  installation journal and log. It is evidence, not a new package or deployment.
- **Session limitation:** captured log begins at the author's later startup and
  was still loading Preview at collection. It is not proven to be the failed
  play session and lacks per-action Vanguard traces. Absence of a ready/action
  line is therefore unknown, not proof of failed initialization.
- Actual frozen DLL was decompiled locally with ILSpy 9.1, independently of the
  dirty shared source. Results are under the capture's `decompiled/` directory.

## Production-path findings

| ID / severity | Location and evidence | Confidence / remediation / missing proof |
|---|---|---|
| V139-01 / high | Installed `VanguardAnimation.ArtSlot` accepts native slot, state, facing, melee variant and tick; neither it nor the two Vanguard callers read effective speed. The carrier can request run frames at the intended slower pace. | Reproduced missing decision input. Add exact-identity live movement delay and explicit kit/phase-preserving gait selection; compare actual Crossbowman baseline, faster edits and terrain modifiers. Offline selector and integration tests plus author movement review required. |
| V139-02 / high | Installed `UnitsPlugin.Load` builds 18 sparse shield overlays and fills every missing normal/alternate slot from the older base. Throw/death were intentionally outside the 13-group export. `HasFrameAt` cannot distinguish modern from legacy after fill. | Reproduced code/data gap. Export approved missing actions with current appearance and record source/action provenance per slot. Promotion gate must reject uncovered required slots, not merely count frames. Author report of old melee still needs actual slot/state/final-renderer trace. |
| V139-03 / high | `runtime/ordnance-depot/README.md`: disabled/uninstalled source candidate. Installed Units has no supply API. Roster damage plugin explicitly retains native cadence/ammunition. | Reproduced absent feature. Implement/test exact ammo activation independently of Fire capability; no native memory write without current field contract, ordering/forwarding, cleanup and independent review. Preserve stock carrier. |
| V139-04 / high | Depot constructor requires initialized Fire backend before creating any Vanguard logistics. Existing menu prototype is not the requested resized native military icon menu. | Reproduced prototype readiness/design gap. Distinct capability statuses and transactional placement/refill/save tests required; do not claim source prototype as working building. |
| V139-05 / medium | R134 team-material gain=.80, while team-mask strengths remain unchanged (.94). Final triangle paint was visibly brighter; recorded rather than corrected before installation. Retained native equation is `mainRGB * ((1-maskR) + maskR * paletteRGB)`. | Source facts reproduced; .80 linear gain is a small displayed reduction. Do not treat the tint as replacing RGB or weaken the mask to darken color. Compare with vanilla output, correct 3D material and preview before export. |
| V139-06 / medium | User observes mismatched rear textures and triangle stripe direction/width. | Observed live defect. Compare actual source materials/UVs to approved original kite, preserve anatomy/contacts, preview both shields front/back and with native red/blue tint. |
| V139-07 / high | Packaging verifies equal keys and retained legacy rows. It does not validate required complete current appearance or gait/ammo initialization. Installation/readback/ABI passes were presented beside unimplemented behavioral checks. | Reproduced verification gap. Add baseline-RED release-contract and final-output checks; fail on unknown/missing action or inactive capability. Keep source approval, package installation and author acceptance separate. |

## Correction and verification order

1. Reopen owned delivery items; retain failure snapshot and exact installed provenance.
2. Audit compiled slot selection, native movement-delay semantics and complete actual
   overlay coverage. Run the unchanged installed baseline against required behavior
   before editing. Add bounded actual route/output diagnostics without hot-loop I/O.
3. Correct default walk separately; preserve native forwarding, all other units,
   current Sentinel R80 and the bow/hurt/dialogue sound quarantine.
4. Activate zero/finite/depot-only ammunition with exact lifecycle and persistence;
   implement native placement/menu and safe refills, preserving ordinary carriers.
5. Preview 3D team materials and shield corrections; apply current appearance to
   approved throw/death and remaining actions without changing approved motion.
6. Only after complete scoped gates and committed provenance, prepare a guarded
   closed-game install with receipt/rollback and whole native ABI/readback.
7. Request distinct author checks on the corrected installation. No issue closes
   from offline passes, elapsed time, or an installation receipt.

No game launch, desktop control, foreign process termination, live file change,
or new acceptance claim has been made during this audit. The ground disk remains
preview-only. Other units, shared configs, compiled sound removals and official
dependency stack are protected. Review so far is **Sol self-audit**, not an
independent technical review. Native writes/detour concerns require a second
technical review before installation.

## Baseline RED evidence

[Actual coverage failure](coverage_red.json) reads all18 captured overlay TSVs
before the installed loader's legacy fill. All512 movement normal/alternate
keys and256 melee normal keys are current. Throw256, climb96 and the three
192-frame death blocks are legacy in every appearance: **16,704 required keys
across18 banks missing current appearance**. The complete-coverage command exits2.
There are no legacy melee alternates in this capture; that proposed explanation
is ruled out. The live melee symptom remains open for actual hook/bank tracing.

Native Skirmisher research (`art/hoplite/CARRIER_SKIRMISHER.md`, movement section)
establishes that ordinary movement chooses run by flags, not the configured
Crossbowman delay. Native speed numbers are **delays: smaller is faster**.
The separate R139 presentation correction is read-only and gates exact current
base delay against the live Crossbowman baseline. It shares one decision in
both actual painting and refresh. No ammunition/depot activation is included.

## Narrow correction progress (October11)

The separate **gait-only QA candidate** does not represent completion of this
incident or permission to waive its other requirements. Actual compiled .66
produces8,960 failures in25,088 gait calls; the .67 selector passes31,245 cases.
The compiled reader executes24 additional checks using the real installed SE
native-array/default-speed APIs and actual candidate identity/catalog code.
Its constructor/singleton and memory are private fixture boundaries; Unity and
the author's game are not executed. The existing production startup, hook
installation, original forwarding, refresh and cleanup remain byte/IL-preserved.
887 existing methods are preserved; only two drawing/refresh callers change.

[Independent gait review](evidence/gait_independent_review.md) found no new
native-write/hook/identity safety blocker for a guarded gait-only author test.
The observation now calls object-reference reuse **baseBankReuse**, not legacy:
the base bank itself contains current and legacy actions, so reuse alone cannot
date the art. The full coverage failure above remains separately authoritative.
Actual .67 native ABI overlay:26 assemblies,0broken,0errors,5existing warnings.

[Independent ammunition review](evidence/ammo_independent_review.md) found the
source depot prototype unsafe to activate as required finite ammo. In addition
to its missing Units bridge and incorrect SDK GUID, ground-target javelin type
0x27 bypasses the guard, readiness tracking is unregistered, and disposal
restores unlimited behavior. A successful release after a Hold transition can
also fail to spend ammunition. The prototype remains disabled/uninstalled.
These are concrete production defects; its existing core checks are insufficient.

R140 is a separate proposed 3D-material correction (.55 instead of .80 team
region gain, same mask/texture/light/pose). R141 is the separate triangular
shield rear/diagonal-source correction. Both require actual image inspection
and author review before sprite export. No new live acceptance is claimed.

## First installed correction: gait-only .67

Installed October11 at13:10 America/Chicago from84ecbb54b911; exact receipt
[install_receipt.json](install_receipt.json). The two-file correction changes
only gait selection and capped route observations. Whole27-assembly native
ABI/readback passes,137 Vanguard assets and4588 nonowned plugin/config files
are unchanged. Source/runtime review boundaries above remain applicable.
Normal speed -> walk; faster configured base speed -> run; restoring normal
speed -> walk is the first author test. Actual tile speed/stat changes are not
part of this correction. Author result is pending; no original issue closes.

The extra immediate whole-candidate gate mistakenly targeted the installed
baseline. Its expected-hash assertion failed, but orchestration continued.
Actual installer candidate binding and post-install whole ABI/readback passed.
This failure and the fail-closed exact-target/checked sequence correction are
preserved in [DEPLOYMENT_GATE_REVIEW.md](DEPLOYMENT_GATE_REVIEW.md). It is not
retroactively relabeled a passing preinstall check.

R140 darker 3D source materials and R141 matching rear/continuous diagonal
source shader now have inspected image comparisons, awaiting author review.
R141 rejects its hidden-geometry, UV-seam and clipped-stripe probes; only R4 is
offered for review. This is not a sprite export or installed art correction.
Old throw/climb/death coverage remains RED, suspected melee routing needs the
author's next trace, and finite ammo/Arsenal remain unimplemented in the game.

# Non-dialogue sound failure audit - 2026-10-08

**All 24 requirements below are OPEN and treated as not working until the author verifies the exact current installation.** Dialogue and source-art approvals retain their original scope. This audit changes tracking only.

## Author report

> Do we have it logged as an issue that the injured "ow" noises play constantly? I recall asking for a reduction in how often they play, and it seems they no longer take effect. If that issue was closed, it needs to be re-opened. Basically we need to take any non-dialogue sounds from the mod and assume they don't work and open issues for all of them. All of the sound changes I've asked and required, I hope they're documented somehow in changelogs and somewhere. List all of them to and assume none of them work, and require issues open for each one.

## Hurt-frequency regression: observed evidence

Local A-03 and public audio parent [#22](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/22) were already open; there was no separately published hurt-frequency issue. Their status/evidence failed to describe the current regression. Dedicated melee [#34](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/34) and projectile [#35](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/35) issues are now open. No closed sound issue was found in the pre-publication public inventory.

- Observed config: `BowCustomRotation = true`, `SwordImpactCustomPercent = 50`, `NonfatalMeleeHurtPercent = 100`.
- Observed startup: `Pain vocals at 100%: native melee and projectile hurt routes left unhooked.`
- The current production entry point returns without attaching either pain filter at100%. This establishes inactive reduction; it does not measure the number of audible pain cries.
- Historical25% author approval and the subsequent10% trial remain historical evidence. Neither proves a current working filter. October4 v0.2.0 explicitly changed the default to100% after the rejected contact-audio reset.
- Severity: P1 behavioral regression. Effective configuration is the earliest observed failure of the reduced-vocal contract. The existing log reports normal activation of the swap plugin; an ABI failure is not needed to explain the unhooked hurt filters in this captured session.
- Root-cause confidence: high for why the captured filters are inactive; no claim that every listed sound fails for the same reason. Other sounds are unverified/assumed failing at the author’s direction, even where submission counters exist.

## Evidence preservation and review limits

Read-only snapshot time: `2026-10-08T14:24:24.438503+00:00`. 259 installed files/config/log/journal were preserved locally. The log was unchanged at the post-collection hash check. The snapshot includes current audio packs, DLLs and dependency assemblies. Sanitized hashes, actual config and startup/version lines are in [the evidence inventory](NON_DIALOGUE_AUDIO_EVIDENCE_2026-10-08.json). Raw personal-path logs and binaries remain ignored. Historical receipts were not edited.

This is a tracking and evidence audit. No game launch, desktop input, audio playback, config write, rebuild or installation occurred. No new causal reproducer, correction, regression test or live sound acceptance is claimed. Each open issue requires its production-route review and appropriate regression/diagnostic evidence before a later fix. The current request does not authorize re-enabling the withdrawn Siphoner attack producer.

## Complete issue inventory

| ID / open issue | Required sound behavior | Recorded source |
|---|---|---|
| [AUD-01 / #34](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/34) | Restore reduced nonfatal melee hurt vocals | `runtime/combat-audio/CONTACT_SOUND_ISSUE.md`, `runtime/combat-audio/CHANGELOG.md` |
| [AUD-02 / #35](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/35) | Restore reduced nonfatal projectile hurt vocals | `runtime/combat-audio/README.md`, `runtime/combat-audio/src/RangedHurtRoute.cs` |
| [AUD-03 / #36](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/36) | Verify custom spear impacts, variety and reduced cadence | `runtime/preview/SPEAR_AUDIO.md`, `art/sfx/README.md` |
| [AUD-04 / #37](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/37) | Verify Hoplite two-thirds spear and one-third chop kill sounds | `runtime/preview/SPEAR_AUDIO.md`, `runtime/preview/src/SpearKillAudioRoute.cs` |
| [AUD-05 / #38](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/38) | Verify varied custom and vanilla bow releases | `runtime/combat-audio/BOW_AUDIO.md`, `runtime/combat-audio/CHANGELOG.md` |
| [AUD-06 / #39](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/39) | Verify custom sword and wooden-shield contacts without sound spam | `runtime/combat-audio/CHANGELOG.md`, `runtime/combat-audio/SWORD_SHIELD_AUDIO.md` |
| [AUD-07 / #40](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/40) | Restore or reconcile axe-on-shield contact coverage | `runtime/combat-audio/CHANGELOG.md`, `runtime/combat-audio/SWORD_SHIELD_AUDIO.md` |
| [AUD-08 / #41](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/41) | Provide blade-on-polearm wooden-haft feedback | `runtime/combat-audio/CONTACT_SOUND_ISSUE.md` |
| [AUD-09 / #42](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/42) | Provide metal, leather and cloth contact feedback | `runtime/combat-audio/CONTACT_SOUND_ISSUE.md` |
| [AUD-10 / #43](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/43) | Reconcile supplied sword and blade effect inventory and routing | `art/sfx/README.md`, `runtime/combat-audio/SWORD_SHIELD_AUDIO.md` |
| [AUD-11 / #44](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/44) | Verify Vanguard armor order rustle and clank | `art/sfx/ARMOR_ORDERS.md`, `runtime/units/src/ArmorOrderAudioRuntime.cs` |
| [AUD-12 / #45](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/45) | Verify Varangian armor replacements on every order path | `art/sfx/ARMOR_ORDERS.md`, `runtime/combat-audio/ARMOR_SELECTION_REPAIR.md` |
| [AUD-13 / #46](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/46) | Verify Cataphract armor sound requirement | `ISSUES.md`, `runtime/units/src/ArmorOrderAudioRuntime.cs` |
| [AUD-14 / #47](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/47) | Verify horse sound routing for Byzantine mounted units | `ISSUES.md`, `CURRENT_STATUS.md` |
| [AUD-15 / #48](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/48) | Implement or verify Cataphract spear and mace combat/kill sounds | `runtime/BYZANTINE_BALANCE_CANDIDATE.md`, `ISSUES.md` |
| [AUD-16 / #49](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/49) | Verify Varangian sword and axe combat/kill cue ownership | `PROJECT_WORK_ITEMS.json`, `runtime/units/src/SlotRemap.cs` |
| [AUD-17 / #50](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/50) | Route supplied Sentinel axe strike effects | `art/sentinel/game_ready_r67/README.md`, `art/sentinel/game_ready_r67/axe_audio_sources.json` |
| [AUD-18 / #51](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/51) | Verify Sentinel axe kill sounds replace spear cues | `runtime/units/CHANGELOG.md`, `runtime/units/src/SentinelGameplay.cs` |
| [AUD-19 / #52](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/52) | Fix missing Icon Bearer sword melee and kill effects | `ISSUES.md`, `runtime/icon-bearer/TUNING_2026-10-07.md` |
| [AUD-20 / #53](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/53) | Verify Imperial Garrison recruitment success tick | `../stronghold-static-preview/native-integration/README.md`, `runtime/sdk/src/Api/GameRecruitmentAPI.cs` |
| [AUD-21 / #54](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/54) | Verify Byzantine troop-tab native page sound | `runtime/units/EDITOR_MENU.md`, `runtime/units/CHANGELOG.md` |
| [AUD-22 / #55](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/55) | Verify Byzantine ruins-page native swish sound | `../stronghold-static-preview/QA_NOTES.md` |
| [AUD-23 / #56](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/56) | Verify Vanguard pitch-scooping dig effect | `runtime/units/README.md`, `runtime/units/src/VanguardPitchScoop.cs` |
| [AUD-24 / #57](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/57) | Verify withdrawn Fire Siphoner attack sound producer stays absent | `runtime/units/FIRE_SIPHONER_ATTACK_AUDIO_ISSUE.md`, `runtime/units/src/FireSiphonerMelee.cs` |

Full expected behavior, source provenance, implementation gaps and scenario-specific acceptance are in [the machine-readable inventory](NON_DIALOGUE_AUDIO_AUDIT_2026-10-08.json) and each public issue. [Publication readback receipt](NON_DIALOGUE_AUDIO_ISSUES_2026-10-08.json) verifies24 OPEN issues and their exact titles/bodies.

The inventory includes supplied-but-unrouted recordings, requested-but-unimplemented material families, native samples emitted by mod code, and UI sounds. Stock sounds for which no mod change or required custom route was recorded are not invented as new features. The companion docs reviewed contained no additional requested non-dialogue audio changes beyond the static building UI cues listed here.

## Acceptance and closure

Record the exact installed source/version/config, verify the item's scenarios and protected cases, obtain explicit author in-game acceptance, then close its dedicated issue. No build/startup/dispatch count alone can close it.

For combat cues, keep animation cadence, simulation damage and audible events separate. Do not enqueue an effect for each rapid HP-loss callback. Respect native request timing, pan/volume and the20-channel mix; preserve deaths, dialogue, native fallbacks, exact identity/save/load and other audio owners. Material-specific feedback needs actual attacker/defender context: a generic sword-bank swap is not proof of shield-aware routing.

For order/UI cues, verify each command/tab/page/purchase path, one/two/many groups or batches, rejected purchases, repeated clicks and mixed/stock selections.

Self-audit: Sol (ChatGPT Codex),2026-10-08; tracking/evidence review only, not an independent runtime engineering review. The user report, inactive filters, historical evidence, unimplemented scope and withdrawal constraints are distinguished. Every non-dialogue requirement has an open dedicated issue; unaffected voices/art and historical receipts retain their evidence.

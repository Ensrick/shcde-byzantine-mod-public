# Byzantine mod issue ledger

Last reconciled 2026-09-27 after the 18:57 ByzantinePreview art install. This is the full Byzantine backlog; [CURRENT_STATUS.md](CURRENT_STATUS.md) records exact installed versions, receipts, and the immediate live-QA queue. An issue is not complete until the author accepts it in game. `QA` means installed but not accepted; `staged` means built outside the game; `open` means implementation remains; `later` means intentionally deferred. The earlier Crusader Expansion mod is a separate project.

The 18:34 Preview reinstall installed a provisional new Border Rider horse but restored earlier, brighter Hoplite pages. A selective 18:51 install restored the author's approved darker color and added rest/dig; the 18:57 update added longer spear reach. The full installer now refuses accidental Hoplite art replacement. Some installed Lord and Border Rider pixels are from uncommitted outputs, so the receipt's `sourceCommit` alone cannot reproduce the package.

## Deployment, editor, and recruitment

| ID | Issue | State and acceptance |
| --- | --- | --- |
| D-01 | Make every install receipt accurately identify all inputs, and prevent full Preview reinstalls from overwriting a separately approved Hoplite art correction. | **Partly fixed.** The darker art is restored and the full installer now refuses silent Hoplite art changes. Installed Lord/Border Rider output reproducibility remains. |
| D-02 | Prove all eight Byzantine identities coexist with stock units without changing their carrier art, voices, stats, or placement. | **QA.** Exact-ID paths are present; test mixed groups, stock carriers, and save/load. |
| D-03 | Package a reproducible tester release after approved art and code are committed. | **Open.** Current Preview receipt lists uncommitted atlas inputs; version 0.1.8 was reused. |
| D-04 | Give every troop helmet a readable polished-metal sheen at sprite scale, while keeping brass helmets brass. | **Review/QA.** Several current art passes have it; newer gear still needs consistent final renders and in-game comparison. |
| E-01 | Native-style Byzantine editor tab with the spear-shield icon, hover/selection states, page sound, ten full-body choices for eight troop types, correct order, and Byzantine placement preview. | **QA.** Confirm every button, preview, and stock-tab restoration. |
| E-02 | Cheer button for comparing our troops with all stock troops. | **Partly fixed.** The small button covers troops with known victory art; a native-menu callback fix is committed but not installed. Unmapped stock victory frames remain open. |
| G-01 | Imperial Garrison as a separate native building with eight recruits in the agreed order, Bedouin panel placeholder, equipment/gold payments, native Barracks coexistence, and save/load. | **QA of experimental 0.4.5.** Place on a disposable map and test each slot, resources, footprint, selection, and persistence. Prices are provisional. |
| G-02 | Bespoke Byzantine recruitment panel. | **Later.** Native Bedouin panel remains the approved placeholder. |

## Hoplite

| ID | Issue | State and acceptance |
| --- | --- | --- |
| H-01 | Verify 0.90 size, smaller chest arrow, all-facing alert, Greek voice, spear impact, shield/team color and current idle timing against stock Pikeman and Archer. | **Installed; author said this baseline looked good at last check.** Recheck only for regression. |
| H-02 | Darker, Archer-like team color for both main and alert art. | **Author approved; restored 18:51.** Confirm after next launch. |
| H-03 | Relaxed idle: clear shield/hand clipping and render every facing. | **Revised art packed, not installed.** The author rejected the installed 19:48 pose. The B5 C candidate has 256 checked frames across eight facings, a subtly narrower planted stance, and the shield beside the left boot. A quick inherited elbow reposition at phases 7–8 remains for later polish. The selective 256→256 rest-only installer passed dry-run and rollback tests; install after Sentinel jog QA. |
| H-04 | Dig/fill: correct hand position, dirt throughout the shovel carry, and shield alignment on the back. | **Digging accepted by author in-game.** Complete 120-frame atlas was installed 18:51; reverse-played filling and ordinary Pikeman isolation still need live observation. |
| H-05 | Medium jog between Archer and Crossbowman speed, with walking when grouped with slower troops. | **Speed trial installed/enabled 2026-10-01; live QA pending.** Separate Hoplite balance plugin shortens alternate native ordinary-walk waits for a nominal 3/2 cadence (20% faster than Pikeman/Crossbowman flat-ground walk), preserving terrain, native pause/slower base, and all ladder/action states. Current preview art/gait is untouched. Verify actual solo travel, slower mixed formations, slopes/blocked paths and save/load; static scheduling checks do not establish visible gait or formation behavior. |
| H-06 | Hoplites can climb walls via ladders, with an ascent animation and shield on the back; ordinary Pikemen remain unchanged. | **Staged, disabled.** Ninety-six-frame private climb atlas and exact-ID route exist, but mode defaults Off and requires live permission/state QA. Ladder destruction also needs a separate 192-frame fall treatment; current install does not enable climbing. |
| H-07 | Smoother, longer, less jerky spear thrusts and metal helmet sheen. | **Reach installed; sheen dry-run-ready, not installed.** Twenty-four attack frames extend reach about 54 mm; author reports directional attacks work. A coherent polished-steel helmet art set now covers main 1,270, alert 240, revised B5 C rest 256 and dig 120 frames; cross-track audit and selective installer dry-run pass with body pixels, masks and the Archer shield finish preserved. Install after Sentinel jog QA. Attack timing/smoothing remain open. |
| H-08 | Victory/cheer trigger and final action timing. | **Partly fixed in source.** Native-menu Cheer now calls the broader audition, but this DLL is not installed; unmapped stock victory frames and live timing remain. |

## Border Rider

| ID | Issue | State and acceptance |
| --- | --- | --- |
| B-01 | Provisional naminoff horse, ground shadow, and Bay/Black/Iron Grey/Chestnut coat deck: one of each per four spawns, saved across reload. | **QA.** New horse and coats installed at 18:34, not seen in game yet. Check scale, silhouette, shadow and cycling. |
| B-02 | Warrior outfit with team-colored tunic/sleeves, black beard, riding slit, Chi-Rho small shield, and fitted shorter/wider recurve bow. | **Staged/review.** The current installed rider still uses the shared humanoid source; the Warrior look is not packed as its own final atlas. |
| B-03 | Horse/rider animation completeness: 32-frame ride continuity, phase seams, 135°–180° turns, bow-to-spear transition, shot/melee timing, and slower ride. | **Open.** See [animation audit](art/border_rider/ANIMATION_COMPLETION_AUDIT.md). |
| B-04 | Death finish: blood pool, dropped spear, no crossing/layer-occlusion faults. | **Open** art QA. |
| B-05 | Final speed, durability, bow/lance damage, and Ranger-like stealth. | **Open** exact-ID gameplay; current combat stats follow the Horse Archer carrier. |

## Vanguard and Sentinel

| ID | Issue | State and acceptance |
| --- | --- | --- |
| V-01 | Vanguard look 2: pointed steel helmet, belt-length lamellar, team-color padded shoulder/skirt, brown sleeves/trousers/boots, sheath, team-color kite shield, Magpie sword, and properly gripped sulitsa javelins. | **Full look-2 art packed and dry-run passed; not installed.** 3,544 frames cover all carrier actions and three special relaxed-idle clips with zero clipping. Native-size eight-facing review is at `art/vanguard/review/vanguard_look2_identity_*_8f_1x.png`. Install separately after Sentinel jog QA, then judge equipment and animation in-game. |
| V-02 | Complete javelin system: start empty, three-round capacity, 3/2/1/0 visible kit, sword in melee, anti-cavalry damage, and Munitions Depot refill/auto-return to wall post. | **Open.** Partial art exists; count logic and depot are not active. |
| V-03 | Aimed throw and relaxed idles: javelin spin, sword glance, practice swing, with correct cadence. | **Staged/open.** Scheduler exists but installed atlas lacks the three special clips. |
| V-04 | Vanguards refuse moat digging/filling without affecting Skirmishers; Greek refusal voice. | **Source only.** Rule committed in ByzantineUnits 0.1.24, live install is 0.1.23. Voice lines are text, not recordings. |
| V-05 | Hold-fire command and cancel-javelin icon. | **Open** research/implementation. |
| S-01 | Sentinel look 2: Faolan nasal helmet and leather skirt, chosen distinct shield, hip quiver, recurve bow, hand axe, steel sheen, and complete animation render. | **Staged/review**, not in installed atlas. |
| S-02 | Sentinel ranged/melee projectile and action remaps, team color, combat stats, and voice. | **Open** gameplay and live QA. |
| S-03 | Sentinel jog should read as a run, not repeated hops. | **Double-cadence grounded jog installed 2026-09-27 20:56, awaiting author QA.** It makes two foot-contact strides per native run cycle to match the carrier's longer travel. Of 256 run slots, 248 differ from the prior test pass and eight opening poses are intentionally identical; all 1,623 non-run slots, stock Archer art, and travel speed remain unchanged. Judge foot sliding and cadence against actual movement speed in-game. The newer Sentinel outfit remains separate. |

## Cataphract and Varangian

| ID | Issue | State and acceptance |
| --- | --- | --- |
| C-01 | Cataphract four horse coats, mace/lance split, rare gold lamellar (8 of 56, balanced by coat and weapon), team plume/pennon, armor sound. | **QA.** Logic/art installed; verify distribution, save/load, scale, and sound. |
| C-02 | Team-color cloak with semi-rigid motion, long teardrop shield, and approved barding/helmet polish on the final horse. | **Staged/review**, not accepted in game. |
| C-03 | Lance riders need a lance-specific death and later shield/iconography variants. | **Open.** Current shared death shows a mace. |
| R-01 | Three Varangian loadouts, one-of-each recruitment cycle, Greek/Norse-accented voice set, and replacement armor rustle/clank on all order types. | **QA.** Voice and corrected audio code installed; the author still heard stock Swordsman clank before the latest repair. Test solo and mixed-group orders. |
| R-02 | Nordwar armor, author's chosen helmet with visible face, Danish axe grip, and historically suitable shield emblem; render all three loadouts. | **Staged/review**, not installed. |
| R-03 | Confirm license/attribution for the downloaded Viking sword before any tester build includes its rendered art. | **Open release gate.** |

## Support units, Lord, sound, and balance

| ID | Issue | State and acceptance |
| --- | --- | --- |
| I-01 | Icon Bearer final gold/brass gear, icon motif/team-color decision, and animations. | **3D-approved (2026-10-06): idle, walk, run, cut, arrow and melee deaths on the current outfit**; see art/icon_bearer/ANIMATION_CHECKLIST.md. Installed atlas is still the 2026-09-27 brass build; no new sprites yet. |
| I-03 | Icon Bearer thrust (attack 1, R61): re-simulate the current cape (R85W) and banner (R84D) recipes on the approved motion. | **Closed 2026-10-06:** R94 3D-approved ("Excellent! Much better."): R61 grip restored, wrist tilted so the blade lines up with the arm, sleeves and scabbard as cape colliders. [Review](art/icon_bearer/review/thrust_r92/README.md). |
| I-04 | Icon Bearer one frozen sprite export (FINAL) of every 3D-approved action, including the disease death (slot 113) as the melee death without blood. | **QA: installed 2026-10-07 01:47** (art only, game closed; backup runtime/units/backups/20261007-014726-unit-art; rollback runtime/units/rollback_unit_art.ps1). 1600-frame atlas: walk, run, idle, heal slots as the idle, three deaths; team cloth darkened to the stock troops' range, mask 1.0 (author: "Yeah, I think that's good"). Awaiting the author's in-game check. [R96 colours](art/icon_bearer/review/team_colours_r96/README.md), [export](art/icon_bearer/review/sprites_r95/README.md). installed.json left to its owner (it carries other sessions' uncommitted install records). |
| I-05 | Icon Bearer attacks on the healer carrier: remove direct healing and enable the approved sword thrust/cut without changing stock Healers. | **QA: INSTALLED 2026-10-07 14:04**, separate ByzantineIconBearerController0.1.0 from c7baa4980d; private1024-frame eight-facing atlas and native exact-ID melee targeting/fighter route. Real native acquisition and both attacks pass offline checks; live damage, mouse orders and visual acceptance pending. [Receipt](runtime/icon-bearer/installed.json), [QA/rollback](runtime/icon-bearer/README.md). |
| I-06 | Icon Bearer normal movement must walk at Crossbowman speed; reserve the approved run for a faster edited speed. Faster-speed stride/travel alignment remains to be tested. | **QA: INSTALLED 2026-10-07 14:04**, controller0.1.0 from c7baa4980d. Default tier2 selects walk; sprint only below the live Crossbowman tier. All128 movement phase/facing mappings pass; live default pace and edited-speed stride QA pending. [QA](runtime/icon-bearer/README.md). |
| I-02 | Icon Bearer nearby armor/support aura, costs, and exact-ID stats. | **Open** gameplay. |
| F-01 | Fire Siphoner helmet/armor sheen, gloves, fire projectile, and complete art/team color. | **QA/open.** Current atlas is installed; projectile remap and final polish remain. |
| F-02 | Fire Siphoner spray, clear line of sight, pitch/resource cost, damage, and risk. | **Open** gameplay. |
| F-03 | Fire Siphoner attack sounds spam at every rapid melee damage interval, saturating the mix. | **Open / deferred; producer withdrawn in 0.1.49.** Remove all custom Siphoner attack sounds, with no replacement sound fix. Visual bash cadence is separate from melee DPS. [Failure, evidence, removal and process correction](runtime/units/FIRE_SIPHONER_ATTACK_AUDIO_ISSUE.md); install receipt controls deployment. |
| L-01 | Lord atlas, gilded helmet/portrait, newer masked helmet, animation polish, and correct native-size scale. | **QA/staged.** One-page gilded atlas is installed; masked-helmet variant remains under development. |
| L-02 | Ninth pregame Lord choice, Byzantine/Cathedral style, save/load persistence, and native choices unaffected. | **QA.** Config requires selecting the ninth tile; player and stock-lord trials remain. |
| L-03 | Four Byzantine AI lords with appearance keys, distinct castles, personalities, troop choices, and difficulty. | **Open.** Art/selection framework exists, AI packages and AIVs do not. |
| A-01 | Record and wire approved Greek voice sets for the remaining troops and Lords; preserve special order/refusal lines. | **Open.** Hoplite and Varangian packs are installed; other sheets are scripts, not audio. |
| A-02 | Spear/thud, bow, sword, armor, and horse audio routing without changing stock carriers. | **QA/open.** Spear pack and Varangian order pack are installed; verify actual event playback and add missing unit families. |
| A-03 | Reduce repetitive melee hurt vocals across units and add varied weapon/material contact feedback, including blade-on-polearm-haft and shield/armor hits. | **Open; pain-frequency trial installed.** Author confirmed the 25% filter works in-game on 2026-10-01 but is still too frequent; next trial is 10%. Keep death reactions and existing spear impacts, avoid doubled contact cues, and use author-created ElevenLabs effects for future matchup feedback. Full scope, acceptance checks and trial history: [combat sound issue](runtime/combat-audio/CONTACT_SOUND_ISSUE.md). |
| P-01 | Final per-unit health, armor, speed, melee/ranged damage, gold and equipment costs, exact-ID application, and Garrison prices. | **Open.** [Balance candidate](runtime/BYZANTINE_BALANCE_CANDIDATE.md) is not active; most troops still use carrier combat values. |
| P-02 | Missing/remapped Vanguard javelin, Sentinel/Border Rider arrow, and Fire Siphoner fire projectile art. | **Open** shared art/runtime work. |
| P-03 | Hoplite first-test HP, Spearman's full target-specific melee column, arrow/bolt resistance, and medium jog; a healthy stock Pikeman should beat a healthy Hoplite 1v1. | **Installed/enabled for first playtest 2026-10-01.** [Separate Hoplite balance plugin](runtime/hoplite-balance/README.md) applies 20,000 HP at stock baseline, full live Spearman melee column, 1,100/1,450 arrow/bolt damage taken and an ordinary-walk 3/2 cadence trial. Only saved exact Hoplite tags resolve; shared Preview, ladder work, stock Pikemen and other Byzantine profiles are unchanged. Build, actual-runtime simulated-engine checks (wounds, critical HP, save/load, identity/reuse, melee/projectiles, multiplayer and movement) and all 80 matrix rows pass. Startup activation and new editor/Garrison units, existing wounded units, healing, save/load, repeated duels and solo/group travel remain in-game QA. Tweaker stays disabled. |
| P-04 | Varangian sword/shield, axe/shield and Danish-axe combat profiles. | **Source-only.** 32,000 HP, Crossbowman foot speed, shield-first ranged durability and distinct live Swordsman-column multipliers compile and pass per-hit checks. Verify Swordsman duel margins and all three loadouts in-game before activation. |
| P-05 | Sentinel anti-ranged profile, selected bow-damage bonuses, slower shooting and Spearman melee duel. | **Source-only.** 18,000 HP, 1,500/4,500 arrow/bolt, 22 melee versus Spearman and five target-specific arrow values are documented. Exact projectile ownership and selected bow multipliers compile and pass offline checks; a compatible per-unit Archer firing-rate hook and live QA remain. |
| P-06 | Border Rider harass profile, slower bow, camel bonuses, Maceman duel, mounted speed and no walls. | **Candidate only.** 12,000 HP, 750/7,000 arrow/bolt and target-specific lance values are documented. Bow timing and duel margins need exact-ID implementation and live QA; total production cost remains under review. |
| P-07 | Cataphract 80%-Knight combat profile and spear/mace-specific combat and kill sounds. | **Candidate only.** 16,000 HP, 80% live Knight damage plus armor-target exceptions are documented. The two saved weapon variants must share stats but have distinct exact-ID audio; live Knight/Swordsman/Varangian duels remain. |
| P-08 | Byzantine fire resistance without changing vanilla carrier units. | **Hook design only.** The carrier-wide fire CSV is unsuitable. [Exact-ID Script Extender event route](runtime/stats/FIRE_RESISTANCE_ROUTE.md) is documented; fire-source coverage and in-game resistance remain unverified. |
| P-09 | Vanguard sword and limited-javelin combat profile. | **Combat stats installed for first test; ammunition not active.** Separate `ByzantineVanguardBalance` 0.1.0 targets exact tagged Vanguards: 19,200 HP, intended Varangian/Crossbowman tier-2 speed, 90% live Arabian Swordsman melee row except 100 vs that swordsman, and 350/8,500 arrow/bolt targets. Windowless startup confirms the plugin and save hook load, but no unit/combat QA has run. A separate read-only Vanguard trace is installed and enabled to capture the next manual throw test. The exact-ID saved ammo ledger starts at zero, caps at three and charges confirmed projectile spawns; exact-source cavalry damage requires its accepted receipt. A live cooldown/throw guard, Depot, sprite-kit switching and in-game duels remain. Stock Skirmishers are untouched. |
| P-10 | Munitions Depot, wall/tower refill, hold-fire button, and AI Vanguard supply. | **Open.** Depot refills all three shots; stationed units travel there and return to post, while hold fire preserves ammo. AI needs depot construction, arming before attacks, and cavalry target priority. The native Skirmisher has only a cooldown, so all of this needs exact-ID state and native targeting checks. |
| P-11 | Lamellar as a separate armoury good. | **Source-only ledger and icon; no live good.** Armorer mode should use the heavy-armour iron cost and cycle time to yield two Lamellar (optionally one at each half-cycle); add trade buy/sell, AI purchases, Vanguard recruitment cost and carried worker art in every facing. The virtual stock, exact-worker conversion receipt, trade and recruitment reservation ledger passes offline checks. A 100-pixel normal/hover icon candidate is ready at `art/lamellar/candidate/`. Static audit found the native Heavy Armour addition occurs before the extender's worker-aware drop-off observation, so a new exact-worker cancellable deposit hook is required. Native `eGoods` and stockpile arrays remain fixed. |

## Later Byzantine scope

| ID | Issue | State |
| --- | --- | --- |
| X-01 | Caltrops defensive building. | **Later.** |
| X-02 | Byzantine seaside objects, fishing wharf/harbour, moored dromons, coastal Greek-fire emplacement. | **Later.** |
| X-03 | Arabian Mamluk mounted archer and any wider cross-faction economy/production mod. | **Later, separate scope.** |

Sources for this ledger: [current installed status](CURRENT_STATUS.md), [design](DESIGN.md), [animation coverage](art/ANIMATION_TRACKER.md), [Border Rider audit](art/border_rider/ANIMATION_COMPLETION_AUDIT.md), and [night work tracker](art/NIGHT_2026-09-27.md). The older handoff and animation tables include stale install claims; the live receipts control deployment status.

## Landscape companion

| ID | Issue | State and acceptance |
| --- | --- | --- |
| L-00 | Landscape companion: Mediterranean terrain and mixed placement palettes | **QA** - Companion unified0.4.0 INSTALLED2026-10-07 from a5d32c9; receipt/status1c44e8c. Replaces rejected tree-only selector and global ground switch with one Landscape dropdown for future terrain/object/building placements only. G/T/B metadata preserves mixed styles through save/load; approved oak and all2812 installed art/data files unchanged.28 palette/playback,16 installed metadata and22 emulated native cell checks; no game launch, live mixed-placement/rotation/reload/Skirmish QA pending. ../shcde-landscape-themes/ISSUES.md L-18/L-19 and runtime/out/unified-palettes-r3-installed.json |

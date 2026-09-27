# Byzantine mod issue ledger

Last reconciled 2026-09-27 after the 18:34 ByzantinePreview install. This is the full Byzantine backlog; [CURRENT_STATUS.md](CURRENT_STATUS.md) records exact installed versions, receipts, and the immediate live-QA queue. An issue is not complete until the author accepts it in game. `QA` means installed but not accepted; `staged` means built outside the game; `open` means implementation remains; `later` means intentionally deferred. The earlier Crusader Expansion mod is a separate project.

The 18:34 Preview reinstall restored the earlier, brighter Hoplite pages and installed a provisional new Border Rider horse. The darker Hoplite candidate remains in the 18:34 backup. Do not describe that color as currently installed. Some atlas pixels in the installed Preview are from uncommitted Lord and Border Rider outputs, so its `sourceCommit` alone is insufficient to reproduce the package.

## Deployment, editor, and recruitment

| ID | Issue | State and acceptance |
| --- | --- | --- |
| D-01 | Make every install receipt accurately identify all inputs, and prevent full Preview reinstalls from overwriting a separately approved Hoplite art correction. | **Open.** The 18:34 install reverted the 18:18 darker pages. Reapply the isolated two-atlas color candidate only after the current horse install is judged. |
| D-02 | Prove all eight Byzantine identities coexist with stock units without changing their carrier art, voices, stats, or placement. | **QA.** Exact-ID paths are present; test mixed groups, stock carriers, and save/load. |
| D-03 | Package a reproducible tester release after approved art and code are committed. | **Open.** Current Preview receipt lists uncommitted atlas inputs; version 0.1.8 was reused. |
| D-04 | Give every troop helmet a readable polished-metal sheen at sprite scale, while keeping brass helmets brass. | **Review/QA.** Several current art passes have it; newer gear still needs consistent final renders and in-game comparison. |
| E-01 | Native-style Byzantine editor tab with the spear-shield icon, hover/selection states, page sound, ten full-body choices for eight troop types, correct order, and Byzantine placement preview. | **QA.** Confirm every button, preview, and stock-tab restoration. |
| E-02 | Cheer button for comparing our troops with all stock troops. | **Open.** Current audition does not reach every native unit. |
| G-01 | Imperial Garrison as a separate native building with eight recruits in the agreed order, Bedouin panel placeholder, equipment/gold payments, native Barracks coexistence, and save/load. | **QA of experimental 0.4.5.** Place on a disposable map and test each slot, resources, footprint, selection, and persistence. Prices are provisional. |
| G-02 | Bespoke Byzantine recruitment panel. | **Later.** Native Bedouin panel remains the approved placeholder. |

## Hoplite

| ID | Issue | State and acceptance |
| --- | --- | --- |
| H-01 | Verify 0.90 size, smaller chest arrow, all-facing alert, Greek voice, spear impact, shield/team color and current idle timing against stock Pikeman and Archer. | **QA.** Files installed, but the 18:34 package has not been seen in game. |
| H-02 | Darker, Archer-like team color for both main and alert art. | **Staged / deployment regression.** Verified 10% darker pages were installed at 18:18 and overwritten at 18:34; backup and isolated candidate survive. |
| H-03 | Relaxed idle: clear shield/hand clipping. | **Staged**, not installed. |
| H-04 | Dig/fill: correct hand position, dirt throughout the shovel carry, and shield alignment on the back. | **Staged** art; live dig/fill route still needs a trace. |
| H-05 | Medium jog between Archer and Crossbowman speed, with walking when grouped with slower troops. | **Staged** jog art; runtime movement gate remains open. |
| H-06 | Ladder climb/fall with the shield on the back. | **Open** art/runtime route. |
| H-07 | Smoother, longer, less jerky spear thrusts and metal helmet sheen. | **Open** refinement and native-size QA. |
| H-08 | Victory/cheer trigger and final action timing. | **Open** live check; shared Cheer coverage is E-02. |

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
| V-01 | Vanguard look 2: pointed steel helmet, belt-length lamellar, team-color padded shoulder/skirt, brown sleeves/trousers/boots, sheath, team-color kite shield, Magpie sword, and properly gripped sulitsa javelins. | **Staged/review.** Installed atlas is look 1; full look-2 pack and native-size QA remain. |
| V-02 | Complete javelin system: start empty, three-round capacity, 3/2/1/0 visible kit, sword in melee, anti-cavalry damage, and Munitions Depot refill/auto-return to wall post. | **Open.** Partial art exists; count logic and depot are not active. |
| V-03 | Aimed throw and relaxed idles: javelin spin, sword glance, practice swing, with correct cadence. | **Staged/open.** Scheduler exists but installed atlas lacks the three special clips. |
| V-04 | Vanguards refuse moat digging/filling without affecting Skirmishers; Greek refusal voice. | **Source only.** Rule committed in ByzantineUnits 0.1.24, live install is 0.1.23. Voice lines are text, not recordings. |
| V-05 | Hold-fire command and cancel-javelin icon. | **Open** research/implementation. |
| S-01 | Sentinel look 2: Faolan nasal helmet and leather skirt, chosen distinct shield, hip quiver, recurve bow, hand axe, steel sheen, and complete animation render. | **Staged/review**, not in installed atlas. |
| S-02 | Sentinel ranged/melee projectile and action remaps, team color, combat stats, and voice. | **Open** gameplay and live QA. |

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
| I-01 | Icon Bearer final gold/brass gear, icon motif/team-color decision, and animations. | **Review/open.** Current atlas is installed; final look and motif need acceptance. |
| I-02 | Icon Bearer nearby armor/support aura, costs, and exact-ID stats. | **Open** gameplay. |
| F-01 | Fire Siphoner helmet/armor sheen, gloves, fire projectile, and complete art/team color. | **QA/open.** Current atlas is installed; projectile remap and final polish remain. |
| F-02 | Fire Siphoner spray, clear line of sight, pitch/resource cost, damage, and risk. | **Open** gameplay. |
| L-01 | Lord atlas, gilded helmet/portrait, newer masked helmet, animation polish, and correct native-size scale. | **QA/staged.** One-page gilded atlas is installed; masked-helmet variant remains under development. |
| L-02 | Ninth pregame Lord choice, Byzantine/Cathedral style, save/load persistence, and native choices unaffected. | **QA.** Config requires selecting the ninth tile; player and stock-lord trials remain. |
| L-03 | Four Byzantine AI lords with appearance keys, distinct castles, personalities, troop choices, and difficulty. | **Open.** Art/selection framework exists, AI packages and AIVs do not. |
| A-01 | Record and wire approved Greek voice sets for the remaining troops and Lords; preserve special order/refusal lines. | **Open.** Hoplite and Varangian packs are installed; other sheets are scripts, not audio. |
| A-02 | Spear/thud, bow, sword, armor, and horse audio routing without changing stock carriers. | **QA/open.** Spear pack and Varangian order pack are installed; verify actual event playback and add missing unit families. |
| P-01 | Final per-unit health, armor, speed, melee/ranged damage, gold and equipment costs, exact-ID application, and Garrison prices. | **Open.** [Balance candidate](runtime/BYZANTINE_BALANCE_CANDIDATE.md) is not active; most troops still use carrier combat values. |
| P-02 | Missing/remapped Vanguard javelin, Sentinel/Border Rider arrow, and Fire Siphoner fire projectile art. | **Open** shared art/runtime work. |

## Later Byzantine scope

| ID | Issue | State |
| --- | --- | --- |
| X-01 | Caltrops defensive building. | **Later.** |
| X-02 | Byzantine seaside objects, fishing wharf/harbour, moored dromons, coastal Greek-fire emplacement. | **Later.** |
| X-03 | Arabian Mamluk mounted archer and any wider cross-faction economy/production mod. | **Later, separate scope.** |

Sources for this ledger: [current installed status](CURRENT_STATUS.md), [design](DESIGN.md), [animation coverage](art/ANIMATION_TRACKER.md), [Border Rider audit](art/border_rider/ANIMATION_COMPLETION_AUDIT.md), and [night work tracker](art/NIGHT_2026-09-27.md). The older handoff and animation tables include stale install claims; the live receipts control deployment status.

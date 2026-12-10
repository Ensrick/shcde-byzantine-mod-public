# Byzantine custom resource system: specification

Prepared by Claude for xCara, 2026-12-10, from the author's designs and the project's code. Sections marked [Specified by Claude] complete gaps the author deferred to Claude; they are proposals for the builder to confirm in game.

**How to read this document.** Every rule and most facts carry one of three tags:

- [Author decision]: the author said or approved it. The source is cited.
- [Current build]: what exists today (installed, built, prototyped or only drafted), with the evidence cited.
- [Specified by Claude]: a design completion made because the author deferred the gaps to Claude on 2026-12-10. Each one gives its reasoning, and the author can overrule any of them.

A tag may carry a short qualifier, for example [Current build: 0.2.9.1] or [Specified by Claude, adopting draft contract rule 3]. [unverified] marks a claim nobody has checked. Paths are relative to a named repository, and each section says which repository it means by default. Most cited files are in private repositories; see "Where things are" at the end.

**Chat and message sources.** Some author decisions exist only in chats. "Chat" (or "Codex thread 01a12c50") is the author's Codex thread "SHCDE - Butcher" of 2026-10-11, cited by UTC time, for example "Chat 22:44Z". "Codex thread 01a0fa84" is their Codex thread of 2026-10-02, also in UTC. "DM" is the author's Discord direct-message conversation with xCara, cited by date and US Central time. These are chat records, not repository files. The "Author decisions, 2026-10-11" list in shcde-byzantine-mod `docs/design/LIVESTOCK_ECONOMY.md` lines 8-34 is a Codex (Sol) write-up of the first thread. Where it says more than the author's own chat words, this document tags the extra points [Specified by Claude, adopting the Codex write-up].

The author's game was checked on 2026-12-10: Script Extender 2.15.2 and APIShared 0.84.0 are installed, both since 2026-12-09 (shcde-byzantine-mod `WORK_LOG.md:4578`). The newest APIShared release is 0.84.1; the custom-goods services this document relies on (NativeStorage, stockpile sectors, stored workshop output, PaintEvents and others) exist only on the APIShared `develop` branch. See "How a custom good works".

xCara has since released their own chains (xCara Core, Honey & Candles and Sheep & Cloth 1.0.0). They need APIShared 0.87.0 or newer and overlap with several resources here; see "xCara's existing chains and how this spec fits them".

**Contents**

1. At a glance
2. How the resources connect
3. Medium armour (Lamellar), made by the Armourer
4. Rawhide (Stockpile good, the Tanner's input for Leather Armour)
5. Hunter Rawhide drop-off (the Hunter's second product)
6. Butcher building (Meat plus Rawhide from one animal)
7. Pig and sheep pastures (culture livestock)
8. Fishing Wharf and fishing boat (Fish production)
9. Fish (a distinct fifth food in the Granary)
10. Imperial Arsenal (Munitions Depot): Vanguard javelins and Fire Siphoner Greek-fire fuel
11. Cheaper horse supply (Rouncy Stable) for Border Riders
12. Later production mod (custom production for all unit types)
13. Carried-goods worker sprites (showing a new good in a 2D worker's hands)
14. How a custom good works
15. How our 2D units carry things (the 3D route)
16. xCara's existing chains and how this spec fits them
17. Build order
18. Open decisions for the author
19. Where things are

## At a glance

Stages: **Installed** (in the author's game), **Built** (code exists, not installed), **Prototype** (partial or switched-off code), **Designed** (a written design, no game code), **Idea** (the author's idea only).

| Resource | What it does | Stage today | What is still needed |
|---|---|---|---|
| Medium armour (Lamellar), made by the Armourer | A second product for the native Armourer: 1 iron makes 2 suits before the native yield bonuses, so 2 to 4 by game mode and fear (Medium rule 7). Stored in the Armoury, traded by hand at the Market, and paid by the Cataphract and the Icon Bearer | **Installed**, singleplayer: ByzantineArmorerUI 0.2.7 and ByzantineMediumGoods 0.1.4 (2026-12-03). The APIShared route is **Built** but switched off. Author acceptance pending | Live acceptance; a public write-up of the carry method; the move to APIShared once a release has NativeStorage and stored workshop output (closes defect P-11); Byzantine AI rules |
| Rawhide | The Stockpile good (native good 5, cow hides) that the Tanner turns into Leather Armour (1 hide per native Tanner charge) | **Installed**: Byzantine Rawhide 0.1.2 moves Tanner hides to the Stockpile by bookkeeping and shows a temporary "Hide N" label. Author QA pending; defect RAWHIDE-01 open | Fix RAWHIDE-01; the "Rawhide" name, icon and pile in game; a Tanner status line; real producers (Hunter, Butcher); the visible Tanner pickup trip |
| Hunter Rawhide drop-off | Each hunted carcass also gives Rawhide, which the Hunter carries to the Stockpile after the Meat | **Designed** (author decisions 2026-10-11); offline cargo model only | Log-only shadow mode; an APIShared worker hold/errand service; the Stockpile errand and deposit; hide-carry art later |
| Butcher's Shop | A new Food building: one pasture animal (a dairy cow only if allowed) becomes Meat for the Granary plus Rawhide for the Stockpile, twice the leather of direct Tanner slaughter | **Designed**; offline policy prototype only | A gate test that picks the hunting route (Path A or B); a cows-only first shop; the visible Rawhide trip; pigs and sheep; art |
| Pig and sheep pastures | Farm buildings that raise pigs (Crusader lords) or sheep (Arab lords) for the Butcher and the Tanner | **Designed**; CC0 donor 3D models staged, not approved | A native Dairy Farm audit; a logged greybox pasture; the Tanner priority gate; sprites and building tiles |
| Fishing Wharf and fishing boat | A coastal building: a boat with 5 crew fishes, and one crew member walks the catch (12 Fish per voyage) to a Granary | **Installed**: ByzantineNaval 0.2.9.1 with one stop per voyage, proven in a test fixture only, author review pending. The multi-stop voyage is **Built** on naval `main` 0.2.11, not installed | Loss rules, boat cost and spot reservation; the author's live check; Wharf art and panel; boat and fishermen sprites |
| Fish | A fifth food with its own Granary ledger, icon and manual Market trade | **Installed** for storage, display and trade (Naval 0.2.9.1); not edible | A food-cycle audit; eating, variety and an allow toggle; Granary piles; shared Granary capacity |
| Imperial Arsenal (Munitions Depot) | A service building: free javelin refills for Vanguards (3 at most) and Greek-fire refills for Fire Siphoners (1 raw pitch per tank) | **Prototype**: ByzantineOrdnance 0.1.0, source only, off by default, not installed | Fix the javelin limiter's known faults; a military-menu icon and a castle-area check; automatic wall trips; AI arming; fuel after the Fire stream passes its QA |
| Cheaper horse supply (Rouncy Stable) | Breeds cheap light horses (the proposal's experimental values: 1 per minute, up to 4 per stable) that Border Riders use up when recruited | **Idea** (the author was "considering" it, 2026-10-02) | The author's yes, or the no-horse fallback; a provider plugin; the Garrison bill change; static art |
| Later production mod | The owner's lord decides whether Garrison and Barracks troops pay with Armory goods or with gold only; optional axes and javelins as goods (Claude's phase 2, off by default, against the author's "no javelins, no axes", `DESIGN.md` line 398) | **Idea** (2026-09-24) | A lord-status query and a Garrison bill hook in the Byzantine mod; then the plugin in two phases |
| Carried-goods worker sprites | Shows a worker carrying the custom good he really carries | **Installed** for the Armourer's Medium carry (since ArmorerUI 0.2.1, not yet seen painting in game); the fisherman is in 3D review; none for the others | Prove the Medium carry in game; publish the Route A method; the Hunter and Tanner hide sets |

## How the resources connect

Paths in this section are in shcde-byzantine-mod unless another repository is named.

```text
LIVESTOCK AND LEATHER
  Hunter's Hut       --(Meat)-------------------------------> Granary
  Hunter's Hut       --(Rawhide, after the Meat)------------> Stockpile
  Pig Farm or Sheep Pasture --(grown animal)----------------> Butcher's Shop
  Dairy Farm         --(cow, only if "Use dairy cattle")----> Butcher's Shop
  Butcher's Shop     --(Meat)-------------------------------> Granary
  Butcher's Shop     --(Rawhide)----------------------------> Stockpile
  Stockpile          --(Rawhide)----------------------------> Tanner's Workshop
  Tanner's Workshop  --(Leather Armour)---------------------> Armoury
  With no Butcher, the Tanner uses stored Rawhide, then a pasture animal, then a dairy cow.

FISH
  Fishing Wharf and boat --(Fish, walked by one crew member)-> Granary
  Granary            --(Fish, once it is edible)------------> population
  Granary           <--(Fish, bought and sold)-------------> Market

ARMOUR, HORSES AND SUPPLY
  Iron mine or Market --(iron)------------------------------> Armourer's workshop set to Medium
  Armourer           --(Medium armour)----------------------> Armoury
  Armoury           <--(Medium armour, bought and sold)----> Market
  Armoury            --(spear, bow, leather, sword, mace, Medium)--> Imperial Garrison
  Native Stables     --(horse)------------------------------> Imperial Garrison (Cataphract)
  Rouncy Stable      --(light horse, idea only)-------------> Imperial Garrison (Border Rider)
  Stockpile          --(raw pitch)--------------------------> Imperial Garrison (Fire Siphoner)
  Stockpile          --(raw pitch, 1 per fuel refill)-------> Imperial Arsenal
  Imperial Arsenal   --(javelins free, Greek-fire fuel)-----> Vanguard, Fire Siphoner

LATER
  Production mod: the owner's lord decides whether Garrison and Barracks bills take Armory goods or gold only.
```

1. **Hunter's Hut to Granary and Stockpile.** The Hunter delivers Meat as in vanilla, then carries Rawhide to the Stockpile [Author decision] (Chat 22:47Z; DM 2026-12-09 13:52: "Hunters also bring back Rawhide with each Meat delivery"). Exactly one award per carcass is [Specified by Claude, adopting the Codex write-up] (`docs/design/LIVESTOCK_ECONOMY.md` lines 29-30). See "Hunter Rawhide drop-off".
2. **Pastures to Butcher's Shop.** Crusader lords raise pigs and Arab lords raise sheep, and the Butcher takes a grown pasture animal before any dairy cow [Author decision] (Chat 20:41Z to 22:44Z; `LIVESTOCK_ECONOMY.md` lines 10-17). See "Pig and sheep pastures".
3. **Dairy Farm to Butcher's Shop.** The Butcher takes a dairy cow only when no pasture animal is eligible and the player has switched "Use dairy cattle" on [Author decision] (Chat 22:44Z; `LIVESTOCK_ECONOMY.md` lines 13-17).
4. **Butcher's Shop to Granary and Stockpile.** One animal gives Meat and Rawhide in one job, and the Butcher route gives twice the leather per animal of direct Tanner slaughter [Author decision] (Chat 21:46Z and 22:44Z; `LIVESTOCK_ECONOMY.md` lines 23-26 and 31-34); doing both in one indivisible job is [Specified by Claude, adopting the Codex write-up]. See "Butcher building".
5. **Stockpile to Tanner's Workshop.** The Tanner turns Rawhide into the existing Leather Armour, and while the owner has a Butcher he waits for Rawhide instead of slaughtering [Author decision] (Chat 21:46Z and 22:44Z). One hide per native Tanner charge is [Current build, native] (SHCDE-APIShared `docs/WEAPON_PRODUCTION.md` line 55). Without a Butcher he uses stored Rawhide first [Specified by Claude, adopting the Codex write-up, `LIVESTOCK_ECONOMY.md` lines 20-21; it matches the author's DM of 2026-12-09 13:52, "the game's logic checks if the stockpile has any first"], then a pasture animal, then a dairy cow [Author decision, Chat 22:44Z]. That a paused Butcher still counts as present is [Specified by Claude, adopting the Codex write-up, lines 21-22] and needs the author's ruling. See "Rawhide".
6. **Tanner's Workshop to Armoury.** Leather Armour is the native good, stored natively; the Hoplite and the Sentinel pay it at the Garrison [Current build] (`runtime/garrison/src/GarrisonRecruitment.cs`, the `Entries` table).
7. **Iron to the Armourer to the Armoury.** Set to Medium, the native Armourer turns 1 iron into 2 suits [Author decision] (`runtime/economy/LAMELLAR_ROUTE.md` lines 9-15), before the native yield bonuses (Medium rule 7), and carries them to an Armoury, where Medium shares the 50 slots with native goods [Current build] (`runtime/economy/armorer-ui/MediumState.cs` line 50). See "Medium armour".
8. **Armoury to Imperial Garrison.** Garrison troops pay Armory goods; Medium is paid only by the Cataphract and the Icon Bearer [Author decision] (`DESIGN.md` lines 201-216). The installed bills for all eight units are listed in "Later production mod", section 4b.
9. **Armoury and Granary to Market.** Medium trades by hand at 30 buy / 15 sell per suit in lots of 5 [Current build] (`runtime/economy/ADDING_GOODS.md` lines 20-22). Fish trades at 4 / 2 per Fish today [Current build], with 8 / 4 proposed [Specified by Claude] (see "Fish", rule 21).
10. **Fishing Wharf to Granary.** A boat with 5 crew fishes, and one crew member walks the whole catch to the nearest owned Granary with room [Current build: 0.2.9.1] (shcde-naval-mod `runtime/src/FishingController.cs` lines 209-234 at the installed tag `naval-0.2.9.1-installed`; lines 246-281 on `main`). See "Fishing Wharf and fishing boat".
11. **Granary to population.** Fish is not eaten yet [Current build] (shcde-naval-mod `ISSUES.md` N-12); "Fish" specifies how it joins the native food rotation [Specified by Claude].
12. **Stables to Imperial Garrison.** The Cataphract uses a native stable horse [Author decision] (`DESIGN.md` line 211). The Border Rider would use a light horse from a Rouncy Stable if the author approves that idea; see "Cheaper horse supply (Rouncy Stable)".
13. **Stockpile pitch to Garrison and Arsenal.** The Fire Siphoner costs 350 gold plus 1 raw pitch at recruitment [Current build] (`runtime/garrison/src/GarrisonRecruitment.cs` lines 118-119), and each fuel refill at the Imperial Arsenal costs 1 raw pitch [Specified by Claude].
14. **Imperial Arsenal to troops.** Vanguards start with no javelins and collect 3 at the Arsenal for free [Author decision] (`DESIGN.md` lines 267 and 350-354). The same building refills Fire Siphoner fuel [Author decision, 2026-10-09 request] (`runtime/ordnance-depot/README.md` lines 5-7); the price of 1 raw pitch per refill is [Specified by Claude]. See "Imperial Arsenal".
15. **Production mod.** Later, the owner's lord decides whether these bills use Armory goods or gold only [Author decision] (`DESIGN.md` lines 388-395). See "Later production mod".

## Medium armour (Lamellar), made by the Armourer

**Status in one line:** this is the only custom resource that is mostly built. It is installed for singleplayer as ByzantineArmorerUI 0.2.7 plus ByzantineMediumGoods 0.1.4 (2026-12-03, receipt `shcde-byzantine-mod/runtime/abi/receipts/20261203-174550.json`, AbiCheck PASS), and the author has not yet accepted it in game. It is also the worked example for every other custom good, most of all for how a 2D worker is made to carry a new item.

### 1. What it is and why it matters

Medium armour is a new Armory good: a lamellar or scale cuirass, one item covering both. Its player-facing name is "Medium armor". The native Armourer's workshop gets a second product, picked on its own panel: Heavy armour as before, or Medium armour, where one iron becomes two suits instead of one. The Byzantine elite (Cataphract and Icon Bearer) needs Medium instead of the native Heavy armour, because the Heavy armour art (a shield with a cross) reads as Crusader. The gameplay point is that every Armourer and every iron bar becomes a choice. Heavy stays the native armour and sells for more per suit. Medium is cheaper per suit and is the only way to recruit the Byzantine elite. The Cataphract becomes a three-chain unit: iron through the Armourer, a mace from the Blacksmith, and a horse from the Stable. The market also gains a mid-priced armour that a player short of iron can buy.

### 2. Production chain

| Step | Building | Worker | Input | Output | Stored in | Used by |
|---|---|---|---|---|---|---|
| 1 | Iron mine or Market (native, unchanged) | Native iron worker, or the player | - | Iron | Stockpile | Armourer (and the native Blacksmith) |
| 2 | Armourer's workshop set to Medium (native building, new panel choice) | Native Armourer | 1 iron per batch | 2 suits per batch before the native yield bonuses: 2 to 4 by game mode and fear (rule 7) | Workshop until pickup | - |
| 3 | Walk to an Armory | Same Armourer, shown with the Medium carry art | The whole batch | One trip with all suits | Native Armory: shares its 50 slots, own rack pile | - |
| 4 | Market (native trade screen) | Player only (no worker) | Gold, or suits | Suits, or gold, in lots of 5 | Armory | - |
| 5 | Imperial Garrison (Byzantine barracks) | - | 1 Medium plus the rest of the unit's bill | Cataphract or Icon Bearer | - | Final consumer |

Nothing else is made from Medium. Heavy armour production, storage and trade stay fully native for every player.

### 3. Rules

**Identity**

1. [Author decision] One stock item covers both scale mail and lamellar; the player sees "Medium armor". Code identifiers that say "Lamellar" are historical names, not a second good (`shcde-byzantine-mod/runtime/economy/MEDIUM_ARMOR_SCOPE.md` lines 86-94).
2. [Author decision] No Imperial Garrison unit needs Heavy (metal) armour. The Cataphract's former Heavy requirement is replaced by Medium (`shcde-byzantine-mod/DESIGN.md` lines 194-197).
3. [Current build] Medium has no native goods number. The native goods list ends with Heavy armour (good 24, `STORED_METAL_ARMOUR`), and adding a number to that list does not grow the game's stock, trade, AI or save arrays. Medium therefore lives in the mod's own saved ledger (a ledger here means the mod's own saved stock count) and is never passed into native goods arrays (`shcde-byzantine-mod/runtime/economy/LAMELLAR_ROUTE.md`, section after "The author wants").

**Production**

4. [Author decision] The Armourer chooses Heavy or Medium, like the Fletcher's bow or crossbow choice, on the workshop's own panel using native GUI: "When I click on it, I should see those two options using native GUI" (`LAMELLAR_ROUTE.md` lines 9-15; `shcde-byzantine-mod/runtime/economy/ARMORER_NATIVE_UI.md` line 211). [Current build] Two native radio buttons in the Blacksmith's button style, 57 px, at the Blacksmith's 380/437 px positions; the choice is saved per workshop.
5. [Author decision] Ordinary Heavy production stays exactly as it is.
6. [Current build] A choice applies from the next batch. A batch already forging, and suits already being carried, keep their identity (`ARMORER_NATIVE_UI.md`, 0.2.0 section).
7. [Author decision] One iron makes two Medium suits (`LAMELLAR_ROUTE.md` lines 9-15). [Current build] That 2 is the base before the native yield bonuses. At pickup the Armourer calls the native worker-yield routine `0x18D940(worker, 1, 1)` (`MEDIUM_ARMOR_RESEARCH_2026-10-02.md` line 71), and the plugin's Pre handler on the Script Extender's `OnCalculateBonusYield` event replaces the base 1 with the configured `Yield=2` (`runtime/economy/armorer-ui/MediumEconomy.cs` lines 354-357; `Plugin.cs` line 43: "Suits per iron before native productivity bonus"). So Medium gets exactly the bonuses Heavy gets. Per Serpens66's third-party static audit of that routine (`HUNTER_PREY_RULES.md` lines 85-93; full path under "Hunter Rawhide drop-off", section 2), the percent is max(100, productivity), where productivity is 100 - 10 x the fear level (150 at fear -5), plus 50 in skirmish and multiplayer when the caller sets the bonus flag, as the Armourer does. Fractions stay with the worker for his next pickup. APIShared documents the same mode check and per-call flag (SHCDE-APIShared `docs/WORKER_PRODUCTION_BONUS.md` lines 63-66 and 99-101, develop). Expected suits per batch, a static audit result, not measured in game:

    | Mode | No fear factor | Fear -5 |
    |---|---|---|
    | Single-player mission | 2 | 3 |
    | Skirmish (also multiplayer, where Medium is off, rule 22) | 3 | 4 |

    Acceptance test 17 measures these values.
8. [Specified by Claude] Forging time is the native Heavy armour cycle. The 1.5x longer cycle in the 2026-10-02 balance proposal is not adopted for v1. Reasons: (a) this is what the author has played; (b) at native time and 30 gold per suit, one Armourer cycle yields 2 x 30 = 60 gold of Medium against 58 for one Heavy suit, so neither product is a free upgrade over the other; (c) the private code has no safe timer, because the native helper at 0xB6240 is not a complete forging timer (`shcde-byzantine-mod/runtime/economy/MEDIUM_ARMOR_RESEARCH_2026-10-02.md`); (d) APIShared's import of in-progress batches from old saves only accepts recipes on native timing (`WorkTicks == null`, `SHCDE-APIShared/docs/WEAPON_PRODUCTION.md` on develop, "Adopt an already-paid legacy manufacturing charge"). If the author later wants a slower cycle, APIShared's `workTicks` setting is the supported knob, but only for new worlds.
9. [Specified by Claude] The whole batch (2 to 4, rule 7) is carried in one trip in v1. The "one suit per half-cycle" variant is deferred, not dropped: the route note records the author's wish that "The preferred later variant delivers one Lamellar each half-cycle while consuming only one iron for both" (`LAMELLAR_ROUTE.md` lines 9-12), and the balance proposal starts by "initially depositing the pair together" (`runtime/BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md` line 70). Reason for deferring: the variant needs extra saved per-workshop state (iron reserved, half delivered) with refund edge cases. Whether and when to build it is open decision 37.

**Carry and storage**

10. [Author decision] The worker visibly carries Medium in every facing. The native workbench animation stays unchanged; the carried shield is replaced by the lamellar chest with shoulder pieces, shown on its side (`shcde-byzantine-mod/art/medium_armor/README.md` lines 126-130; `approval_status.json` key `workbench`).
11. [Current build] The worker walks to an Armory with room. If it fills up or disappears, he keeps the load and searches again. Finished suits waiting in the workshop survive replacement of the worker (`ARMORER_NATIVE_UI.md`, 0.2.0 section).
12. [Current build] Medium shares each Armory's 50 slots with all native goods: free space = 50 minus native stock minus Medium stock (`shcde-byzantine-mod/runtime/economy/armorer-ui/MediumState.cs` line 50).
13. [Author decision] Medium has its own Armory stock icon and its own rack piles. Leather keeps its native rack art ("Leather armor in the armory is now looking exactly the same as lamellar. Fix", `art/medium_armor/approval_status.json` key `market_and_rack_fix_r13`).
14. [Specified by Claude] The native Armory shows at most four rack piles. When many goods are stocked, Medium (like any native good) may not get a pile; the stock count is still correct. This is accepted as native behaviour.

**Trade**

15. [Author decision] Medium has its own buy and sell entry (`LAMELLAR_ROUTE.md` lines 9-15). [Current build] Manual trading in the native trade screen, placed between Leather and Heavy. One click trades 5 and Shift trades 25. It needs an owned market, enough gold and enough shared Armory space, and a trade happens completely or not at all (`shcde-byzantine-mod/runtime/economy/ADDING_GOODS.md`, "Define the good before touching its menu").
16. [Specified by Claude] Prices stay at 30 buy / 15 sell per suit (see Numbers).
17. [Specified by Claude] No auto-trade in v1; the native auto-trade switch stays hidden for Medium. Auto-trade needs its own saved threshold and execution path (`ADDING_GOODS.md`).

**Consumers**

18. [Author decision] Only the Cataphract (mace + Medium + native stable horse) and the Icon Bearer (sword + Medium + a very expensive gold fee) use Medium (`DESIGN.md` lines 201-216). Medium for the Sentinel, Vanguard and Fire Siphoner is only a recommendation, not accepted; the Vanguard stays gold + sword. The older "Vanguard recruitment cost" line in `LAMELLAR_ROUTE.md` is superseded by these 2026-10-02 decisions.
19. [Current build] The Garrison debits 1 Medium only after the native purchase has succeeded, while holding the game's simulation lock, so nothing else can change the stock in between. The unit's receipt records `MediumArmorPaid = 1`, and the Garrison panel lists "1 medium armour" (`shcde-byzantine-mod/runtime/garrison/src/GarrisonRecruitment.cs` lines 168-190; `GarrisonRecruitmentPanel.cs` line 239).

**Losses**

20. [Specified by Claude] Suits being carried are lost if the carrier dies. Medium in an Armory that is destroyed or captured is lost. This is the current build's rule and also APIShared NativeStorage's rule ("Destroyed, reused, captured or retyped buildings lose their associated virtual" stock, `SHCDE-APIShared/docs/NATIVE_STORAGE.md`, "Lifetime, losses and saves"), so it will not change on migration. Whether native Heavy stock behaves the same way is [unverified]; acceptance test 10 checks it.

**AI**

21. [Author decision] Medium needs AI purchase behaviour (`LAMELLAR_ROUTE.md` lines 9-15). [Specified by Claude] How (an AI lord counts as Byzantine only when the shared lord query in "Later production mod", section 6.1, says so; while it cannot tell, he counts as non-Byzantine):
    - Non-Byzantine AI lords never make, buy, sell or hold Medium, and their Armourers stay on Heavy. They have no unit that uses it, and native AI purchase queues only handle native goods (`LAMELLAR_ROUTE.md`, step 6).
    - A Byzantine AI lord computes a shortfall each planning pass: planned but not yet recruited Cataphracts and Icon Bearers, minus Medium in its Armories, minus suits being forged or carried. If the shortfall is above 0, it switches one Armourer (the lowest building number, so every machine picks the same one) to Medium. When the shortfall reaches 0 for a full batch, it switches back to Heavy.
    - If the shortfall is 5 or more and the lord owns a market, it buys one lot of 5 (150 gold), but only if its gold after paying still covers the gold fees of its planned recruits plus 100. At most one lot per 2 in-game minutes. It never sells Medium.

**Multiplayer**

22. [Specified by Claude] Medium is singleplayer only in v1. In a multiplayer game the Armourer shows only the native panel (no Medium button), the market has no Medium entry, and the Cataphract and Icon Bearer offers are shown but unavailable, with the reason "Needs Medium armor (singleplayer only)". [Current build] The offers are already blocked: the Garrison's bridge reports stock -1 when the Medium economy is unavailable (`shcde-byzantine-mod/runtime/garrison/src/MediumArmorBridge.cs` line 28); whether the panel shows a reason is [unverified]. No fallback bill: a Heavy fallback would break rule 2, and a gold-only fallback changes balance, which is the author's call.

**Score and scenarios**

23. [Author decision] Score-screen entries and per-scenario enable/disable options, covering restricted maps and every surface a new good touches (`shcde-byzantine-mod/runtime/economy/goods-integration/README.md` lines 3-5). [Current build] A per-map Medium trade switch (saved with the map, with an On/Off cell in the native editor) and separate Medium result counters are installed.
24. [Specified by Claude] Medium counts only in its own result rows. It does not add to the native "weapons produced" total or the native store-1000-weapons achievement. The APIShared route skips those counters on purpose because they "would describe an item which was not delivered" (`WEAPON_PRODUCTION.md`, "Produce a registered custom good"). Today's private build still lets the native code increment that counter on Medium deliveries (defect P-11, see section 6); the migration removes that.
25. [Specified by Claude] Scenario rules for v1: Medium production is available wherever the Armourer is, and on the APIShared route a map that bans the Heavy armour recipe also bans Medium, because recipe restrictions follow their native template (`WEAPON_PRODUCTION.md`, "Produce a registered custom good"). Medium trading keeps its own per-map switch and never inherits Leather or Heavy trade rules (`ADDING_GOODS.md`). Starting Medium stock defaults to 0 and is a later editor feature (the code exists but is not active, `shcde-byzantine-mod/WORK_LOG.md` line 2408). Objectives and triggers that mention Medium are out of scope for v1.

**Presentation and platform**

26. [Specified by Claude] The name "Medium armor" and the custom failure messages are English only in v1. Localization keys come when the mod adds other languages.
27. [Specified by Claude] The private code path stays until an APIShared release contains NativeStorage and stored-output production; then Medium moves onto APIShared (section 6). The remaining private fix for P-11 (a hand-written continuation stub around the native deposit) is not built.
28. [Author decision] Releases and live-game installs need the author's go naming the version (`shcde-byzantine-mod/CURRENT_STATUS.md` line 3). Claude owns the ArmorerUI plugin and the Medium goods integration (`shcde-byzantine-mod/OWNERS.md` line 65, 2026-10-12); moving that ownership to xCara is the author's call.

### 4. Numbers

| What | Value | Tag | Source, or the test that should confirm it |
|---|---|---|---|
| Iron per Medium batch | 1 | Author | `LAMELLAR_ROUTE.md` lines 9-15 |
| Base suits per batch | 2 | Author; installed `Yield=2` | `LAMELLAR_ROUTE.md`; installed `ByzantineArmorerUI.cfg` |
| Suits seen per trip | 3 | Measured (the author's test of 0.2.1) | `ARMORER_NATIVE_UI.md` 0.2.1 section: author saw 3; logs show six Medium deposits, "the configured base two plus native productivity bonus". That fits a skirmish with no fear factor, or a mission at fear -5, in rule 7's table; which one it was is [unverified] |
| Native yield bonuses | Mission: the fear bonus only, up to +50% at fear -5. Skirmish and multiplayer: +50% more for the Armourer. So 2 to 4 suits per batch (rule 7's table) | Static audit (third-party), not measured in game | `HUNTER_PREY_RULES.md` lines 85-93; SHCDE-APIShared `docs/WORKER_PRODUCTION_BONUS.md` "Fear levels" and lines 63-66; `MEDIUM_ARMOR_RESEARCH_2026-10-02.md` line 71. Fractional output stays with the worker (`WEAPON_PRODUCTION.md`). Test 17 |
| Forging time per batch | Native Heavy cycle; its tick count is [unverified] | Claude's starting value | Test: one Heavy and one Medium Armourer, same distance to Armory, 10 in-game minutes. Expect about 2 Medium per Heavy, and Cataphract output limited by horses, not Medium |
| Heavy, for comparison | 1 iron to 1 suit per cycle before the same bonuses, so 1, 1.5, 1.5 or 2 on average in rule 7's four cases | Native | `shcde-byzantine-mod/runtime/BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md`, "Medium armour economy" |
| Buy / sell per suit | 30 / 15 | Claude's starting value (the author's unapproved recommendation, installed in config) | Proposal "Medium armour economy". Sold per iron: Medium 2 / 3 / 3 / 4 suits x 15 = 30 / 45 / 45 / 60 gold, the same as Heavy (1 / 1.5 / 1.5 / 2 suits x 30) in each case of rule 7. Bought iron costs 45, so only skirmish at fear -5 makes a profit (15 per iron), exactly as native Heavy already does. Test 15 |
| Trade lot | 5 per click (150 / 75 gold), 25 with Shift (750 / 375) | Current build | `ADDING_GOODS.md` "Define the good" |
| Other prices per item, for comparison | Leather 25/12, Heavy 58/30, iron 45/23 | Native, as recorded in the proposal | Proposal "Medium armour economy" |
| Gold value of one Armourer cycle | Medium 60 (2 x 30), Heavy 58 | Claude's derivation | From the rows above |
| Armory capacity | 50 slots shared by all native goods and Medium | Measured (native) | `MediumState.cs` line 50; `NATIVE_STORAGE.md` "Usage" |
| Rack display | At most 4 piles, up to 16 stages each | Measured (native) | `MEDIUM_ARMOR_RESEARCH_2026-10-02.md`, "0.2.1 correction" |
| Cataphract bill | 45 gold + mace + native stable horse + 1 Medium | Items: author. Gold 45: Claude's starting value (balance proposal recommendation, installed) | `DESIGN.md` lines 201-216; `GarrisonRecruitment.cs` lines 112-114; proposal recruitment table. Test: equal-cost duels |
| Icon Bearer bill | 180 gold + sword + 1 Medium | Items and "very expensive": author. Gold 180: Claude's starting value (proposal, installed) | `GarrisonRecruitment.cs` lines 116-117; proposal recruitment table |
| Horse value in balance sums | 80 gold equivalent (not a payment) | Author | `DESIGN.md` lines 218-225 |
| Medium value in balance sums | 30 | Proposal | Proposal recruitment table (mace + Medium = 88) |
| Carry walk cycle | 1.6 s per stride at default speed | Derived, not measured live | `art/medium_armor/README.md` (speed-table entry 3, 4 updates per phase) |
| AI buy lot / cooldown / gold reserve | 5 suits, once per 2 in-game minutes, keep planned recruit fees + 100 | Claude's starting values | Test: AI vs AI skirmish; the Byzantine AI fields its first Cataphract without stalling on Medium and does not sit on more than 10 unused suits |

### 5. Art and animation needed

**Exists and is installed** (the source model for all of it is the Varangian's Viking lamellar chest: Sketchfab "Viking lamellar armor" by nordwar, CC BY 4.0, credited in CREDITS.md):

| Asset | Format | Status |
|---|---|---|
| Armourer carrying Medium | 256 frames: 8 facings x 16 walk phases x (main + in-between pose), in one 1760 x 2336 atlas of 110 x 146 cells, plus a matching team/shader mask atlas | Installed 0.2.1. Static look R3 approved by the author ("Excellent!"); full walk checked by the agent on contact sheets; author's in-game review pending |
| Armory rack piles | 16 stock stages, 152 x 124 canvases, approved lamellar on the native leather rack | Approved R4 and installed; live review pending |
| GUI icon | 100 x 100 normal and hover, shown at 50 px | Approved R10 and installed |
| Workshop Heavy/Medium buttons | 57 px, on the native button frames | Installed |
| Market icon | 81 x 84 crop shown at 70 x 73 (35 x 36 beside the arrows) | Installed (R13 size fix); live verdict pending |

**Missing:** the author's in-game verdict on the full walk; a public write-up of the carry method (it is only in the private `shcde-byzantine-mod/art/medium_armor/` scripts, and a search of the public `llm-art-pipeline/docs` for carry or compositing finds nothing on it); moving the two private draw hooks onto APIShared PaintEvents. A Medium workpiece on the workbench is not wanted (author kept the native workbench).

**How the 2D worker was made to carry a 3D item (the part xCara needs).** No rigged character and no new animation were used. The worker stays the game's own 2D art; only the carried item is new. The method is written out once, step by step, in "How our 2D units carry things (the 3D route)", section "Route A step by step": extract the native Armourer frames with their exact pivots (keep pivots even where they fall outside the image), build the lamellar prop and render it in the 8 game facings, composite it into all 256 carry frames, pack the atlas with pivot (46, 112) at 64 pixels per unit, and at draw time swap the frames in only for the worker whose carried batch is Medium, so Heavy carriers keep the native shield. The scripts are in the private `shcde-byzantine-mod/art/medium_armor/` (`extract_armorer.py`, `extract_carry_masks.py`, `build_chest.py`, `build_carry_r2.py`, `build_carry_r3.py`, `build_carry_walk_r4.py`, Blender 4.4 headless, Pillow and NumPy), and the atlas layout is in `MediumWorldArt.cs` lines 36-43.

**2D or 3D?** [Specified by Claude] The icons, market crop and rack piles are static art and can be redone or extended in 2D with the Nano Banana skill (`shcde-byzantine-mod/art/2D_ASSETS.md`). The carry needs the per-frame compositing above. The worker never needs a 3D model, but the carried prop should come from a simple 3D model rendered from 8 facings with the game's camera settings (public `llm-art-pipeline/docs/SHCDE.md` sections 4-7 and `docs/SPRITES.md`), because the eight views must match each other in size and angle in every frame. Eight separately generated 2D images will not reliably match. The same recipe fits other carried goods (rawhide, fish): extract the carrier's walk, render one prop eight ways, composite.

### 6. Technical approach

**Today: the private path** (`shcde-byzantine-mod/runtime/economy/armorer-ui`, bound to native CrusaderDE.dll FBCB9319):

- Detours (patches that redirect a native game function to our code, each checking the original bytes first): 0x13CF30, the Armourer's state machine, guarded by a hash over its whole body; 0xC6EA0 Armory admission and 0xC6FC0 Armory free space (`MediumEconomy.cs` lines 95-120).
- Script Extender events: the goods-yard "add good" Pre event cancels the native Heavy write when a Medium batch finishes, is picked up and is delivered; the bonus-yield event sets base yield 2; building and unit delete events handle losses (`MediumEconomy.cs` lines 124-140).
- Armory display: a detour of the native Armory update at 0xAF210 adds a separate Medium pile inside the native four-pile limit (`MediumRackRoute.cs`).
- Art: hooks on `SpriteMapping.SetBodySprite` and `GameMap.addUpdateBuildingAnim`, bound to the exact worker slot, global ID and carried batch (`MediumWorldArt.cs`).
- Market: managed hooks show Medium in the native trade screen (mode 57) after the game's own UI update. Its UI-only ID -100 never reaches native arrays; success plays native sound 26 (`ADDING_GOODS.md`).
- Recruitment: a reflection contract `MediumRecruitmentApi` v1 (`Stock`, `ConsumeReserved`), which the Garrison binds through `MediumArmorBridge.cs`.
- Goods integration plugin (`runtime/economy/goods-integration`): per-map trade rule, editor cell, Medium result counters; it binds to the exact Armorer DLL hash.
- **Known defect P-11** (`shcde-byzantine-mod/ISSUES.md` line 571; `runtime/economy/DEPOSIT_HOOK_AUDIT.md`): the batch is registered after the native iron debit, and a refused Medium delivery still runs the native success bookkeeping (weapons-produced counter at 0x13DA3B, the Weapon_Stored event, the carry decrement). The worker-aware drop-off event fires after the native add and cannot cancel it.

**Target: APIShared** (only on `SHCDE-APIShared` develop; the game has 0.84.0, and neither v0.84.0 nor v0.84.1 contains NativeStorage or `WithStoredOutput`):

- Storage: `NativeStorage.TryRegisterGood("medium-armor", NativeStoragePool.Armory, ...)`. Armories hold 50 pooled slots across native and all custom goods; trades use all-or-nothing exchanges with an explicit signed gold change (`docs/NATIVE_STORAGE.md`).
- Production: a `WeaponProduction` recipe on the Armourer, template `STORED_METAL_ARMOUR`, `baseAmount: 2`, native timing, ingredient amount 1, `.WithStoredOutput(handle)`. Each arrival publishes one suit and removes one carried unit in one step; a refusal keeps the cargo. This closes P-11 and skips the native weapons counters (`docs/WEAPON_PRODUCTION.md`).
- Selection: keep the author-approved native radio buttons and have them call `WeaponProduction.RequestSelection` ("From custom Unity UI, call RequestSelection", `WEAPON_PRODUCTION.md` "Select recipes in a mission").
- Old saves: import in-progress batches with the "Adopt an already-paid legacy manufacturing charge" API (forging batches only; ready and carried batches are outside it). Retire the private detours 0x13CF30, 0xC6EA0 and 0xC6FC0 in the same release, because NativeStorage refuses to run while they are present (`NATIVE_STORAGE.md` "Public limits").
- Art: move the two draw hooks onto `PaintEvents` (`docs/PAINT.md`, develop) so several mods can change worker art without fighting over one hook.
- Market: APIShared `MarketSelections` (PR #188, merged 2026-12-03).
- Recruitment debit stays private until APIShared issue #135 (holding stock across a native recruitment purchase) is resolved.

The shared-storage satellite (`ByzantineArmorerUI.SharedStorage.dll`) is already built for 0.2.6+ behind `[SharedStorage] Enabled=false`, not installed (`armorer-ui/CHANGELOG.md` 0.2.6).

**Saves.** Private: the ModSaveDataAPI record "ByzantineMediumEconomy" (MED2, schema 1) stores rack stock per Armory (slot, global ID, owner), each batch's phase (forging, ready, carried) and yield. The workshop choice is saved per workshop (global ID and owner). A load either succeeds completely or changes nothing. Since 0.2.7, a record from a newer version is kept as it is and the world stays passive (`armorer-ui/CHANGELOG.md` 0.2.7). APIShared: stored-output workshops save through APIShared's own records.

**AI.** The rules are in rule 21. The Byzantine AI planner is still source-only (`shcde-byzantine-mod/runtime/ai/README.md`) and already gates Cataphract and Icon Bearer on a `medium_armor` capability (`runtime/ai/src/AiPlanning.cs` lines 220-226). The recipe switch uses `WeaponProduction.TrySetAiNextOption` (already in APIShared v0.84.1), called from the same deterministic simulation callback on every machine. AI purchases use the same all-or-nothing trade as the player.

**Multiplayer.** Not supported. Every Medium path checks for singleplayer (`MediumEconomy.cs` line 79), and APIShared's stored-output workshops also refuse real multiplayer. See rule 22.

### 7. Current state and the next three build steps

| Part | State |
|---|---|
| Heavy/Medium choice on the workshop panel | Installed since 0.1.0, working since 0.2.0 |
| Production: 1 iron to 2 suits, bonus once | Installed; author saw 3 per trip |
| Carry art, rack, icons, market crop | Installed; static carry look, rack and icon approved; full walk and live look pending |
| Private Armory ledger and saves | Installed (0.2.7 adds the too-new-record fix) |
| Manual market | Installed; live review pending |
| Garrison consumption (Cataphract, Icon Bearer) | Installed 2026-10-04; live recruitment acceptance pending |
| Score rows and per-map trade switch | Installed; native totals, frontend skirmish overrides, starting goods and objectives open (ARM-GOODS-01) |
| P-11 deposit transaction | Open |
| AI | Not built (source-only planner) |
| Multiplayer | Not supported |
| APIShared route | Built, switched off, waiting for an APIShared release |
| Records | `CURRENT_STATUS.md` line 75 still names 0.2.6/0.1.3; the 2026-12-03 receipt shows 0.2.7/0.1.4 |

**Next three build steps:**

1. **Live acceptance of what is installed.** Run the full in-game QA matrix in `ADDING_GOODS.md` (trade, racks, mode switching, save/load, destroyed Armory, recruitment): the agent first with a silent background launch and log checks, then the author's in-game verdict. Correct the stale `CURRENT_STATUS.md` line in the same pass.
2. **Publish the carry method.** Add a generalized, asset-free description and script of the carry compositing (section 5) to the public `llm-art-pipeline`, with no native game pixels and no private paths, so xCara can build carried rawhide, fish and other goods.
3. **Move to APIShared** once a release contains NativeStorage and `WithStoredOutput`: register "medium-armor", the stored-output Armourer recipe with native timing, drive it from the native buttons, import old saves, and remove the private detours in the same release. This closes P-11 and the score-counter defect. The Byzantine AI rules (rule 21) follow once the AI adapter exists.

**Defaults the author may still override:** native timing instead of 1.5x (rule 8); the whole batch delivered together, with the half-cycle variant deferred (rule 9); 30/15 prices (rule 16); no other Medium units (rule 18); unrecruitable elite in multiplayer (rule 22); AI makes and buys Medium (rule 21); Medium kept out of native weapons totals (rule 24); starting stock and objectives deferred (rule 25); carried and stored Medium lost with the carrier or the Armory (rule 20); whether xCara takes over the ArmorerUI plugin (rule 28).

### 8. Acceptance tests

Each test names what to do and what proves it. Log lines come from `BepInEx/LogOutput.log`.

1. **Startup.** A fresh log contains "Medium economy ready", "Armorer native GUI ready", "Medium world art ready: 256 carry frames/masks", "Medium rack route ready" and "Medium market attached to native mode 57", and no "Path is empty" or "startup failed" line. AbiCheck `--native` passes.
2. **Panel.** Clicking an Armourer's workshop shows the two native-style Heavy and Medium buttons with native hover and selected states. The choice survives save and reload.
3. **One Medium batch.** With iron in the Stockpile and the workshop on Medium: the Stockpile loses exactly 1 iron; the log shows "Medium batch started ... iron debited once", then "Medium batch forged ... no Heavy credited", "Medium pickup: ... quantity=2" (or 3 or 4, by mode and fear, rule 7), and "Medium delivered". The Armory's Medium count rises by the same quantity and Heavy does not change.
4. **Heavy untouched.** A second Armourer on Heavy produces, carries (shield art) and stores Heavy exactly as in an unmodded game.
5. **Switching.** Switch Medium to Heavy mid-forge: the current batch still arrives as Medium, the next one is Heavy. Switch back: the reverse.
6. **Carry art.** Watch a Medium carrier walk in all 8 directions: lamellar on its side, no blue shield fragments, hands in front where they should be, team colour not on the steel. The log shows "Medium carry rendered". Heavy carriers still show the shield.
7. **Full Armory.** Fill an Armory to 49 of 50 slots, then deliver a batch of 2: one fits, and the worker keeps the rest and searches again ("Medium delivery retained for retry"); nothing is lost and nothing is double-counted.
8. **Market.** With an owned market: buying 5 costs 150 and adds 5; Shift buys 25 for 750; selling 5 gives 75. Not enough gold, stock or space: nothing changes and a native-style error is shown. Without a market the trade screen cannot be used. The per-map trade switch set to Off removes Medium trading on that map.
9. **Recruitment.** With 45 gold, a mace, a free stable horse and 1 Medium, the Cataphract recruits and the log shows "Medium recruitment paid ... suits=1"; without Medium the offer is refused and nothing (gold, mace, horse) is taken. The same for the Icon Bearer with 180 gold and a sword.
10. **Losses.** Destroy an Armory that holds Heavy and Medium: both are gone, and the Medium count in the stock row drops to the other Armories' total. Kill a worker carrying Medium: those suits are gone, and nothing else changes.
11. **Save and load.** Save with Medium in each phase (forging, ready in the workshop, carried, stored) and reload: every count and phase is the same, and nothing is paid or delivered twice.
12. **Racks.** Stock 1 to 16+ suits: the Medium pile grows through its 16 stages and Leather keeps its native look.
13. **Score.** At mission end the Medium result rows show the suits made, bought and sold. After the APIShared move, the native weapons-produced total does not include Medium.
14. **Multiplayer.** In a multiplayer lobby game: no Medium button, no Medium market entry, and Cataphract and Icon Bearer unavailable with a reason.
15. **Balance measurement.** The timing test from section 4 (about 2 Medium per Heavy in 10 in-game minutes at the same distance), and Heavy parity per iron: in each case of rule 7, the gold from selling one iron's Medium output (30 / 45 / 45 / 60) equals the gold from selling one iron's Heavy output. Iron bought at 45 shows a profit only in skirmish at fear -5, for both goods.
16. **AI** (after the adapter exists). In a Byzantine AI vs AI skirmish the log shows the AI switching an Armourer to Medium when it plans Cataphracts, buying at most one lot of 5 per 2 minutes, never selling, and switching back to Heavy when the shortfall is 0. Non-Byzantine AI never touches Medium.
17. **Yield per mode.** Log the Armourer's bonus flag and each native yield call for one Medium and one Heavy Armourer, in a single-player mission and in a skirmish, each with no fear factor and at fear -5. Pass: Medium batches average 2, 3, 3 and 4 suits and Heavy 1, 1.5, 1.5 and 2, as rule 7's table predicts. If not, correct the table and the price check in test 15 to the measured values.

## Rawhide (Stockpile good, the Tanner's input for Leather Armour)

> Paths are in the **shcde-byzantine-mod** repository unless another repository is named. Short forms: `LIVESTOCK_ECONOMY.md` = `docs/design/LIVESTOCK_ECONOMY.md`; `rawhide/` = `runtime/livestock/rawhide/`; "APIShared `docs/...`" = the **SHCDE-APIShared** repository; "the skill" = the `shc-nanobanana-assets` skill.
> Rules taken from the draft contract in `LIVESTOCK_ECONOMY.md:57-81` were written by Sol (Codex), not decided by the author, so they are tagged [Specified by Claude] where this spec adopts them.
> The "Author decisions, 2026-10-11" list in `LIVESTOCK_ECONOMY.md:8-34` is itself a Codex write-up of the author's chat (see "Chat and message sources" at the top). Points the author said themselves carry [Author decision] with the chat time; points found only in the write-up carry [Specified by Claude, adopting the Codex write-up].

### 1. What it is and why it matters

Rawhide is a raw material kept in the Stockpile, next to wood, stone and iron. It has one use: a Tanner turns one Rawhide into one Leather Armour, the game's existing armour good. In vanilla, the only way to get leather is for a Tanner to walk to a Dairy Farm and slaughter a cow, which gives three suits (the official manual's figure, quoted in `LIVESTOCK_ECONOMY.md:38-39`). Rawhide makes leather a by-product of the meat economy. A Hunter now brings home a hide with every carcass on top of its meat. The planned Butcher turns one pasture animal into Meat for the Granary plus Rawhide for the Stockpile, and gets twice as much leather per animal as a Tanner slaughtering it directly. This gives the player real choices:
- Hunters become a two-output building.
- A Butcher doubles the leather each animal is worth, but commits the player's Tanners to the Stockpile supply: while a Butcher stands, Tanners stop taking dairy cows.
- All of a player's Tanners draw on one shared pool instead of each needing its own cow.

### 2. Production chain

| Role | Building | Worker | Takes | Gives | Goes to | Status |
|---|---|---|---|---|---|---|
| Producer | Hunter's Hut (native) | Hunter | One prey carcass | Meat, then that carcass's Rawhide | Meat to the Granary; Rawhide to the Stockpile on a second trip after the Meat | Design only [Author decision] |
| Producer | Butcher (new building) | Butcher (new worker) | One reserved pasture animal (pig or sheep). A dairy cow only when "Use dairy cattle" is on | Meat + Rawhide in one job | Meat to the Granary, Rawhide to the Stockpile | Design only [Author decision] |
| Fallback producer | Tanner's Workshop (native) | Tanner | One animal, only when no Butcher exists and no Rawhide is stored | Hides inside the workshop (cow = 3) | Stay in the workshop (rule 12) | Native. 0.1.2 currently moves 2 of the 3 to the Stockpile |
| Storage | Stockpile (native) | none | Rawhide | | Native good 5 in the owner's Stockpile sectors | [Current build] |
| Consumer | Tanner's Workshop | Tanner | 1 Rawhide | 1 Leather Armour (native good 23) | Armoury | Native cost: 1 hide per suit |

Rawhide is not food and has no use other than Leather Armour. Animals (cow, pig, sheep, deer, goat) are units, not goods. Goods IDs: shcde-script-extender `src/SHCDESE.BepInEx/Interop/Enums.cs:44-70`.

### 3. Rules

1. **One good for every animal.** Butchers, Hunters and Tanners share one Rawhide good and one route. [Author decision] The author named one good, Rawhide, for Hunters, the Butcher and the Tanner (Chat 21:46Z and 22:47Z; DM 2026-12-09 13:52). [Specified by Claude, adopting the Codex write-up, `LIVESTOCK_ECONOMY.md:52-54`] Different animals give different numbers of Rawhide at slaughter, not different goods. The per-animal counts are the write-up's draft candidates (`:36-55`, "not approved balance").
2. **Rawhide is the game's own cow-hide good.** Rawhide is native `eGoods.STORED_COW_HIDES` (ID 5). The game's category table puts it in category 10, the Stockpile category it shares with wood, stone and iron. There is no new enum entry and no borrowed field. [Current build] `rawhide/Plugin.cs:24`; `rawhide/native_audit.json:186-216`; `rawhide/README.md:5`; shcde-script-extender `Interop/Enums.cs:17, :49`.
   Keep this backend instead of moving Rawhide to APIShared's Stockpile-sector custom goods. [Specified by Claude] Reasons:
   - Good 5 is already saved by the game, and it is the native Tanner's own ingredient (APIShared `docs/WEAPON_PRODUCTION.md:49-58`, Tanner row "Cowhides").
   - The sector system exists only on APIShared develop and is not released.
   - It loses claimed quantities after a vanilla save, and it refuses HUD, AI, cargo, custom art and multiplayer (APIShared `docs/NATIVE_STORAGE.md`, sections "Stockpile sectors", "Vanilla and missing mods", "Not supported").
3. **The player-facing name is "Rawhide"** in the panel, tooltips and player-visible messages. Today the temporary panel text says `Hide N` (`rawhide/Plugin.cs:207`). [Specified by Claude]
4. **Tanner source order.** [Author decision] "They both should prioritize pasture animals ... The Tanner will just default to cows if there are none", and "When the butcher is around, the tanner waits for rawhide" (Chat 22:44Z; written up in `LIVESTOCK_ECONOMY.md:13-22`). In order:
   - Rawhide is in the Stockpile: take it, with or without a Butcher. With a Butcher this is the author's rule. Without one, "stored Rawhide first" is [Specified by Claude, adopting the Codex write-up, `LIVESTOCK_ECONOMY.md:20-21`]; it matches the author's later DM, "the game's logic checks if the stockpile has any first" (DM 2026-12-09 13:52).
   - Nothing is stored and a Butcher is present: wait. Never slaughter.
   - Nothing is stored and there is no Butcher: take an eligible mature pasture animal (pig or sheep), then a dairy cow.
   The isolated prototype `runtime/livestock/LivestockPolicy.cs:100-112` encodes exactly this order. Its 17 offline checks pass (`WORK_LOG.md:1555`), but the game does not load it.
   Added rule: hides already inside the workshop are always used before any new sourcing, so no hide is stranded in a workshop. [Specified by Claude]
5. **What "Butcher present" means.** A Butcher counts as present when its construction is finished, it is alive and it belongs to the same player.
   - A paused Butcher still counts. [Specified by Claude, adopting the Codex write-up, `LIVESTOCK_ECONOMY.md:21-22`; the author has not said this themselves, so it needs their ruling, open decision 38] Reason: otherwise pausing the Butcher would let the Tanner slaughter dairy cows again.
   - An unstaffed Butcher (no worker) also counts. [Specified by Claude] Reason: otherwise, taking the worker away would open the same loophole as pausing.
   - A destroyed, demolished or captured Butcher does not count. [Specified by Claude]
6. **No policy switch halfway through a job.** The Tanner chooses its source when a job starts and keeps it until that suit is delivered. Building or losing a Butcher changes only the next job. After a Butcher is demolished, Tanners use up the stored Rawhide first (rule 4 already does this) before they slaughter again. [Specified by Claude, adopting draft contract rule 6, `LIVESTOCK_ECONOMY.md:79-81`]
7. **Rawhide makes the existing Leather Armour.** There is no new armour. [Author decision] Tanners use Rawhide "rather than slaughtering cows themselves" (Chat 21:46Z; DM 2026-12-09 13:52). One hide per native Tanner charge is [Current build, native] (APIShared `docs/WEAPON_PRODUCTION.md:55`); the 1:1 accounting unit is also the Codex write-up's test candidate (`LIVESTOCK_ECONOMY.md:40`). The native yield bonuses still apply when the Tanner turns a hide into armour: 1 suit per hide in a mission with no fear factor, 1.5 on average in skirmish (section 4, "Leather per Rawhide").
8. **The Butcher's advantage is yield, not speed.** Per animal, the Butcher route gives twice the leather of direct Tanner slaughter. It does not make Tanners work twice as fast. [Author decision] "the butcher will double the potential leather" (Chat 22:44Z; `LIVESTOCK_ECONOMY.md:31-33`). The "not faster" reading is the Codex write-up's (`:33-34`).
9. **A Butcher job is one indivisible unit of work.** [Author decision] One animal gives Meat and Rawhide, and the herd, not a timer, sets the pace: "we have to be careful not to make them burn through it too quickly" (Chat 21:46Z; `LIVESTOCK_ECONOMY.md:23-26`). [Specified by Claude, adopting the Codex write-up, `LIVESTOCK_ECONOMY.md:23-26, :59-68`] One animal is reserved once, slaughtered once and removed once, and gives Meat and Rawhide in the same job. They are never awarded through separate callbacks that could run twice. The rest of the Butcher's behaviour belongs to the Butcher section.
10. **The Hunter's hide.** [Author decision] Hunters also produce Rawhide and drop it off at the Stockpile after the Meat (Chat 22:47Z); "Hunters also bring back Rawhide with each Meat delivery to give them more utility" (DM 2026-12-09 13:52); restated by the author on 2026-12-10. [Specified by Claude, adopting the Codex write-up, `LIVESTOCK_ECONOMY.md:29-30, :34`] A Hunter earns one Rawhide award per actual carcass, not per meat pickup or delivery; save/load, interrupted routes and repeated meat trips must never duplicate it; the Hunter's hide yield is its own balance setting. In vanilla one meat pickup is one delivery per carcass (Hunter Rawhide rule 10), so "per delivery" and "per carcass" agree. The feature stays off until the native hunter lifecycle has been audited (`LIVESTOCK_ECONOMY.md:74-78`).
11. **Producer storage rule.** One default per producer [Specified by Claude]. The Butcher follows draft contract rule 3 (`LIVESTOCK_ECONOMY.md:66-68`): a hide is never created unless it can be stored or held. The Hunter follows Hunter Rawhide rule 15 instead: food is never blocked by Rawhide. In practice:
    - A Butcher holds the Rawhide of at most one animal as saved cargo. This follows the shape of the prototype `HarvestCargo` (`LivestockPolicy.cs:115-151`), which delivers Meat first and Rawhide only after it.
    - Meat is always delivered first and never waits for a hide.
    - If no Stockpile has room, the Butcher keeps the hide and takes no next animal until it is delivered (Butcher rule 11). This is the same as a vanilla worker blocked by full storage.
    - A Hunter never waits for a hide. He keeps hunting, and a hide he cannot deliver goes into his hut's saved backlog of at most 3, after which new hides are forfeited with a log line (Hunter Rawhide rule 15).
    Reason: the write-up forbids duplication and throwing a coproduct away, and a Butcher can choose not to slaughter. Hunting is vanilla food, and pausing it over a by-product would turn the feature into a penalty.
    The author can still choose the Butcher's hold rule for Hunters too (open decision 8).
12. **Hides from direct slaughter stay in the workshop,** as in vanilla. Only Butcher and Hunter Rawhide goes into the Stockpile. [Specified by Claude; the author must confirm] Reasons:
    - 0.1.2 moves 2 of a cow's 3 hides into the Stockpile (`rawhide/Plugin.cs:100-143`). That was an implementation choice, not an author decision.
    - Once the Tanner's Stockpile trip is visible (rule 13), that move would add two walks per cow and make vanilla Tanners slower.
    Keep the 0.1.2 move only as a test source until the Hunter hide ships, then remove it in the same release.
13. **Visible Tanner pickup trip.** [Specified by Claude, putting draft contract rule 4 into practice, `LIVESTOCK_ECONOMY.md:69-73`] Steps:
    1. When the Tanner sets off, he reserves one Rawhide. It leaves the available Stockpile count and goes into his saved reservation, so two Tanners never walk for the same last hide.
    2. He walks to the nearest Stockpile sector of his own that holds Rawhide and takes the hide.
    3. He walks back and runs one normal-length native cycle.
    4. He delivers the suit to the Armoury.
    If the path fails, or the chosen Stockpile is lost or empty, he tries the next nearest one, at most 3 in all; 60 game seconds with no arrival counts as a path failure. When all of them fail, the reservation is refunded under rule 14 and he tries again on his next job. [Specified by Claude, the same limits as the Hunter errand]
    One hide per trip, the same as wood and iron for the other workshops (APIShared `docs/WEAPON_PRODUCTION.md:57`: "Wood and iron still arrive one unit per trip"). Until this trip exists, 0.1.2's instant refill stays: when the workshop is empty, one hide is moved into it (`rawhide/Plugin.cs:145-175`).
14. **Refund exactly once.** If the Tanner dies, the workshop is destroyed or the path fails while a hide is reserved or carried, the hide goes, in this order of preference:
    1. back to the workshop, if it is still alive and owned by the same player;
    2. otherwise to the owner's Stockpile, if there is room;
    3. otherwise it is logged as lost, with the owner and the building.
    It is never refunded twice. [Specified by Claude, from draft contract rule 4]
15. **Storage size.** A 2x2 Stockpile sector holds 48 Rawhide. That matches the 48-stage native wood, stone and iron piles (`rawhide/review/worldpile/native_four_tile_method/README.md:38-40`) and the 48-stage r19 art. If the game's real capacity for good 5 is different, the art follows the real capacity, not the other way round. [Specified by Claude; measure first, test T2]
16. **Not tradable in the first release.** Hides are not in the game's Market table (`runtime/economy/ADDING_GOODS.md:69-75`, the table at RVA 0x312070). If trade is added later, use the Medium-armour Market pattern from `ADDING_GOODS.md`. Keep Rawhide's buy price above Leather Armour's sell price, so that buying hides and selling the suits never makes a profit (the arbitrage check in `LIVESTOCK_ECONOMY.md:115-116`). [Specified by Claude]
17. **The AI follows the same rules and gets no bonus.** 0.1.2 already acts for every player slot from 1 to 8, AI lords included (`rawhide/Plugin.cs:96-97`). Whether the AI builds Butchers and pastures belongs to those sections (`LIVESTOCK_ECONOMY.md:105-106`). [Specified by Claude]
18. **Single player and editor only.** 0.1.2 refuses multiplayer at runtime (`rawhide/Plugin.cs:80-81`). Its `info.json` declares no network mode, so the Script Extender lists it as Clientside (`ISSUES.md` row FWP-U-36). The next build declares the mode explicitly. Any multiplayer support needs the author's go for that specific build. [Current build + Specified by Claude]
19. **One failure never turns off everyone's hides.** Today one failed refill disables all transfers for every player until a restart (bug RAWHIDE-01; `ISSUES.md` row RAWHIDE-01; the throw at `rawhide/Plugin.cs:170`, the catch at :174). The new rules [Specified by Claude, following the RAWHIDE-01 suggestion]:
    - Every failure logs the owner, the building ID and the building's state.
    - A refusal on a building that is no longer a live Tanner's Workshop skips only that building.
    - Transfers are turned off for the session only after 3 failures on live buildings.
20. **Only one plugin moves Tanner hides.** A successor plugin refuses to start, with one log line, while `ByzantineRawhide` (GUID at `rawhide/Plugin.cs:23`) is loaded. The alternative is to retire 0.1.2 in the same install. [Specified by Claude] Reason: two plugins would each move hides on the same callback.
21. **ImprovedHunters co-install.** Serps Mods 1.0.39 (Crusader DE modding Discord, Serps Mods thread, 2026-11-21) adds Tanner meat: ImprovedHunters' "Tannery: meat from cows" slider divides a cow's three hides between meat and the Tannery's product (Serpens66/Stronghold-Crusader-DE-Mods `ImprovedHunters/README.md` lines 61-65, present at commit 8c2b25b7, "Prepare Serps Mods v1.0.39"). APIShared notes that ImprovedHunters can change the Tanner's cow yield (`docs/WEAPON_PRODUCTION.md:73-77`). 0.1.2 assumes at least 3 hides in the workshop (`rawhide/Plugin.cs:107`). Rule: detect the ImprovedHunters Tanner feature and turn Rawhide transfers off with one log line, until a shared APIShared contract exists. ImprovedHunters is not installed on the author's game (plugin folder checked 2026-12-10). [Specified by Claude]
22. **Scenarios start at 0.** The first release has no start goods, no editor flag and no scenario restriction. Rawhide comes only from production. Rawhide gets no score-screen row, and a per-map trade switch ("How a custom good works", section 5 item 6) is added only if Rawhide becomes tradable (rule 16). [Specified by Claude]
23. **Tell the player why a Tanner is idle.** The Tanner's Workshop panel shows one status line, one of: "Source: stored Rawhide", "Waiting for Rawhide at the Stockpile (a Butcher is present)", or "Source: livestock". [Specified by Claude]
24. **Never act on another mod's Tanner variant.** [Specified by Claude] Every Rawhide hook on `STRUCT_TANNERS_WORKSHOP` acts only on a workshop with no variant mark or with this mod's own mark. It skips xCara's Weaver, a Tanner's workshop marked through their `BuildingVariant` table "weaver" (CrynCara/CrusaderDE `xCara_SheepAndCloth/src/Weber.cs` lines 31 and 37), and any other mod's marked workshop. Today 0.1.2's `TannerWorkshop()` checks only the building type, alive state and owner 1-8 (`rawhide/Plugin.cs:83-97`), so it cannot tell a Weaver's workshop from a Tanner's and could move hides into or out of it. Serpens66's BugfixesAndQoL has an optional patch inside the same native Tanner update at 0x13E0B0 (Serpens66/Stronghold-Crusader-DE-Mods `BugfixesAndQoL/UpdateToNewDLL.md` lines 38-46), so Tanner changes are tested with it on and off (T16).
25. **Stockpile panel layout.** [Author decision] Resource lines in a panel shrink to fit, possibly in several rows, as an APIShared feature: "We need to make that a feature of API Shared" and "Any screen where there's X number of resources needs to be automatically adjusted to fit" (DM 2026-12-08 11:36-11:37). [Specified by Claude] Rawhide's icon and count join that shared layout, next to xCara Core's own-goods lines (PanelX / PanelY 190 / 20, CrynCara/CrusaderDE `xCara_Core/README.md` line 44), rather than a separate injection. The author's other idea, one pile per resource that keeps its 48-stage look above 48 ("Same for Granary and Armory too"), is "a separate mod idea" (DM 2026-12-08 11:39-11:44; also the author's "make this feature it's own mod" in the same Codex thread, 2026-10-14 06:19 UTC), and xCara disagreed with it ("not liking that idea", DM 11:41). Rule 15's 48 per sector stands; T2 is repeated with that separate mod once it exists.

### 4. Numbers

| Quantity | Value | Tag | Source, or the test that confirms it |
|---|---|---|---|
| Direct Tanner slaughter, cow | 3 hides = 3 Leather Armour | Manual anchor (the official Crusader manual, as recorded in `LIVESTOCK_ECONOMY.md:38-39`) + native audit | `LIVESTOCK_ECONOMY.md:38-44`; `rawhide/README.md:5`; APIShared `docs/WEAPON_PRODUCTION.md:57-58`. In skirmish the native yield bonus turns the 3 hides into 4.5 suits on average (`HUNTER_PREY_RULES.md` lines 85-93) |
| Tanner cost per suit | 1 Rawhide | Native | APIShared `docs/WEAPON_PRODUCTION.md:55` (APIShared recipes may charge 1 to 3) |
| Leather per Rawhide | 1 suit per hide in a single-player mission with no fear factor; 1.5 on average (1 and 2 in turn) in skirmish or at fear -5; 2 in skirmish at fear -5 | Static audit (third-party), not measured in game: the Tanner calls the native yield routine with the bonus flag set (`HUNTER_PREY_RULES.md` lines 85-93) | T5 |
| Butcher, cow | 6 Rawhide | The 2x ratio is the author's (Chat 22:44Z); the number is a draft candidate, adopted by Claude as the starting value | `LIVESTOCK_ECONOMY.md:42-52` ("not approved balance"); test T-balance |
| Butcher, pig or sheep | 2 Rawhide each | Draft candidate, adopted by Claude | same as above |
| Direct Tanner, pig or sheep | 1 Rawhide | Draft candidate | same as above |
| Hunter, deer | 1 Rawhide | Codex draft candidate, "not approved balance" (`LIVESTOCK_ECONOMY.md:49`) | `LIVESTOCK_ECONOMY.md:47` |
| Hunter, goat | 1 Rawhide | Claude | Vanilla Hunters hunt deer and goats (APIShared `docs/HUNTING.md:3`), so both vanilla prey are treated alike. Confirm with T-balance |
| Hunter, rabbit, chicken or any prey added through APIShared (`docs/HUNTING.md:53-63`) | 0 unless a setting changes it | Claude | Keeps the default limited to vanilla prey. Setting per prey type |
| Hunter meat per animal | 6 base + the vanilla bonus | Native, documented | APIShared `docs/HUNTING.md:117` |
| Butcher meat per animal | 6 per pig or sheep, 12 per cow, plus the native yield bonus | Claude's starting value | Butcher section 4; food run |
| Rawhide per Stockpile sector | 48 | Claude | T2 measures the game's capacity for good 5 |
| Pile stages | 48 appearances: up to 12 hides per quarter, quarters filled in turn (back, left, right, front) | Art provisionally accepted by the author (r19) | `rawhide/review/worldpile/quantity_progression/r19/README.md`; r17 `center_on_native_quarters.py:82-90` |
| Hide sprite source | 58 x 29 px on 64 x 32 px tiles | Measured (r19) | r19 `README.md`; native_four_tile_method `README.md:13-65` |
| Panel icon | 100 x 100 px, object 60 to 80 px, plus a hover copy about 20% brighter | Skill format | skill `references/formats.md:76` |
| Panel slot pitch | 51 px for nine icons | Drafted mockup | `rawhide/review/README.md:1-5` |
| Tanner carry | 1 Rawhide per trip | Claude | Rule 13 |
| Tanner trip limits | At most 3 Stockpiles tried per trip; 60 game seconds with no arrival counts as a path failure | Claude's starting values, the same as the Hunter errand (Hunter Rawhide section 4) | Rule 13; T15 |
| Hunter or Butcher carry | All the Rawhide of one animal in one trip | Claude | Producers deposit "the correct number of units at slaughter" (`LIVESTOCK_ECONOMY.md:52-54`). Six trips for a cow's 6 hides would eat up the Butcher's yield advantage |
| Producer hold limit | Butcher: the Rawhide of 1 animal, then no next animal. Hunter: a backlog of 3 hides per hut, then forfeit | Claude | Rule 11; T7; Hunter Rawhide tests 5 and 6 |
| Failure limit | 3 failures on live buildings per session | Claude | Fault-injection test T10 |
| Market price | None (not tradable) | Claude | Rule 16 |
| Native Tanner cycle length | [unverified] | To measure | Ticks between `OnTannerProduce` log lines with no plugin acting |
| Start goods | 0 | Claude | Rule 22 |

**T-balance (confirms the yields).** Use the same map, population and worker counts and run 60 minutes in each mode: direct slaughter only, Butcher, and Hunters only. Record (the method in `LIVESTOCK_ECONOMY.md:110-116`):
- Leather Armour per minute over the whole run;
- Rawhide per animal;
- dairy cows remaining;
- herd recovery;
- walking distance.

Pass when all of these hold:
- The Butcher gives exactly 2x the Rawhide per animal of direct slaughter for the same species.
- No dairy cow is taken while a Butcher stands, unless "Use dairy cattle" is on.
- Hunter Rawhide never exceeds the number of carcasses times the yield.

Change the integers only after this run, and with the author's agreement.

### 5. Art and animation needed

**Already made (offline only):**
- **Stockpile world pile, r19.** Provisionally accepted on 2026-12-09 ("that'll do for now"). That approves the look for the next prototype step. It is not approval of in-game pixels or of a finished import (`rawhide/review/worldpile/quantity_progression/r19/README.md:3-7`). Author verdicts that shaped it:
  - no pallet or planks;
  - a single hide lies flat with no separate cast shadow;
  - each hide is centred in its own Stockpile quarter;
  - the hides are graded darker for harsh desert sun.
  Sources: `rawhide/review/worldpile/README.md`, the r15, r18 and r19 READMEs.
- **Stockpile panel icon, v12.** A mockup; the author has not yet given a verdict. The author approved v10's shape and asked for a less translucent shadow gradient, which became v12 (`rawhide/review/README.md:19-31`).
- **Native four-tile layout reference** (`rawhide/review/worldpile/native_four_tile_method/README.md`).

**Still needed:**

| Asset | Route | Notes |
|---|---|---|
| In-game Stockpile pile | 2D (static) | Default [Specified by Claude]: take r19 into the first in-game import, because the author accepted that look, and judge it in game next to the native piles. Conflict to resolve: the r19 hides came from a built-in ImageGen tool lit from the upper left (`r14/IMAGEGEN_PROMPT.md:3, :15`), but the skill lights stockpile goods from the upper right (skill `SKILL.md:83`, `references/formats.md:90`). If the light direction looks wrong next to native piles, regenerate the four hide sources with Nano Banana, using r19 as the style reference and upper-right light. Shipped art needs a CREDITS line (`art/2D_ASSETS.md`). |
| Stockpile floor under the pile | Not new art | Native floor tiles `tile_goods` 005 to 008 are Firefly art and must never be shipped (`art/2D_ASSETS.md:29-31`). The plugin draws the game's own floor underneath at runtime (skill `references/formats.md:51-52`). |
| Panel icon | 2D (static) | Keep v12 if the author accepts it, otherwise regenerate it with the skill as a 100 x 100 normal + hover pair. |
| Tanner carrying a Rawhide | 3D route | Needed for the visible trip (rule 13), in every native walking direction. |
| Hunter carrying a Rawhide | 3D route | Granary to Stockpile leg (rule 10). |
| Butcher worker with Meat and Rawhide | 3D route | Belongs to the Butcher section. |
| Tanner status line | Text only | Rule 23. |

**How the carried-hide sprites get made.** xCara already renders full units in 3D (Route B, their Dervish skin), but the Route A compositing scripts are private. So the Hunter and Tanner hide sets come from the author's side until Route A is published, then from xCara ("Carried-goods worker sprites", section 7). The methods, and which one each worker should use, are in "How our 2D units carry things (the 3D route)" and "Carried-goods worker sprites" (public background: llm-art-pipeline `docs/PROCESS.md`, `docs/GEAR.md`, `docs/SPRITES.md`, `docs/RUNTIME.md` and `docs/SHCDE.md`). For native workers such as the Hunter and the Tanner, the default there is Route A: render only the hide prop in the 8 facings and composite it into the worker's native carry frames. For a fully 3D worker (Route B), the hide would hang on the hand socket (`off_hand`, "a carried object", llm-art-pipeline `docs/GEAR.md:194`).

The Lamellar Armourer is the precedent: "a carried Armorer sprite in every facing", keyed to the producing building rather than replacing every Armourer (`runtime/economy/LAMELLAR_ROUTE.md:13-14, :84-86`). The public runtime example draws only for units placed with its own editor button (llm-art-pipeline `docs/RUNTIME.md:3-6`). Keying frames to a worker's carry state is what `MediumWorldArt.cs` does for the Armourer (installed, but not yet seen painting in game; see "Carried-goods worker sprites", section 7). Doing the same for the Hunter and the Tanner is new runtime work.

[Specified by Claude] Ship the gameplay first with no visible cargo: workers walk with their normal native frames, so the game never shows the wrong good (for example a Leather Armour bundle). Add carry sprites later.

### 6. Technical approach

**Today (0.1.2, `rawhide/Plugin.cs`)** [Current build]
- **Startup check** (:51-58). Before it hooks anything, the plugin checks the structure sizes, field offsets, enum ID 5, the category byte (0x0a at 0x2e76d0+20) and two code signatures. The native DLL's SHA-256 is pinned in `rawhide/native_audit.json`. A config switch `General/Enabled` (:39-41) turns the plugin off.
- **Hooks** (:62-63). Script Extender events `OnTannerStoreCowHides` and `OnTannerProduce`. The SE also raises `OnTannerDropOffCowHides`, `OnHunterPickUpMeat` and `OnHunterDropOffMeat` (shcde-script-extender `src/SHCDESE.BepInEx/Detours/BulkUnitDetours.cs:515-536, :615-626`, local fork snapshot). All of them fire before the game's own code runs ("Pre"), and they only observe: they cannot cancel native code (`runtime/economy/LAMELLAR_ROUTE.md:28-33`). So the plugin corrects stock after the fact.
- **Stock changes.** These calls change the owner's Stockpile total: `GamePlayerManagerAPI.TryAddGood`, `RemoveGood` and `GetGoodAmount`. `GameBuildingManagerAPI.AddGoodToGoodsyard` changes the workshop's own hides. Every change is read back, and partial writes are rolled back (:113-171). All of this runs under the engine lock, which the plugin finds by reflection (:59-61). The framework plan wants a shared accessor for that lock (shcde-framework-plan `evidence/INTEGRATION_MATRIX_07089d1.md:185`, BYZ-LOCK).
- **Panel.** A text element added to the native `StockpilePanel` from a per-frame Unity update (:177-223). The framework plan marks this as a gap (RAW-02, `INTEGRATION_MATRIX_07089d1.md:176`).

**Target design** [Specified by Claude unless marked]
- **Tanner source switch and pickup trip.** These are the hardest part. The native Tanner has no "pick up from the Stockpile" step. The Armourer has `OnArmourerPickUpIron` (`LAMELLAR_ROUTE.md:23-24`), but no such event exists for the Tanner. Making a Tanner wait instead of walking to a Dairy Farm, and sending him to the Stockpile, both need a new decision point in the native Tanner that can cancel what it was about to do.
  - Build it as an APIShared policy, a "Tanner source policy" in the style of `HunterTargetPolicies` (APIShared `docs/HUNTING.md`), rather than as a private hook in the Rawhide plugin.
  - Reason: APIShared already owns parts of the Tanner (recipes and the hide-working phase, `docs/WEAPON_PRODUCTION.md:49-77`), and ImprovedHunters touches the same worker.
  - Step one is the native audit in `LIVESTOCK_ECONOMY.md:85-90`. Whether a native worker state can be reused for the trip is [unverified].
- **One award per carcass.** APIShared records which animal each Hunter butchered and keeps that record in saves (`docs/HUNTING.md:130-132`; present since APIShared 0.73.4; the game now has 0.84.0). Use that animal as the carcass key for the Hunter's saved cargo. `OnHunterDropOffMeat` alone identifies only a delivery, not a unique animal (`LIVESTOCK_ECONOMY.md:77-78`).
- **Saved plugin state.** Three things must survive save and load: hides held by producers (rule 11), Tanner reservations and carried hides (rules 13 and 14), and the last source each Tanner chose (rule 6).
  - Store them per building (Tanner's Workshop, Hunter's Hut, Butcher) with APIShared `BuildingStates` (`docs/BUILDING_STATE.md`: per-building values, saved in a versioned record, handles owner changes; present since 0.73.4), or with `VersionedSaveData` (`docs/SAVE_DATA.md`).
  - APIShared's "External production cargo" does not fit: it works only for registered virtual goods, not native good 5 (`docs/NATIVE_STORAGE.md`, that section).
  - An old save with no plugin state loads as "no reservations, no held hides".
- **Native stock.** Good 5 counts are saved by the game itself (`rawhide/CHANGELOG.md`, 0.1.0). If the mod is removed, the hides simply stay in the Stockpile. Whether vanilla Tanners then use them is [unverified], and either outcome is acceptable.
- **Pile drawing.** Each Stockpile sector record carries 25 native goods counters (APIShared `docs/NATIVE_STORAGE.md`, "Native data"). Read good 5's counter for each sector and pick the stage with the r19 rule. Draw the hide sprites over the game's own floor. Two possible routes, both to be tested in game:
  - (a) Plugin-drawn sprites at the sector's position (skill `references/formats.md:24-25`, "Only for your own new building").
  - (b) New `tile_goods` frames at codes the game never uses, selected through the sector's display code. Whether the Script Extender can add frames there is [unverified].
  Never replace another good's `tile_goods` frames globally: that would change the real good. Check first whether vanilla already draws anything for good 5 (`rawhide/README.md:18`, QA item 4).
- **Panels.** Show the Tanner status line (rule 23) with APIShared `BuildingPanelSections` (`docs/BUILDING_PANELS.md`; its own example registers `STRUCT_TANNERS_WORKSHOP`; present since 0.73.4). For the Stockpile icon and count, use the same broker if the Stockpile panel counts as one of its building panels ([unverified]). Otherwise keep a single injection that refreshes on the game's GUI checks rather than every frame (framework FW-23, shcde-framework-plan `PLAN.md:381`). Either way, the line joins the shared shrink-to-fit layout of rule 25.
- **AI.** Same code path for owners 1 to 8. No AI-specific stock rules (rule 17).
- **Multiplayer.** Refused (rule 18).
- **Co-install guards.** Rules 20 and 21.

### 7. Current state and the next three build steps

**Current state**
- Byzantine Rawhide 0.1.2 is **installed with a receipt**; the author's in-game QA is pending.
  - Receipt: `runtime/abi/receipts/20261013-160902.json`, AbiCheck PASS.
  - The installed DLL and `info.json` hashes matched the receipt on 2026-12-10.
  - `BepInEx/LogOutput.log` of 2026-12-08 shows `Loading [Byzantine Rawhide 0.1.2]` and the "Tanner/Stockpile transfer hooks active" line. Whether that launch was the author's session or an agent self-test is [unverified].
- What 0.1.2 does: it moves 2 of a cow's 3 hides to the Stockpile, refills the workshop instantly, and shows a temporary `Hide N` panel text.
- **RAWHIDE-01 is open** (`ISSUES.md`; `CURRENT_STATUS.md:87-90`).
- **Drafted offline:** the r19 pile (provisionally accepted) and the v12 icon (no verdict yet).
- **Prototyped, not loaded by the game:** the source order and once-per-carcass cargo (`runtime/livestock/LivestockPolicy.cs`).
- **Not built:** the Butcher, pastures, the Hunter hide, the visible trip, trade and AI rules.
- **Tracking gap:** the S-LIVESTOCK parent row was lost (`WORK_LOG.md:1583`), and no Rawhide work items exist.
- **Ownership is a draft** that needs an author ruling: the Rawhide plugin is listed under Astra, the livestock design under Sol (`OWNERS.md:67-68`). Default [Specified by Claude]: Rawhide becomes a standalone economy plugin in xCara's hands, not a Byzantine-only feature, because it acts for every player and faction. It replaces ByzantineRawhide in one install (rule 20).

**Next three build steps**
1. **Prove and harden what is installed** (no new gameplay):
   - Run the 0.1.2 QA list (`rawhide/README.md:13-18`).
   - Measure the game's per-sector capacity for good 5, and whether vanilla draws a pile for it.
   - Fix RAWHIDE-01 as rule 19 describes.
   - Declare the network mode, and rename the label to "Rawhide".
   - Add parent and child work items for the backend, pile, icon, Tanner trip, Butcher, Hunter, AI and QA.
2. **Show Rawhide properly:**
   - Rawhide icon and count in the Stockpile panel (rule 3 and the panel bullet in section 6).
   - The pile drawn in game with the r19 art over the native floor, judged by the author next to native piles.
   - The Tanner status line.
3. **First real producer: the Hunter's hide trip.** It uses APIShared's saved butchered-animal record and the one-animal hold. In the same release, Tanners take stored Rawhide first (keeping the instant refill until the visible trip exists), and, if the author confirms rule 12, the 0.1.2 move of 2 of the 3 hides is removed.

After these: the Tanner source policy and visible trip (which need the native Tanner audit and the APIShared policy), then the Butcher and pastures, then AI.

### 8. Acceptance tests

Each stock change writes one log line in this form: `Rawhide: <event> owner=<n> building=<id> source=<Hunter|Butcher|Tanner|Refund> amount=<n> stock=<before>-><after>`. Tests read these lines together with the game's own counts.

- **T1 Startup.** The log shows the plugin's load line and its "ready" line with no `Rawhide disabled` error. Whole-game AbiCheck passes.
- **T2 Capacity.** On a fresh map, add Rawhide one unit at a time. Record the count at which a second sector starts filling, and whether the pile appears. Pass: the count equals the configured stack size (48), or the spec is updated to the measured value before any art mapping.
- **T3 Conservation.** Over a 30-minute session, for each owner: Rawhide produced minus consumed, plus refunds, minus logged losses equals the change in `GetGoodAmount(owner, 5)`. Any mismatch fails the test and blocks deployment (`rawhide/README.md:20`).
- **T4 Hunter, one carcass.** Kill one deer. Pass:
  - the Granary gains the meat;
  - the Stockpile gains exactly 1 Rawhide after the Hunter's second trip;
  - saving and reloading between the meat drop and the hide drop still gives exactly +1;
  - repeated meat trips for the same carcass give no extra hide.
- **T5 Stored first, no Butcher.** With 3 stored Rawhide and a Dairy Farm, run a Tanner. Pass: the stored count falls by 3, the cow count does not change, and the Armoury gains 3 suits in a single-player mission with no fear factor, or 4 or 5 in a skirmish (the native yield bonus, section 4 "Leather per Rawhide").
- **T6 Butcher present.** With a paused Butcher, 0 stored Rawhide and a Dairy Farm, wait 10 minutes. Pass: no cow is taken, and the Tanner panel shows "Waiting for Rawhide at the Stockpile (a Butcher is present)". Repeat with an unstaffed Butcher. The paused case checks a rule adopted from the Codex write-up (rule 5); if the author rules otherwise, update the expected result.
- **T7 Butcher hold.** Fill every sector, then let a Butcher finish one animal. Pass:
  - the meat of both kills reaches the Granary;
  - the hide is held, and the Butcher takes no second animal (the panel shows "Waiting: Stockpile full");
  - after a sector is freed, the held hide is delivered once.
  - For Hunters the default is the backlog rule (Hunter Rawhide rule 15): use Hunter Rawhide tests 5 and 6. If the author picks the hold rule for Hunters too (open decision 8), repeat this test with a Hunter.
- **T8 Refund.** Kill a Tanner while he carries a reserved hide; separately, demolish his workshop. Pass: exactly one refund line each, with the hide back in the workshop or the Stockpile and nothing created twice.
- **T9 Pile and panel.** At quantities 1, 4, 12, 13, 47 and 48, the pile shows the matching r19 stage, and the panel count equals `GetGoodAmount`. The author gives the visual verdict in game.
- **T10 RAWHIDE-01 regression.** Repeat the S5 stress run with 4 AI lords and battles, plus injected refusals on a demolished workshop. Pass: the failures are logged with owner, building and state; transfers stay on for every other building; global shut-off happens only on the third failure on a live building.
- **T11 AI.** Run 90 minutes with AI lords that build Hunters, including one with no Tanner. Pass:
  - no exceptions;
  - AI hide counts obey T3.
  Measure how often AI huts fill their 3-hide backlog and forfeit hides (Hunter Rawhide rule 15). If any does, report it to the author with two options: sell-only Market trade, or an AI-only cap.
- **T12 Multiplayer.** In a multiplayer lobby the plugin does nothing and logs one refusal line, and the Script Extender no longer lists it as Clientside.
- **T13 Mod removal.** Save with Rawhide stored and a hide carried. Load without the plugin, then with it. Pass: no crash and no negative stock, the stored hides remain, and the carried hide is restored or refunded exactly once.
- **T14 Co-install.** With ImprovedHunters' Tanner feature present, or with ByzantineRawhide loaded alongside the successor plugin, exactly one log line says Rawhide transfers are off, and no hides move.
- **T15 Tanner trip failure.** Block the path to the only Stockpile that holds Rawhide; in a second run, destroy it while the Tanner walks. Pass: at most 3 Stockpiles are tried, a 60-second stall counts as a path failure, the reserved hide is refunded exactly once (rule 14), and the Tanner tries again on his next job.
- **T16 Other mods' Tanner variants.** With xCara's Sheep & Cloth installed and a Weaver beside a Tanner: no Rawhide log line ever names the Weaver's workshop, and its wool output is unchanged. Repeat with Serpens66's BugfixesAndQoL Tanner idle-delay fix on and off.

## Hunter Rawhide drop-off (the Hunter's second product)

### 1. What it is and why it matters

In vanilla Stronghold Crusader the Hunter only produces food. With this feature every animal he butchers also yields Rawhide. After he delivers the Meat to the Granary, he carries that animal's hide to the Stockpile, and the Tanner turns it into Leather Armour. A Hunter's Hut stops being a food-only building and becomes a small military supply line. This matters most once a Butcher exists, because then the Tanner takes Rawhide only from the Stockpile and stops slaughtering cows itself (shcde-byzantine-mod `docs/design/LIVESTOCK_ECONOMY.md` lines 18-22). Hunters on a wildlife-rich map then compete with pastures and Butchers as a hide source. The cost is time: the extra Stockpile walk slightly reduces his meat per minute, so the player trades a little food for armour. The author's own summary: "the hunter has more utility because in addition to meat he drops off a rawhide at the stockpile which the tanner can use" (author request, 2026-12-10).

### 2. Production chain

| Step | Building | Worker | Input | Output | Stored in | Consumed by |
|---|---|---|---|---|---|---|
| Hunt | Hunter's Hut (vanilla, unchanged) | Hunter (`CHIMP_TYPE_HUNTER`, vanilla) | One huntable animal (deer, goat; with Serpens's ImprovedHunters also rabbit, camel, own chickens, free carcasses) | One carcass, carried to the hut | Hut | Hut meat process |
| Meat | Hunter's Hut | Hunter | Carcass | Meat (native food good 0xC): base 6, about 9 in skirmish | Granary | Peasants (rations) |
| Hide (NEW) | none | same Hunter, extra walk after the Granary | The same carcass, after its Meat is delivered | Rawhide, a fixed number of units per animal (table in section 4) | Stockpile (native good 5, category 10, today) | Tanner |
| Leather | Tanner's Workshop | Tanner | 1 Rawhide = 1 native leather cycle | Leather Armour | Armoury | Barracks recruitment, market |

No new building, worker type or good is needed. The Rawhide good itself (identity, Stockpile look, icon, trade) belongs to the separate Rawhide resource section; this section only adds the Hunter as a producer.

Sources: native Hunter lifecycle from Serpens's third-party static audit, Serpens66/Stronghold-Crusader-DE-Mods `_inspect/CrusaderDE-Native-Baseline/sem/FBCB9319/knowledge/HUNTER_PREY_RULES.md` (commit ef6915af44) lines 86-93, 152-155 and 276-285. Rawhide good from shcde-byzantine-mod `runtime/livestock/rawhide/README.md` lines 3-9.

### 3. Rules

1. [Author decision] Hunters also produce Rawhide from each harvested animal (Chat 22:47Z; DM 2026-12-09 13:52: "Hunters also bring back Rawhide with each Meat delivery"; written up in `LIVESTOCK_ECONOMY.md` lines 27-28).
2. [Author decision] Order: Meat goes to the Granary first, then the Hunter carries the hide to the Stockpile (Chat 22:47Z; `LIVESTOCK_ECONOMY.md` lines 28-29).
3. [Specified by Claude, adopting the Codex write-up, `LIVESTOCK_ECONOMY.md` lines 29-30] Exactly one hide award per actual carcass, not per meat pickup or per delivery. Save/load, interrupted routes and repeated meat trips must never duplicate it. The author's own words are "with each Meat delivery" (DM 2026-12-09 13:52); in vanilla one meat pickup is one delivery per carcass (rule 10), so the two readings agree.
4. [Specified by Claude, adopting the Codex write-up, `LIVESTOCK_ECONOMY.md` line 34] The Hunter's hide yield is its own balance parameter. [Author decision] The Butcher "will double the potential leather" (Chat 22:44Z); [Specified by Claude] that advantage applies to pasture and cattle slaughter, not to Hunters.
5. [Author decision] Greek deer and stag are cosmetic variants of the native deer (type 44). They keep native hunting, meat, behaviour and the deer carry, so they also yield exactly what a deer yields (shcde-landscape-themes `DESIGN.md` lines 392-395; `docs/research/animal_native_logic_r2/README.md` lines 9-11 and 20-22).
6. [Author decision, consumer side] While the owner has a Butcher, the Tanner "waits for rawhide" (Chat 22:44Z). [Specified by Claude, adopting the Codex write-up, `LIVESTOCK_ECONOMY.md` lines 18-22] The Butcher must be completed to count, and without a Butcher the Tanner uses stored Rawhide first; the latter matches the author's DM, "the game's logic checks if the stockpile has any first" (2026-12-09 13:52).
7. [Author decision, art routing] Static 2D art (the Rawhide icon and pile) goes through the `shc-nanobanana-assets` skill; animated units stay on the 3D pipeline (shcde-byzantine-mod `AGENTS.md`, static 2D art paragraph; `art/2D_ASSETS.md`).
8. [Current build] Rawhide is native good 5 (`STORED_COW_HIDES`) in Stockpile category 10, installed as Byzantine Rawhide 0.1.2 for the Tanner only; author QA is pending (`runtime/livestock/rawhide/README.md` lines 3-9). Hunter hides are explicitly not part of it (same file, line 3).
9. [Current build] APIShared 0.84.0 (installed) records Hunter, corpse and corpse type once per butchered animal, at native site 0x1306AE, and saves that record. It runs meat-yield handlers only after checking that the record belongs to this Hunter and that its corpse is his current target (SHCDE-APIShared `src/Wildlife/HuntablePreyRuntime.Rules.cs`, `OnYield` and `RegisterSaveRecord`; `docs/HUNTING.md`, "Implementation").
10. [Specified by Claude] **Award point.** The hide is awarded when the Hunter takes the hut's meat, inside an APIShared `HunterMeatYieldEvents` handler that leaves `BaseAmount` unchanged. The duplicate key is the pair (Hunter GlobalId, corpse GlobalId); a GlobalId is a unit's id that is not reused during a game. This matches the author's "Hunters also bring back Rawhide with each Meat delivery" (DM 2026-12-09 13:52), because in vanilla one pickup leads to one delivery per carcass. Reasoning: per the native audit this is the only Hunter yield call, and "A new hunt before the pickup is impossible" (HUNTER_PREY_RULES.md lines 152-155 and 279). So there is exactly one pickup per carcass, and a Hunter killed before the pickup loses meat and hide together.
11. [Specified by Claude] **Hide units are fixed per animal type** (section 4 table) and set in config, frozen for each mission. They are NOT multiplied by the fear/skirmish productivity bonus, the CrusaderDETweaker yield multiplier (crusader-de-tweaker `Config/Core/GoodYield.cs` line 63 lists the Hunter) or ImprovedHunters' meat settings. Reasoning: the native +50% bonus is already applied once when the Tanner turns each hide into armour (HUNTER_PREY_RULES.md lines 86-93). Scaling the hide too would apply it twice.
12. [Specified by Claude] **No hide for unknown or zero cases.** An animal whose type is unknown gives 0 (for example a save written before APIShared kept the record; APIShared itself falls back to vanilla in that case, `docs/HUNTING.md`). So does any animal whose type maps to 0, and any yield whose final meat is 0. The hide shares the meat's fate. Each skip writes `HIDE_SKIPPED` with a reason.
13. [Specified by Claude] **Meat confirmation.** The Hunter's cargo moves to "Meat delivered" on the first Script Extender `OnHunterDropOffMeat` for that Hunter. The event's unit id must resolve to the cargo's Hunter GlobalId, and his carried meat must have reached 0. Further drop-off events for the same cargo do nothing. If the Granary never accepts the meat, the hide waits with the Hunter; no Rawhide before Meat (this is already enforced by `HarvestCargo.ConfirmRawhideDelivery`, `runtime/livestock/LivestockPolicy.cs` line 147).
14. [Specified by Claude] **The Stockpile errand.** Right after Meat is confirmed, take that one Hunter out of native control. Walk him to the access tile of the nearest reachable Stockpile of the same owner that has room, measured from the Granary he just used. Deposit at that exact Stockpile building, then read the stock back to confirm it. Walk him to his hut's access tile and return him to native control. In normal Stronghold layouts the Granary and Stockpile both sit near the Keep, so the extra leg is short. The hide is carried after every carcass, never batched, because the author's rule is per carcass.
15. [Specified by Claude] **Failure policy: food is never blocked by Rawhide.**
    - If the path fails, or the Stockpile is destroyed or full, try the next Stockpile, at most 3 in total.
    - If none works, the Hunter goes home and the hide goes into a saved backlog for his hut (cap 3 hide units). The backlog rides along on his next errand.
    - If the backlog is full, the new hide is forfeited with `HIDE_LOST reason=backlog_full`.
    - Hunter killed on the errand: the hide is lost, as with Medium armour carried by the Armorer (shcde-byzantine-mod `runtime/economy/ARMORER_NATIVE_UI.md`, "Carried stock is lost on carrier death").
    - Hut demolished: its backlog is lost.

    This deliberately differs from drafted safety rule 3 (`LIVESTOCK_ECONOMY.md` lines 66-68: a full Granary or Stockpile pauses the Butcher). Reasoning: a Butcher can choose not to slaughter, but hunting is the vanilla food source. Pausing vanilla food over a by-product would turn the new feature into a penalty. Needs the author's confirmation.
16. [Specified by Claude] **Save/load.** On load, an active errand is re-issued if its Hunter is alive with the same GlobalId; otherwise the cargo is dropped with `HIDE_LOST reason=carrier_missing_on_load`. The per-Hunter record of the last awarded pair makes a replayed yield award nothing.
17. [Specified by Claude] **Only plain Hunter's Huts award hides.** The award handler refuses any Hunter whose workplace carries another mod's mark: the naval Fishing Wharf, a tagged Hunter's Hut whose workers skip the native Hunter update (shcde-naval-mod `docs/FISHING_WHARF_SKIRMISH.md` lines 11-23; `docs/FISHING_PROTOTYPE.md` line 90); the Butcher's Shop, which has its own award (Butcher section); and xCara's Sheepfold, a Hunter's Hut marked through their `BuildingVariant` table "shepherd" whose worker keeps a herd (CrynCara/CrusaderDE `xCara_SheepAndCloth/src/Schaeferei.cs` lines 1-2 and 30). Wharf workers should never reach the yield call anyway; the check makes sure.
18. [Specified by Claude] **Scope.**
    - Every player 1-8, AI included, and every lord, not only Byzantine. This matches Rawhide 0.1.2, which already acts for every owner, and it gives AI Tanners the same supply.
    - Single player and map editor only. In a multiplayer world the feature logs `HIDE_DISABLED reason=multiplayer` once and does nothing, as Rawhide 0.1.2 and APIShared Stockpile goods already do (SHCDE-APIShared `docs/NATIVE_STORAGE.md`, "Single player and editor only").
19. [Specified by Claude] **Isolation.** The feature has its own config switch (`HunterRawhide`: Off / Shadow / On, default Off until the author accepts it) and its own health flag. A Tanner refill failure (open defect RAWHIDE-01, `ISSUES.md` line 628) must not stop Hunter deposits, and the reverse also holds.
20. [Specified by Claude] **No other economy hooks.** This feature adds no market trade, popularity or ration effect. Meat amounts are untouched. Trading Rawhide, its price and its Stockpile look belong to the Rawhide resource.
21. [Specified by Claude] **Art is optional.** The feature must work with native Hunter frames. The hide-carry sprite is drawn only while that Hunter's saved errand is active.

### 4. Numbers

| Quantity | Value | Tag | How to confirm |
|---|---|---|---|
| Meat per carcass | Base 6; +50% in skirmish and multiplayer, so 9; unchanged by this feature | Static audit (third-party, HUNTER_PREY_RULES.md lines 85-93), not measured in game | Log the yield amount in `HIDE_AWARD`; compare single player vs skirmish |
| Hut meat production | Up to 6 meat, one per phase while the Hunter is inside | Static audit (same audit, lines 276-278), not measured in game | Not changed; observe only |
| Rawhide per deer, including Greek deer/stag | 1 | Codex test candidate, "not approved balance" (`LIVESTOCK_ECONOMY.md` lines 47-51) | Throughput test below; author confirms |
| Rawhide per goat (`CHIMP_TYPE_GOAT`) | 1 | Claude's starting value: matches the 1-suit candidate for pasture-sized animals (pig/sheep direct = 1, same table) | Same test with a goat map |
| Rawhide per camel (`CHIMP_TYPE_CAMEL`, ImprovedHunters) | 1 | Claude's starting value | Test with ImprovedHunters on |
| Rawhide per boar | 1, once boars become huntable (disabled today in LandscapeAnimals 0.2.3.5) | Claude's starting value | Re-check when boars get a HuntablePrey registration |
| Rawhide per rabbit, chicken (`CHIMP_TYPE_RABBIT`, `CHIMP_TYPE_CHICKEN`) | 0 | Claude: ImprovedHunters keeps 10 own chickens per player and refills them for free (ImprovedHunters `README.md`, "Chickens per player"), so hides from them would be endless free leather | `HIDE_SKIPPED reason=zero_units` in log |
| Rawhide per predator or unknown type | 0 | Claude: never guess an unknown animal | Same |
| Leather per Rawhide | 1 native leather cycle; average 1.5 Leather Armour in skirmish because of the native bonus | Static audit (third-party, lines 85-93: a cow's 3 hides give 4.5 on average in skirmish), not measured in game | Count Armoury Leather per deposited hide |
| Stockpiles tried per errand | 3 | Claude's starting value | Full-Stockpile test; raise only if real layouts hit the limit |
| Backlog per hut | 3 hide units | Claude's starting value: bounds lost stock without hoarding | No-Stockpile test |
| Errand timeout (no arrival) | 60 game seconds at normal speed, then treat as path failure | Claude's starting value | Log errand durations on 3 layouts; set to 3x the longest normal errand |
| Distance cap | None | Claude: the author's rule is per carcass; long walks are the player's layout choice | Throughput test |
| Throughput target | With `HunterRawhide=On`, meat per minute per Hunter is at least 85% of the Off value, on a layout with the Stockpile within about 15 tiles of the Granary | Claude's acceptance threshold | 10-minute single-player run, 3 Hunters, On vs Off |
| Gold, wood or building cost | None (no new building) | Claude | n/a |
| Market price | Not part of this feature | Claude (belongs to the Rawhide resource) | n/a |

### 5. Art and animation needed

**What exists**
- The native Hunter (sprite file GM89) carries carcasses in two bands of 16 frames x 8 facings: deer 256-383, every other prey 1672-1799. The animal type picks the band (shcde-landscape-themes `docs/research/animal_native_logic_r2/README.md` lines 60-73). Greek deer/stag already use the deer band; the author waived further carry review.
- The Hunter also has native meat-carry frames. Serpens plans to use them as the size template for a Tanner meat variant (ImprovedHunters `TODO.md` line 25). Their atlas indices are [unverified].
- An author-approved hide shape idea, a hide laid flat (shcde-byzantine-mod `runtime/livestock/rawhide/review/worldpile/quantity_progression/r14/README.md` lines 3-5). Later Stockpile pile rounds r15-r19 are not approved.

**What is missing**
- Any sprite of a Hunter carrying a hide, and the runtime swap that shows it.
- A Rawhide icon and Stockpile pile installed in game. These are shared with the Rawhide resource and are made with Nano Banana. Note that APIShared custom Stockpile sectors can only show vanilla pile looks (SHCDE-APIShared `docs/NATIVE_STORAGE.md`, "Stockpile sectors": custom art not supported).

**This does NOT need the 3D unit pipeline.** Native workers are 2D sprite sheets with no skeleton. The project already made a 2D worker carry a new item this way: the Armorer carrying Medium armour, the "armorer carries lamellar" case. Only the carried prop was rendered, then composited into the 256 native finished-armour carry frames, with matching team-colour mask atlases (shcde-byzantine-mod `runtime/economy/MEDIUM_ARMOR_RESEARCH_2026-10-02.md` "Recommendation" and lines 300-310; `runtime/economy/ARMORER_NATIVE_UI.md`, "World art is now included"). The method is written out in "How our 2D units carry things (the 3D route)" (Route A). The public llm-art-pipeline `docs/SPRITES.md` and `docs/SHCDE.md` cover the render settings and the frame layout; the compositing step itself is not public yet.

**[Specified by Claude] Hide-carry art plan**
1. **Prop.** One generic rolled or folded hide with a visible fur edge, carried on the shoulder. It is not species-specific, because all species share one good. A roll reads at native scale and differs between facings mostly by rotation.
2. **Base frames.** Use the native frames the Hunter actually plays while the mod walks him. These must be measured first (build step 1). If the errand plays his meat walk, composite the prop into that family. If it plays the empty walk, Route A does not apply: the empty walk has no load in the arms, and compositing onto it is ruled out (carried-goods rule 12). Then either put the errand worker into a native carry family (for example by setting his carry field to a safe good, which first needs an audit that no Meat or other good is credited on arrival) or redraw his walk as Route B. Composite the prop into every frame and facing, and keep each native pivot and shadow. If the family is a 16 x 8 block like the carcass bands, it is 128 slots, each with a primary and an x image: 256 colour images plus 256 masks; slot = start + phase x 8 + facing ("How our 2D units carry things", "Game facts every carry has to match"; llm-art-pipeline `docs/SHCDE.md` section 4).
3. **Making the 8 prop views.** Either render the static prop in 8 facings with Blender, using the llm-art-pipeline tools (a single static object, not an animated unit), or paint 8 consistent views by hand. Place the prop per frame along the hand/shoulder anchor taken from the native meat-carry frames. Nano Banana suits the icon, pile and button, not 256 frame-consistent composites.
4. **Runtime.** Register `PaintEvents.TryRegisterBodySprite` with a file filter for GM89 and a low order, as exact-identity art should use (SHCDE-APIShared `docs/PAINT.md`, "Usage" and "Order and claims"). The broker does not know which unit it is painting (PAINT.md "Limitations"), so bind renderers to the Hunter through Script Extender unit visual events, as the Armorer does. Claim the paint only while that Hunter's errand is active. If art is missing, or another mod already claimed the paint, the native frames stay and the feature still works.
5. **Coordinate with Serpens.** They plan species-specific Hunter carry art through the same paint broker (ImprovedHunters `TODO.md` lines 26-30), and they asked modders for Hunter carry animations on 2026-11-27 (Crusader DE modding Discord, #general-modding). That statement is Serpens's, not the author's. Hide art and carcass art never paint at the same time, because the carcass leg ends before the errand starts. Both should still follow the same claim rules.

### 6. Technical approach

Plain-language glossary: a *hook* or *detour* intercepts a native game function. *Readback* means reading a value again after writing it, to prove the write landed. A *GlobalId* is a unit's id that is not reused during a game.

**Facilities that exist today**
- **Award.** `HunterMeatYieldEvents.TryRegister` in APIShared 0.84.0 (installed). Registering a handler also turns on APIShared's corpse capture at 0x1306AE (`HuntablePreyRuntime.Rules.cs`, `UpdateMeatDemand`). Handlers run only after APIShared has checked that its record's corpse equals the Hunter's current target, `r_AI_ContextTargetUnitGlobalId` (`OnYield`). So inside the handler, the Hunter's GlobalId and that target field are the validated (Hunter, corpse) pair. The public `HunterMeatYield` object carries only `HunterUnitId`, `PreyType`, `VanillaBaseAmount` and `BaseAmount` (`src/Wildlife/HunterRules.cs`, class `HunterMeatYield`).
- **Meat confirmation.** Script Extender `OnHunterDropOffMeat` reports the correct unit id and fires after the meat is stored (shcde-script-extender v2.14.6 `src/SHCDESE.BepInEx/Detours/BulkUnitDetours.cs` lines 606-628; HUNTER_PREY_RULES.md line 300). Do not use `OnHunterPickUpMeat` for identity: it reports a wrong unit id unless APIShared corrects it (SHCDE-APIShared `docs/SCRIPT_EXTENDER_FIXES.md`, "Hunter event unit ids").
- **State model.** `HarvestCargo` in shcde-byzantine-mod `runtime/livestock/LivestockPolicy.cs` lines 115-151 already enforces Meat first, no Rawhide before Meat, and no double confirmation. It is an offline prototype that the game has never loaded (`runtime/livestock/README.md` lines 3-8).
- **Deposit.** Native good 5 via `TryAddGood` / `AddGoodToGoodsyard` under the engine lock, with readback and undo, following `runtime/livestock/rawhide/Plugin.cs` lines 107-139. If Rawhide later becomes an APIShared Stockpile good, use `TryExchange` on the exact sector with an owner sequence (`docs/NATIVE_STORAGE.md`, "Stockpile sectors"). APIShared Stockpile goods do not support cargo, so this feature keeps its own custody record either way.
- **Walking a worker.** `GameUnitManagerAPI.MoveToTile` to a building's access tile, plus an arrival check, as the naval carrier does (shcde-naval-mod `runtime/src/FishingController.cs` lines 249-275).
- **Saves.** APIShared `VersionedSaveData`, the facility APIShared uses for its own Hunter record (`HuntablePreyRuntime.Rules.cs`, `RegisterSaveRecord`).

**[Specified by Claude] Design**
- **Award handler.** Register late (for example order 1000) so it reads the final `BaseAmount` after other mods such as ImprovedHunters. Never change the amount. Build the cargo with `CarcassToken` = (Hunter GlobalId, corpse GlobalId), the prey type, and units from the config table.
- **APIShared change (additive).** Expose `HunterGlobalId` and `CorpseGlobalId` on `HunterMeatYield`, so consumers do not rely on the target-field equality. Serpens's TODO already asks for read access to the captured animal (ImprovedHunters `TODO.md` line 26). The author is an APIShared co-maintainer; tell Serpens about the change.
- **State machine per Hunter.** `MeatInHand` → `MeatDelivered` → `OnErrand(targetStockpile, attempt)` → `Delivered`, or `Backlogged`, or `Lost(reason)`. One active cargo per Hunter.
- **Holding the Hunter (the missing piece).** Build one shared "worker hold / errand" service in APIShared: `TryHold(unitGlobalId, ownerGuid)` skips the native update for that unit until released; the hold is saved, released on death, and refused in multiplayer. Do NOT add a second private detour on HunterUpdate 0x12FC70: ByzantineNaval already detours it for wharf workers (`FishingController.cs` line 56), and APIShared has native stubs inside it. Wharves, this feature and a later visible Tanner pickup walk would all use the same service. Release the Hunter only once he stands at his hut's access tile, where native code would expect him after a normal return. Which native state to resume is [unverified] and must be audited first. Before specifying the service, review the three ways xCara's released chains already move native workers off their routine: the beekeeper is remapped to the Dairy Farm's cattle-farmer type (14) and walks the native cheese route (CrynCara/CrusaderDE `xCara_HoneyAndCandles/src/Imker.cs` lines 6-21); the Weaver's marked Tanner's workshop has its native cow search stubbed and its worker walked with `MoveToTile` (`xCara_SheepAndCloth/src/Weber.cs` lines 1-10 and 35); the shepherd is kept from hunting by a `HunterTargetPolicies` refusal (`src/Schaeferei.cs` line 69). One of these may make the hold service smaller or unnecessary.
- **Save record** (`ByzantineHunterRawhide`, version 1):
  - per Hunter: GlobalId, hut building id, corpse GlobalId, prey type, units, phase, target Stockpile, attempt count;
  - per hut: backlog units;
  - per Hunter: last awarded pair.

  On load, validate each Hunter (alive, same GlobalId) and re-issue or drop his cargo (rule 16).
- **Where the code lives.** Inside the existing `runtime/livestock/rawhide` plugin, which already owns the good-5 deposit and the native-audit pins, as a separate component with its own health flag and the `HunterRawhide` switch. Put the deposit behind one small interface, so swapping native good 5 for an APIShared Stockpile good changes one class.
- **AI.** No AI code. AI Hunters run the same native routine, so the errand applies to them automatically. ImprovedHunters' prey choice counts the walk to the Granary but not the new Stockpile leg (ImprovedHunters `README.md`, "Better choice of prey"); that is acceptable.
- **Multiplayer.** Refused (rule 18). None of the pieces is multiplayer-safe: the hold service, the custody record and Stockpile goods.
- **ImprovedHunters.** Compatible by design:
  - Free carcasses pass 0x1306AE, so they award hides (HUNTER_PREY_RULES.md line 280).
  - Extra species come through the APIShared catalog.
  - Our meat handler changes nothing.

  Its Tannery meat slider acts on the cow's 3 hides that Rawhide 0.1.2 moves; that is a Rawhide-resource interaction, tested here only for non-interference.
- **Evidence log lines** (every line carries owner, Hunter GlobalId and corpse GlobalId):
  - `HIDE_AWARD`: prey type, units, meat amount
  - `HIDE_SKIPPED`: reason
  - `HIDE_MEAT_CONFIRMED`
  - `HIDE_ERRAND start` / `arrive` / `deposit`: Stockpile id, before/after readback
  - `HIDE_BACKLOG`: hut, units
  - `HIDE_LOST`: reason
  - `HIDE_DISABLED`: reason
  - `HIDE_COUNTERS` at mission end: awarded = deposited + backlogged + lost

### 7. Current state and the next three build steps

**Current state**
- **Design:** the author's chat decisions as written up in `LIVESTOCK_ECONOMY.md` lines 27-34; the per-carcass and separate-yield wording there is the Codex write-up's (rules 3 and 4). Production rule 5 (lines 74-78) was drafted by Sol (Codex), not the author. `OWNERS.md` lines 67-68 mark the livestock design and the Rawhide plugin as DRAFT and needing an author ruling.
- **Offline model:** `HarvestCargo` with 6 Hunter checks in `runtime/livestock/checks/Program.cs` lines 58-76. Sol recorded 17 passing checks (`WORK_LOG.md` line 1555); they were not re-run for this specification.
- **Game code: none.** No plugin in shcde-byzantine-mod or shcde-landscape-themes uses `OnHunterDropOffMeat`, `HunterMeatYield` or the Hunter type (search 2026-12-10).
- **Destination good:** Rawhide 0.1.2 is installed and enabled for the Tanner only. Its author QA is pending and defect RAWHIDE-01 is open.
- **Identity record:** built and installed inside APIShared 0.84.0, but not yet used for hides.
- **Hold/errand service:** does not exist in APIShared. xCara's released chains move native workers in three other ways (section 6, "Holding the Hunter"); review them first.
- **Carry art:** none.
- **Tracking:** no work item. The old S-LIVESTOCK row is missing from `PROJECT_WORK_ITEMS.json` and from the shared working copy of `ISSUES.md`; it survives only in `ISSUES.md` at HEAD (line 31, checked 2026-12-10). Create a work item when xCara takes ownership.

**Next three build steps**
1. **Shadow mode (log only, no stock writes).** Add the award handler, the drop-off confirmation and the save record behind `HunterRawhide=Shadow`. This proves one award per carcass across saves, two Hunters and ImprovedHunters, before any stock changes. In the same build, add a diagnostic GM89 paint logger bound to one Hunter, to record which image numbers he shows on his native walks (this answers the base-frame question for the art).
2. **APIShared groundwork.** Review xCara's worker routes (section 6), then build the worker hold/errand service and the additive `HunterGlobalId`/`CorpseGlobalId` fields, with Serpens informed. Also audit the native Hunter state after a meat delivery (what state to release him into). Plan to move the naval wharf onto the service later.
3. **Errand and deposit.** Implement the Stockpile walk, the deposit with readback, and the failure policy (3 Stockpiles, backlog 3, forfeit). Ship with `HunterRawhide=Off` by default and hand to the author for QA. Hide-carry art follows as a separate step once the frames from step 1 are known.

**Author confirmations needed** (Claude's defaults are already in the rules):
- 1 hide per deer/stag, goat and camel (and boar later); 0 for rabbits, chickens and unknown animals.
- When no Stockpile has room: backlog then forfeit (Claude), not pausing the Hunter.
- AI lords included; every lord, not only Byzantine.
- A fixed hide count, not scaled by bonuses.
- One generic hide-carry sprite for all species.
- The APIShared additions.
- Ownership: xCara, replacing the Sol/Astra DRAFT rows.
- The Codex write-up's points adopted here: one award per carcass (rule 3) and a separate hide-yield setting (rule 4).

### 8. Acceptance tests

All are single player unless stated. Each must be proven by log lines, not by a build.

1. **Shadow mode.** Hunt 5 deer: 5 `HIDE_AWARD` lines with 5 distinct corpse GlobalIds and 5 `HIDE_MEAT_CONFIRMED`, with zero Stockpile changes.
2. **One deer, feature On.** The log order is award → meat confirmed → errand start → arrive → deposit. The Stockpile hide count rises by exactly 1 (readback before/after), and only after the Granary meat.
3. **Shared corpse.** Two Hunters on one corpse, or an ImprovedHunters free carcass: exactly one award.
4. **Save/load at each phase.** Save and reload in each of MeatInHand, MeatDelivered, OnErrand and after the deposit. Total deposited + backlogged hides = carcasses x units, with no duplicates.
5. **Full Stockpile.** `HIDE_BACKLOG` appears. After space is freed, the next errand delivers backlog plus the new hide.
6. **No Stockpile.** The backlog reaches 3, then `HIDE_LOST reason=backlog_full`. Meat deliveries continue normally.
7. **Hunter killed on the errand:** `HIDE_LOST reason=carrier_died` and no stock change. **Hut demolished with a backlog:** `HIDE_LOST reason=hut_removed`.
8. **Fishing Wharf on the map:** no `HIDE_` lines for wharf workers. **Wildlife:** a goat gives 1 hide. With ImprovedHunters on, a rabbit or chicken gives `HIDE_SKIPPED reason=zero_units`.
9. **Mission and skirmish.** In a single-player mission with no fear factor, meat per carcass is 6; in a skirmish it is 9; the hide is 1 in both. A Tanner turns the hide into Leather Armour: Armoury +1 in the mission, +1 or +2 in turn in the skirmish.
10. **Isolation.** Force a Tanner refill failure (RAWHIDE-01 path): Hunter deposits continue. **Multiplayer lobby:** `HIDE_DISABLED reason=multiplayer` and no awards.
11. **Throughput.** 10 minutes, 3 Hunters, On vs Off: meat per minute is at least 85% of Off. At mission end, `HIDE_COUNTERS` balances (awarded = deposited + backlogged + lost).
12. **Art, if installed.** Hide sprites show only during the errand, in all 8 facings, and team-colour masks are correct. With the art files removed, the feature still runs on native frames. The author's visual verdict is required.
13. **Other mods' Hunter's Huts.** With xCara's Sheep & Cloth installed, a Sheepfold beside a plain Hunter's Hut, plus a Butcher's Shop once it exists: no `HIDE_AWARD` line ever names the Sheepfold's or the Butcher's worker, and plain Hunters still award hides.

## Butcher building (Meat plus Rawhide from one animal)

**Status, 2026-12-10:** designed, not built. Nothing of the Butcher runs in the game yet. The author's decisions date from 2026-10-11. Everything tagged [Specified by Claude] was added on 2026-12-10, because the author deferred the design gaps to Claude. Each of those decisions is a buildable default that the author can overrule.

Short names for sources used in this section:

- **LE** = `shcde-byzantine-mod/docs/design/LIVESTOCK_ECONOMY.md`. It is a draft written up by a Codex agent. Its "Author decisions" list contains some wording the author never said; this section tags only the author's actual words as author decisions.
- **LP** = `shcde-byzantine-mod/runtime/livestock/LivestockPolicy.cs`. This is offline policy code that the game never loads.
- **HUNT** = `SHCDE-APIShared/docs/HUNTING.md` at tag `APIShared/v0.73.4` (an earlier release; the game now has 0.84.0).
- **BSTATE** = `SHCDE-APIShared/docs/BUILDING_STATE.md` (0.73.4).
- **WHARF** = `shcde-naval-mod/docs/FISHING_WHARF_SKIRMISH.md`.
- **RAW** = `shcde-byzantine-mod/runtime/livestock/rawhide/README.md`.
- **Chat** = the author's Codex thread "SHCDE - Butcher" from 2026-10-11. Times are UTC. It is a chat record, not a repo file.

### 1. What it is and why it matters

The Butcher's Shop is a new Food building with one worker. The Butcher takes one grown animal from his lord's pasture: pigs for Crusader lords, sheep for Arab lords. He takes a dairy cow only if the player has allowed it. He turns that one animal into two goods: Meat, which he carries to the Granary, and Rawhide, which he then carries to the Stockpile, where the Tanner uses it to make Leather Armour.

This makes livestock a real food source next to farms and hunting. It also ties the food economy to the army: an animal that goes through the Butcher feeds people and gives twice the leather a Tanner gets by slaughtering it himself.

The herd sets the pace, not a timer. A lord who builds too many Butchers empties his pastures, and butchering dairy cows deliberately trades cheese for extra meat and leather. That fits the author's food rules: "there should be no standout optimal way that works well in every scenario", and "the more resources you have access too, the better it is if you can use all of them" (Chat 22:08Z; LE:108-120).

### 2. Production chain

| Step | Building | Worker | Takes | Makes | Stored in | Used by |
|---|---|---|---|---|---|---|
| 1 | Pig farm (Crusader) or sheep pasture (Arab), about the size of a dairy farm (see the Pasture section) | pasture's own | land, time | grown pigs or sheep | stay in the pasture | Butcher (first choice) |
| 1b | Dairy farm (native) | native farmer | native | cows and cheese | on the farm | Butcher only when "Use dairy cattle" is on; native Tanner by default |
| 2 | **Butcher's Shop (new)** | 1 Butcher | 1 eligible animal | 1 carcass = Meat + Rawhide | the worker's saved cargo | - |
| 3 | Granary (native) | the Butcher carries it | Meat | food stock | Granary | rations, market |
| 4 | Stockpile (native) | the Butcher carries it | Rawhide | hide stock | Stockpile | Tanner |
| 5 | Tanner's workshop (native) | Tanner | 1 Rawhide per suit | Leather Armour | Armoury | troops |

**Goods:** no new good is needed. Meat is the game's own `STORED_FOOD_MEAT` (good 12). Rawhide is the game's own `STORED_COW_HIDES` (good 5). Both are defined in the Script Extender source at tag v2.14.6, `src/SHCDESE.BepInEx/Interop/Enums.cs`: hides at line 17, meat at line 24. The game already saves both goods.

The native goods table puts good 5 in the same Stockpile category as wood, stone and iron (RAW:5). Do not use APIShared's virtual goods inventory (`CustomGoodsInventory`) here: both goods are native, so it is not needed. That inventory exists on the APIShared `develop` branch (`Content/Goods/CustomGoodsInventory.cs`, `docs/CUSTOM_GOODS.md`) and is in no release (not in tags `APIShared/v0.84.0` or `APIShared/v0.84.1`).

### 3. Rules

1. **[Author decision] One animal, two goods.** A Butcher turns one animal into Meat for the Granary and Rawhide for the Stockpile, so meat and leather never compete for the same animal. The Tanner uses Rawhide "rather than slaughtering cows themselves" (Chat 21:46Z; LE:23-26).
2. **[Author decision] Animals by culture.** Crusader lords keep pigs and Arab lords keep sheep. The game's goats are not used: "No, we can't use the goats in-game. What matters is what was most common" (Chat 20:41Z to 20:57Z; LE:10-12). Which pasture a Byzantine lord gets is still open.
3. **[Author decision] Pasture animals first; cows only with permission.** "They both should prioritize pasture animals only resorting to beef when they run out if the player toggles it on. The Tanner will just default to cows if there are none, but the butcher will require explicit permission" (Chat 22:44Z; LE:13-17).
4. **[Specified by Claude] The permission switch.** Each Butcher's Shop gets one switch, **"Use dairy cattle"**, which is **off by default**.
   - Shift+click sets every Butcher's Shop you own to the same value.
   - The building panel shows the switch beside a source line, for example "Source: Pigs", "Source: Dairy cattle", "Waiting: no eligible animals (Use dairy cattle is off)" or "Waiting: Stockpile full".
   - Reason: the author said "butcher shop switch". A switch on each shop lets a player allow cows only at the shop beside the dairy farms. Shift covers the case where the player wants one setting for every shop.
5. **[Author decision] Double leather.** "The butcher will double the potential leather that can be made" (Chat 22:44Z; LE:31-34). This means more leather per animal. It does not make Tanners work faster.
6. **[Author decision] The herd sets the pace.** "The butchers produce food at a reliable rate, but can't when they run out of a food source. So we have to be careful not to make them burn through it too quickly" (Chat 21:46Z; LE:25-26). Meat comes only from real animals, never from a timer.
7. **[Specified by Claude] Which animals are eligible.**
   - Never a young animal.
   - A pasture animal only while its pasture still keeps the breeding floor of grown animals after it is taken. The number belongs to the Pasture section, which sets it at 1 (floor F, Pasture rule 17).
   - A dairy cow only from a farm whose herd is full, at most one reserved cow per farm at a time, and never the farm's last cow.
   - Reason: the herd has to regrow. The prototype has a "breeding reserve" flag (LP:71-75), but nothing sets it, and LE:59-62 gives no number.
8. **[Specified by Claude] Nearest animal first.** The Butcher takes the nearest reachable eligible animal. If two are equally near, the older one goes first. On the recommended route, the game's own Hunter search applies distance and sight after our filter (HUNT:107-108). This replaces the prototype's "oldest anywhere" rule (LP:86-88). When the sections were merged, this was aligned with the Pasture section: between pastures, its abundance order comes first (Pasture rule 18, from the author's wish to "select the source of meat based on abundance"), so the target policy refuses animals in pastures with fewer eligible animals than the best pasture, and nearest-first then decides among the rest.
9. **[Specified by Claude] The kill happens in the pasture, Hunter style.** The Butcher walks to the animal, kills it, cuts the carcass where it falls and carries the Meat home to his shop, just as a Hunter does. Leading the live animal back to the shop is a later visual upgrade (Path B, section 6.9). Reason: this route reuses released APIShared code that already records each butchered animal once and keeps that record in saves (HUNT:115-131, 180-187).
10. **[Specified by Claude] Meat first, then Rawhide.**
    - After the Meat is in the nearest owned Granary, the same worker carries the carcass's whole Rawhide bundle to the nearest owned Stockpile, then walks home.
    - This is the author's own order for Hunters: Hunters deliver Meat, then carry the Rawhide to the Stockpile (Chat 22:47Z; LE:27-30; repeated by the author on 2026-12-10).
    - So one saved cargo model serves both Butchers and Hunters (LP:117-151).
11. **[Specified by Claude] One carcass at a time.**
    - A Butcher who still holds undelivered Meat or Rawhide takes no new animal.
    - If a Granary or Stockpile is full, he keeps the saved cargo and waits until there is room. Nothing is thrown away or created twice.
    - This follows the drafted rule at LE:66-68 and the Fishing Wharf precedent, "Full granaries hold a worker's cargo until another has space" (WHARF:51).
    - The Rawhide walk tries at most 3 Stockpiles; 60 game seconds with no arrival counts as a path failure. When every Stockpile fails, he keeps the cargo, walks home and tries again before his next animal, still under the one-carcass hold above.
12. **[Specified by Claude] Rawhide is paid at most once per carcass.** Saves, loads, interrupted walks or several meat trips never pay it twice. Reason: this is the guarantee of the Codex write-up's Hunter rule ("one hide award per actual carcass", LE:29-30), which this spec adopts, and the Butcher shares the code. The author's own words for Hunters are that they drop the Rawhide off after the Meat (Chat 22:47Z).
13. **[Specified by Claude] Interruptions.**
    - Before the kill: the reservation is released and nothing is paid.
    - After the kill: the cargo belongs to that carcass.
    - If the worker dies while carrying, that cargo is lost once and never paid later.
    - If the shop is demolished or captured, pending Rawhide is cancelled. Meat already on the native Hunter trip follows the game's own rules.
    - Save and load restore the cargo exactly.
14. **[Author decision] Tanners wait for Rawhide while a Butcher exists.** "When the butcher is around, the tanner waits for rawhide" (Chat 22:44Z; LE:18-22).
15. **[Current build + Specified by Claude] How Tanners behave until rule 14 can be built.**
    - No hook can yet stop a native Tanner from fetching a cow (section 6.6), so the Butcher ships first with Tanners unchanged.
    - The installed Rawhide 0.1.2 already moves one stored hide into a Tanner's workshop when the Tanner uses its last one (RAW:7). So Tanners spend Butcher hides before going for a cow.
    - Add the full wait once a hook to stop the Tanner exists. When it is added, a paused Butcher still counts as present. After the last Butcher's Shop is gone, Tanners use stored Rawhide first, then return to slaughtering. These two points are Codex-drafted rules from LE:18-22 and 79-81, adopted here; the author has not said them themselves, so they need their ruling (open decision 38).
16. **[Author decision, tentative; Current build] Rawhide is the game's stored cow-hide good.** The author said "We'll try to use stored cow hides I guess" (Chat 23:06Z). The installed Rawhide 0.1.2 already keeps good 5 in the Stockpile (RAW:5). This replaces LE:98-102, which still asks for a separate saved resource.
17. **[Specified by Claude] Butcher Meat is ordinary Meat.** It is the same good as hunted Meat, with the same rations, popularity and market price, and it adds no new food type to the variety bonus. Reason: this needs no new code. "All Meat is one food category" is a Codex proposal (LE:118-119), not an author ruling. A separate pork good can come later if the author wants it.
18. **[Specified by Claude] Every lord can build the Butcher's Shop.** Only the pasture depends on culture. Reason: one Butcher serves both the pig and the sheep chain.
19. **[Specified by Claude] The building itself.**
    - Name "Butcher's Shop", on the Food build page, one worker.
    - The Hunter's Post footprint and cost to start with; the author tunes the cost.
    - Tooltip: "Butcher's Shop: the butcher takes grown animals from your pastures, brings Meat to the Granary and hides to the Stockpile. Dairy cows only if you allow it."
20. **[Specified by Claude] AI.**
    - The first release is for human players only.
    - No Hunter of any lord, AI included, may take animals from its own pastures or dairy farms (section 6.3).
    - Later, an AI lord builds at most one Butcher's Shop per pasture it owns and never turns on dairy cattle. LE:105-106 asks the AI to avoid using up its dairy cows.
21. **[Specified by Claude] Multiplayer.** Singleplayer comes first. Every building block used is already synchronized for multiplayer, so multiplayer later needs no redesign (section 6.8).
22. **[Author decision] Order of work.** "Right now the main thing is making the new butcher and pasture animal sets along with this new tanner/butcher relationship." Food-balance tuning comes later: "just keep this plan documented for later" (Chat 22:44Z; LE:3-6, 108-126).
23. **[Specified by Claude] Mod removed, or a save re-saved without it.** The shop is a Hunter's Post to the game, so without the mod it is an ordinary Hunter's Post and its worker hunts as a vanilla Hunter. Undelivered Rawhide cargo is lost; Meat already on the native trip follows native rules. When the mod is loaded again, a shop whose `BuildingStates` mark survived is a Butcher's Shop again, with an empty cargo. Whether a save written without the mod keeps the mark is [unverified] (test 15).
24. **[Specified by Claude] Mission modes that refuse custom prey.** APIShared admits registered types other than deer and goat only in mission modes that allow custom gameplay mods (HUNT:145-146). In a mode that refuses them, the Butcher's Shop button is hidden or disabled with the reason "Not available in this mission", existing shops stay idle with the panel line "Waiting: livestock not available in this mission", and no Hunter takes livestock there (test 16).

### 4. Numbers

| What | Value | Kind | How to confirm |
|---|---|---|---|
| Leather per cow, Tanner slaughters directly | 3 suits | Native: official manual (LE:38-40); the native Tanner adds 3 hides per cow (RAW:5) | Unchanged vanilla behaviour |
| Rawhide per cow through the Butcher | 6 | Author's doubling (rule 5) of the manual's 3 | Cow run |
| Rawhide per pig / per sheep through the Butcher | 2 / 2 | Codex draft candidate, "not approved balance" (LE:45-49); Claude keeps it for the first test | Leather run |
| Leather per pig / sheep, Tanner slaughters directly | 1 / 1 | Codex draft candidate (LE:45-46); belongs to the Pasture and Tanner work | Leather run |
| Base Meat per pig / sheep / cow | 6 / 6 / 12, plus the game's normal worker bonus; set per animal in the meat handler (6.3) | Claude's starting value. The game gives a Hunter 6 base meat for every animal, with its bonus added afterwards (HUNT:117, 127), so a pig or sheep equals one hunted deer and a cow equals two | Food run |
| Bonus on Rawhide | none: a fixed number per animal | Claude, so leather accounting stays exact | Cow run |
| Workers per shop | 1 | Claude, like the native Hunter's Post and Tanner | - |
| Footprint and cost | the Hunter's Post's | Claude's starting value; the author tunes it | - |
| Breeding floor | 1 grown animal kept per pasture (floor F) | Claude's candidate, set in the Pasture section (rule 17) | Pace run |
| Dairy cow eligibility | full farm only, 1 reserved cow per farm, never the last cow | Claude. How many cows make a full native dairy herd is **[unverified]**: measure it | Cow run |
| Work pace | the native Hunter cycle (walk, kill, cut, carry); no extra timer in the first release | Claude | Pace run |
| Butcher job time J | assumed 0.8 x the pasture growth interval G (placeholder 24 s at G = 30 s): walk, kill, cut, Meat trip, Rawhide trip and return | Claude's planning assumption. Measure J in the pace run, then tune G, not J | Pace run |
| Rawhide per trip | the whole carcass (2 or 6) in one trip | Claude | Cow run |
| Market | Meat at the native price. Rawhide trade belongs to the Rawhide section | Claude | - |
| Pace target | 1 shop per pasture is the design ratio: busy about 80% of the time (J / G), herd near the floor F but never below it. 2 shops on one pasture: each idle about 60%. 1 shop for 2 pastures: busy all the time, and both herds stay above F | Claude, from rule 6 and the J row | Pace run |
| Food target | Butcher plus pasture gives food per worker within 25% of a native Hunter on a deer-rich map, and less food per map tile than the best native farm | Claude, from the author's "no standout optimal way" (Chat 22:08Z) | Food run, then the later food-balance experiment (LE:108-120) |

**Measurement runs.** Use a fresh singleplayer skirmish, 20 game minutes each, and record from the log.

- **Cow run:** one full dairy farm, switch on, one Butcher. Check Meat base 12 and the final amount, hides exactly +6 per cow, and cheese output before and after. Also note what a "full" dairy herd is.
- **Leather run:** compare (a) dairy farm plus Tanner with direct slaughter, (b) dairy farm plus Butcher (switch on) plus Tanner, and (c) pasture plus Butcher plus Tanner. Expect (b) to give about twice the suits per cow of (a).
  - If (c) beats dairy leather per minute on equal land, slow the pasture rather than changing the integers.
  - If a Tanner fed only by pastures is idle more than half the time, raise pig and sheep Rawhide to 3.
- **Pace run:** one pasture with one shop, then with two shops. Record J (the time per job), animals taken, the busy share of the time and the lowest herd count. The herd must never drop below the floor.
- **Food run:** one shop plus one pasture against one Hunter on a deer-rich map, and against a dairy farm and an orchard. Record food per minute, workers and tiles used.

### 5. Art and animation needed

| Item | Exists now | Missing | Route | Who |
|---|---|---|---|---|
| Butcher's Shop building tiles | nothing (`shcde-byzantine-mod/art/livestock/README.md:21-22`) | all, on the Hunter's Post template: `tile_buildings2` 560, 3x3 tiles of 64 x 32 px (skill `references/formats.md` lines 29 and 38-42), lit from the upper right (line 90) | 2D, Nano Banana | xCara |
| Build-menu button | nothing | 1 button, from a native button template: the Hunter's is 157 x 150 px, shown 58 px high in a slot of about 70 px (skill `references/formats.md` lines 77-78 and 82-86) | 2D, Nano Banana | xCara |
| Panel source icons (pig, sheep, cow, waiting) | nothing | 4 small icons; the skill's icon format is 100 x 100 px with the object 60 to 80 px, plus a hover copy (`references/formats.md` line 76) | 2D, Nano Banana | xCara |
| Butcher worker | nothing | idle, walk, walk carrying Meat, walk carrying a Rawhide bundle, kill, cutting the carcass, death | v1: the native Hunter (GM 89) frames, with his "other prey" carcass band 1672-1799 and his native meat walk, plus a Route A hide composite for the Rawhide walk. Later: a full 3D Butcher (Route B) | v1 hide composite: the maker of the Hunter hide set ("Carried-goods worker sprites"). Full 3D Butcher: xCara by default, with the author's verdict |
| Pig and sheep animals | unmodified CC0 Quaternius donors with Idle, Walk, WalkSlow, Run, Jump and Death actions; not approved (`art/livestock/README.md`) | game sprites in 8 facings, shadows, carcass | 3D | Pasture section |
| Meat in the Granary, hide pile in the Stockpile | native Meat art; hide pile under review in its own track | - | - | Rawhide section |

**Placeholders for the first playable slice [Specified by Claude].** The shop and worker show the native Hunter's Post and Hunter pictures at runtime, as the Fishing Wharf shows the Hunter Hut (WHARF:21-25). No game pixels are shipped. The kill will look like a bow shot until the Butcher's own sprites exist. That is acceptable for testing only; see the open questions.

**Pictures must be chosen per building and per worker.**

- The Script Extender's `Override/Atlas/<group>/` replaces a picture group everywhere (`shcde-byzantine-mod/art/2D_ASSETS.md:17`).
- The Butcher's Shop is a tagged Hunter's Post and its worker is a tagged Hunter. Putting Butcher art into those groups would therefore reskin every Hunter's Post and every Hunter in the game.
- Butcher art must be drawn only for tagged shops and workers. The Byzantine mod does this for its Lamellar and medium-armour art: art is keyed to the exact producing building or mode, not swapped for every Armourer (`runtime/economy/LAMELLAR_ROUTE.md:84-85`; `runtime/economy/ADDING_GOODS.md:135-140`).
- The APIShared docs (up to 0.84.1) and the Script Extender document no per-building or per-unit picture selector. xCara Core 1.0.0 already shows "own graphic" on marked vanilla buildings, their Beehive and Candle maker (CrynCara/CrusaderDE `xCara_HoneyAndCandles/README.md` lines 12 and 17), marked through their `BuildingVariant` engine (`xCara_Core/src/BuildingVariant.cs` lines 1-8), and their stack art draws only on claimed tiles through `LordVariantPackage.CreateForTiles` (`xCara_Core/src/StackArt.cs` line 65). How their building graphics are selected is [unverified] until read. Reuse that route for the Butcher's Shop rather than writing a new one.

**How a 2D worker "carries" goods.** A carried good is not a separate sprite. It is painted into its own family of worker walking frames, rendered from the 3D model with the good in the worker's hands.

- How walking families are laid out (16 phases x 8 facings at `slot = base + 8 x phase + facing`, with the native Armourer as the reference, `shcde-byzantine-mod/art/medium_armor/README.md:64-80`) is described in "How our 2D units carry things (the 3D route)", section "Game facts every carry has to match".
- The Butcher therefore needs at least three walking families: empty, with Meat, and with Rawhide. Each also has the native in-between ("x") frames.
- The render process, facings and scale are in the public `llm-art-pipeline` repo, `docs/SHCDE.md` sections 4-6. Its animation tables cover military units only, so a civilian worker table is new work.
- [Specified by Claude] Who makes the frames: the v1 hide composite comes from whoever makes the Hunter hide set (the author's side until Route A is published, then xCara; "Carried-goods worker sprites", section 7). A later full 3D Butcher is xCara's by default, rendered in the native family layout above, because they already render full workers in 8 directions with team-colour masks and shadows (their Dervish skin, CrynCara/CrusaderDE `xCara_DervishSkinDE/README.md` lines 5-8 and 26-33). The author confirms the split (open decision 33).

**Rules for xCara's static art** (`art/2D_ASSETS.md:22-36`):

- every paid image batch needs the author's yes;
- extracted game sprites are size templates only and never ship;
- shipped art gets a CREDITS line naming Nano Banana and the model ID.

### 6. Technical approach

**6.1 What is already installed and usable.**

- Script Extender 2.15.2 and APIShared 0.84.0, installed 2026-12-09 (`shcde-byzantine-mod/WORK_LOG.md:4578`). The APIShared facilities below were checked against the 0.73.4 docs. See also the dependency table in `shcde-byzantine-mod/CURRENT_STATUS.md`.
- **Hunting (APIShared):**
  - `HuntablePrey.TryRegister` admits any raw unit type, including new ones (HUNT:8-36).
  - `WithOwnPlayerPrey()` lets Hunters take animals of their own player (HUNT:42-47).
  - `WithCorpseRemovedWhenButchered()` removes the carcass when butchering starts, so nobody else picks it (HUNT:48-49).
  - `HunterTargetPolicies` is an allow-or-refuse rule per candidate, with the Hunter's id (HUNT:95-113).
  - `WithBaseMeat` and `HunterMeatYieldEvents` set meat per animal type, and APIShared saves which animal each Hunter butchered (HUNT:115-132).
- **Buildings (APIShared):**
  - `BuildingStates` holds 1 to 12 small saved values per building. They change through tick-synchronous requests that are checked against the owner (BSTATE:3-7, 35-53).
  - `BuildingPanelSections` adds controls to a native building panel (`docs/BUILDING_PANELS.md:1-7`).
  - `BuildMenuAvailability` only allows or blocks existing build-menu entries. It does not add new ones (`docs/BUILD_MENU.md:1-5`).
- **Saves:** `VersionedSaveData` holds per-mod save records (`docs/API_CATALOG.md:284`).
- **Goods:** `GamePlayerManagerAPI.TryAddGood(player, good, amount)` adds goods through the game's own add-resources routine. It is an instant credit with no walking carrier. Location: Script Extender `API/GamePlayerManagerAPI.cs:2147-2162`.
- **Precedent:** the naval Fishing Wharf is a new building built on a tagged Hunter's Post, with native Hunter routines switched off only for tagged workers (WHARF:11-16, 55-70; `shcde-naval-mod/docs/FISHING_PROTOTYPE.md`). That repo is private (GitLab ensrick7/shcde-naval-mod, checked 2026-12-10), so the author must give xCara access or share the relevant files.

**6.2 The shop and its saved values [Specified by Claude].**

- **Placement:** build it as the Fishing Wharf does.
  - Add your own button on the Food page.
  - Queue the game's own creation of a Hunter's Post for the next simulation tick, which charges the native cost.
  - Tag that exact building in the same tick.
  - Check the cost actually charged afterwards: the wharf found a native path that built for free (WHARF:55-63).
- **One `BuildingStates` table** on the Hunter's Post type, registered at startup in the same order on every peer (BSTATE:22-33):

| Index | Name | Access | Max | Meaning |
|---|---|---|---|---|
| 0 | `butcher` | Simulation | 1 | 1 = this Hunter's Post is a Butcher's Shop. Set in the tick it is created. A new building starts at 0 (BSTATE:35-37) |
| 1 | `use-dairy-cattle` | OwnerRequest, `AllowSameTypeOwnerRequests = true` | 1 | the switch. Shift+click uses `RequestChangeForSameType` (BSTATE:44-48) |
| 2 | `status` | Simulation | 15 | reason code for the panel's source line |

- `RequestChangeForSameType` also writes the value onto the owner's ordinary Hunter's Posts. That is harmless, because all code reads `use-dairy-cattle` only where `butcher` = 1.
- **Panel:** a `BuildingPanelSections` control shown only when `butcher` = 1. It holds the checkbox and the source line.

**6.3 Choosing the animal: Path A, recommended [Specified by Claude].**

Register at startup, on every peer, before the first mission (HUNT:10-12, 42-47):

- **Cows:** the native `CHIMP_TYPE_COW`, with `WithOwnPlayerPrey()` and `WithCorpseRemovedWhenButchered()`. Do not use per-type `WithBaseMeat`: pasture pigs and sheep are cow-carrier units of the same type (Pasture section 6, "Carrier"), so meat per animal is set in a `HunterMeatYieldEvents` handler from the animal's kind: 6 for a pig or sheep, 12 for a real cow, plus the native bonus.
- **Pigs and sheep:** no separate registration while they use the cow carrier. Their kind comes from the pasture's saved per-animal record (Pasture section 6, "Identity, save and UI"). If the Pasture section later uses a different carrier type, register that type the same way.

Then add one target policy:

```text
policy(candidate):
  kind = pasture record of the candidate, else cow if CandidateType is CHIMP_TYPE_COW, else none
  shop = the workplace of candidate.HunterUnitId
  if shop is not a Butcher's Shop:
      refuse if kind is pig, sheep or cow          (ordinary Hunters never take livestock)
      otherwise no opinion                          (deer, goats: vanilla)
  else:
      refuse if kind is none                        (Butchers never hunt wild game)
      refuse if this Butcher still holds cargo      (rule 11)
      refuse if the animal is young, under the pasture floor, or from a non-full dairy farm (rule 7)
      if kind is cow:
          refuse unless use-dairy-cattle = 1 and the owner has no eligible pasture animal (rule 3)
      otherwise no opinion; the game's reservation, distance and sight tests then pick the nearest (HUNT:107-108)
```

- Policies run on the simulation thread for every candidate, so they must be fast and give the same answer on every peer (HUNT:111-113). Cache "owner has an eligible pasture animal" once per owner per tick.
- **Worker-to-shop link:** the native "registered workplace" field is unit `+0x394` (`shcde-naval-mod/docs/FISHING_PROTOTYPE.md`, native table). Read it only through a guarded, tested contract, or keep your own saved worker list as the wharf does (WHARF:64-68).
- Registered types other than deer and goat work only in mission modes that allow custom gameplay mods (HUNT:145-146).

**Gate to test FIRST (unverified).** HUNT:107 and `src/Wildlife/HunterRules.cs:6-7` say "Only candidates that are alive, no corpse and owned by no player reach policies". APIShared's owner gate sits at the search's own owner check (HUNT:188-192). It is not documented whether own-player animals then reach the policies.

- If they do not, Path A cannot keep ordinary Hunters off your pigs and cows, and cannot enforce the switch. Use Path B instead.
- Also unverified: whether killing a dairy cow this way keeps the dairy farm's herd count and cheese production consistent.

**6.4 Meat and Rawhide cargo.**

1. **Create the cargo.** `HunterMeatYieldEvents` fires when the worker takes the meat from his hut (HUNT:128). It gives `HunterUnitId` and `PreyType` but no carcass id (`src/Wildlife/HunterRules.cs:67-85`). So the shop mod issues its own carcass token at that event and creates the cargo: `HarvestCargo(token, finalMeat, rawhideFor(PreyType))`, ported from LP:117-151. This assumes one yield event per butchered animal; that is **[unverified]** and covered by test 5.
2. **Meat** travels on the native Hunter trip. On the Script Extender's Hunter meat drop-off event for that worker, call `ConfirmMeatDelivery`. The event is in `Detours/BulkUnitDetours.cs:606-626`; APIShared corrects two wrong unit ids in these events (HUNT:186-187). What a native Hunter does when every Granary is full is **[unverified]**: record it in test 7.
3. **Rawhide, first slice (placeholder).** At the same drop-off, call `TryAddGood(owner, 5, n)`, then `ConfirmRawhideDelivery`. If the add is refused, keep the cargo and retry later. The installed Rawhide plugin already uses this kind of instant bookkeeping (RAW:7).
4. **Rawhide, final.** Make it a visible trip. For tagged workers only, extend the Hunter routine with a walk to the nearest owned Stockpile, and pay the Rawhide on arrival. The Fishing Wharf shows how to switch the native Hunter routine off only for tagged workers (`FISHING_PROTOTYPE.md`: Hunter routine `0x12FC70`, "skip only for workers linked to the exact tagged dock"). Build this once and share it with the Hunter-Rawhide feature.

**6.5 Saves.**

- The tag, the switch and the status are saved by `BuildingStates`.
- Each worker's cargo goes in one `VersionedSaveData` record: token, prey type, Meat units, Rawhide units and the two "delivered" flags.
- APIShared already saves its butchered-animal record (HUNT:130-131).
- The prey list is not saved, so register again at every startup (HUNT:150).

**6.6 Tanner.**

- The Script Extender only reports Tanner events after they happen: hides stored, produced, dropped off (`EventAPI/UnitR3EventHooks.cs:210-218`; `Detours/BulkUnitDetours.cs:505-536`). Nothing can stop a Tanner from going for a cow, so rule 15 applies.
- The open Rawhide defect RAWHIDE-01 (`shcde-byzantine-mod/ISSUES.md`): one failed refill turns off all hide transfers for the rest of the session. Butcher hides would then stop reaching Tanners, so fix it before Butcher testing. It belongs to the Rawhide section.

**6.7 AI.** The policy in 6.3 applies to every owner's Hunters, so AI Hunters never shoot their own lord's livestock. AI lords do not get the Butcher's Shop button in the first release (rule 20).

**6.8 Multiplayer.**

- The prey list is part of the peer agreement, so peers with different lists cannot start (HUNT:147-149).
- Policies and meat handlers are not part of that agreement. Register them identically on every peer and keep them deterministic (HUNT:151-152).
- `BuildingStates` requests apply in the same tick on every peer (BSTATE:38-43).
- Opt in to host repair with `HunterMeatYieldEvents.TryEnableMultiplayerResync` (HUNT:136-141) and `BuildingStateTable.TryRegisterMultiplayerResync` (BSTATE:15-20).
- The cargo record would also need host repair. **[Unverified]** whether a released API covers arbitrary mod data.
- Turn multiplayer off in the first release, as the Fishing Wharf (WHARF:25) and Rawhide (RAW:7) do.

**6.9 Path B, only if the Path A gate fails.** Write a custom Butcher routine on the tagged shop, as the Fishing Wharf does:

1. Walk to the pasture.
2. Lead or kill the reserved animal.
3. Return and deliver.

The reservation and cargo go in mod save data. This needs more code tied to game code addresses, but it allows the "lead the animal to the shop" look.

**6.10 Co-installation.** `WithOwnPlayerPrey` is refused as `Unsupported` when an older ImprovedHunters already patches the same code (HUNT:42-47). In that case the shop must turn itself off with a visible reason, not half-work. Test together with Serpens66's SerpsMods.

### 7. Current state and the next three build steps

**Current state:**

- The design contract is a draft and not approved as a document (LE:3; `shcde-byzantine-mod/OWNERS.md` lists it as DRAFT, NEEDS AUTHOR RULING).
- The offline policy prototype (LP, plus `runtime/livestock/checks/`) prints "PASS 17 livestock policy assertions". It covers animal choice, Tanner source, yields and Hunter cargo. The game never loads it, and no code models a Butcher job.
- Not started: the shop, worker, button, panel and switch. No livestock plugin is installed apart from Rawhide 0.1.2, which does not enable Butchers (RAW:3).
- Meat per animal was undefined until this section.
- Pigs and sheep exist only as CC0 donor models. The game has no pig or sheep animal type.
- **Tracking:** the row S-LIVESTOCK is in `shcde-byzantine-mod/ISSUES.md` at HEAD (line 31) but missing from `PROJECT_WORK_ITEMS.json`. The next board render will drop it. Add a Butcher work item before handing over.

**Next three steps:**

1. **Gate test (no art, no shop).** Build a tiny plugin that registers cows with `WithOwnPlayerPrey`, `WithCorpseRemovedWhenButchered` and a `HunterMeatYieldEvents` handler that gives 12, plus a policy that only logs. Use it to find out:
   - whether own-player cows reach the policy;
   - whether there is one meat-yield event per cow;
   - what happens to the dairy farm's herd and cheese after a cow is killed.

   The result decides Path A or Path B.
2. **First playable shop, cows only.**
   - Food-page button and tagged Hunter's Post, with the `BuildingStates` table.
   - Panel with the switch and the source line.
   - The full policy and the saved cargo.
   - Rawhide paid at the Meat drop-off as the placeholder.
   - Native Hunter pictures as placeholders, and log lines for every step.

   Cows come first because they exist natively and the switch is part of the design.
3. **Visible Rawhide trip, then pasture animals.**
   - Extend the tagged worker's routine with the Granary-to-Stockpile walk, shared with Hunter Rawhide.
   - Plug in pig and sheep types when the Pasture section delivers them.
   - Then swap in xCara's static art and the worker frames (v1: native Hunter frames plus the hide composite; later a full 3D Butcher by xCara).

**Author rulings still wanted.** The defaults above apply until the author answers.

- Kill in the pasture or lead the animal home? Is a bow-shot kill acceptable as a test placeholder?
- Do you approve Meat 6/6/12 and Rawhide 2/2/6?
- One switch per shop with Shift for all, or one setting per player?
- May the Butcher take cows only from full dairy farms?
- Can every lord build the shop, and which pasture does a Byzantine lord get?
- Is shared Meat fine, given that an Arab lord can still buy pork through trade?
- Who renders the animated worker and the animals (default: xCara, open decision 33)?
- Is it acceptable to ship before Tanners can wait for Rawhide?
- Which repos may xCara read? The livestock prototype is in the private Byzantine repo, and the naval repo is private too.

### 8. Acceptance tests

Log one line per event with a fixed prefix, for example `Butcher: event=... shop=<id>/<globalId> owner=<p> worker=<id> prey=<type> token=<n> meat=<base>/<final> hides=<n>`. Then check the following:

1. **Startup:** the log shows the cow (later pig and sheep) registrations as `Admitted` and the policy registered. With an old ImprovedHunters installed it shows `Unsupported` with a reason, and the shop button is disabled. The game starts normally.
2. **Placement:** the Food page shows the Butcher's Shop. Placing it charges exactly the Hunter's Post cost and logs `event=tag`. Ordinary Hunter's Posts still hunt deer normally.
3. **Switch off:**
   - With no pasture animals and the switch off, the Butcher waits.
   - The panel reads "Waiting: no eligible animals (Use dairy cattle is off)".
   - Over 10 game minutes beside a full dairy farm, no cow dies.
4. **Switch on:** the Butcher takes one cow from a full farm, never from a farm below a full herd, and never the last cow. The Granary's Meat rises by the logged final amount (base 12). The Stockpile's hides rise by exactly 6, once.
5. **Once per carcass:** after 10 cows, the counts of `event=kill`, `event=yield`, `event=meat-delivered` and `event=hides-delivered` are all 10, and the total hides added equal 60.
6. **Ordinary Hunters:** over 20 game minutes, with Hunter's Posts (human and AI) beside dairy farms and pastures, there are zero own-livestock kills, and policy refusals are logged for them.
7. **Full storage:**
   - Fill the Stockpile. The Butcher keeps his cargo, takes no new animal, and the panel shows "Waiting: Stockpile full".
   - Empty some space. He delivers, and the totals add up.
   - Repeat with a full Granary and record what the native Meat trip does.
8. **Save and load:** save and reload (a) before the kill, (b) after the kill but before the Granary, and (c) after the Granary but before the Stockpile. Meat and hides are each paid exactly once in every case.
9. **Interruptions:** kill the worker while he carries hides, then demolish a shop with pending cargo. No hides appear later, and no stock goes negative.
10. **Shift switch:** Shift+click changes every Butcher's Shop of that owner and none of another player's.
11. **Leather:** with Rawhide 0.1.2 installed, Tanners turn one cow's 6 Butcher hides into 6 suits in a single-player mission with no fear factor, and about 9 in a skirmish (the native yield bonus, Rawhide section 4). Leather Armour appears in the Armoury.
12. **Pace run** (section 4): measure J. One shop on one pasture is busy about J / G of the time (about 80% at the assumed J) and the herd never drops below the floor. Two shops on the same pasture are each idle about 60%. One shop for two pastures is busy all the time, and both herds stay above the floor.
13. **Dairy farm health:** after a cow is butchered, the farm keeps producing cheese and regrows its herd. Record the native full-herd size here.
14. **Install hygiene:** if built inside the Byzantine repo, run AbiCheck after every install and attach the receipt.
15. **Mod removed:** save with a shop holding cargo, load without the mod, save again, then load with the mod. No crash and no negative stock; the cargo is gone exactly once; record whether the shop is still a Butcher's Shop (rule 23).
16. **Restricted mission:** in a mission mode that refuses custom prey (rule 24), the button is hidden or disabled with its reason, existing shops idle with the panel line, and no livestock dies.
17. **Rawhide trip failure:** block the path to every Stockpile. At most 3 are tried, a 60-second stall counts as a failure, the Butcher keeps his cargo and takes no new animal, and he delivers once a path opens.

## Pig and sheep pastures (culture livestock)

Sources are repo-relative and named as `repo: path`. "Codex thread 01a12c50" is the author's 2026-10-11 "SHCDE - Butcher" chat. Its session log is outside the repositories, so those quotes are cited by UTC time.

### 1. What it is and why it matters

A pasture is a farm building on the same fertile farm grass as the Dairy Farm. It raises live animals and does not make a stored good. A lord of Crusader (European) culture raises pigs and an Arab lord raises sheep. The animals feed two workers. The Butcher turns one animal into Meat for the Granary plus Rawhide for the Stockpile. The Tanner turns Rawhide into Leather Armour, and when the player has no Butcher at all, the Tanner slaughters a pasture animal directly. This gives food and leather a second renewable source, and it has to compete with cows and apples for the same farmland. It also adds a real management choice. A pasture refills at a fixed pace, so a player who builds too many Butchers empties the herd and the Meat stops. A player who matches Butchers to pastures gets steady Meat plus twice the leather per animal that a Tanner gets by slaughtering it. Crusader and Arab castles look different, but neither gets a stronger economy, because pigs and sheep use identical numbers.

### 2. Production chain

| Step | Building | Worker | Input | Output | Stored where | Consumed by |
|---|---|---|---|---|---|---|
| Raise | Pasture ("Pig Farm" or "Sheep Pasture") | 1 herder | Nothing. It needs farm grass and a worker. | Live animals standing in the pasture. No good is stored. | In the pasture, as units | Butcher, or a Tanner when the owner has no Butcher |
| Butcher | Butcher (see the Butcher section) | Butcher | 1 eligible mature pasture animal. A dairy cow only when no pasture animal is eligible and "Use dairy cattle" is on. | Meat + Rawhide | Meat: Granary. Rawhide: Stockpile | Meat: rations. Rawhide: Tanner |
| Tan | Tanner (native) | Tanner | With a Butcher: Stockpile Rawhide only. Without one: stored Rawhide, then a pasture animal, then a dairy cow. | Leather Armour (native) | Armoury | Troops that need leather armour |

These are outside the pasture: Hunters (a separate Rawhide source that never touches pastures) and the Dairy Farm, which keeps making cheese and cows as it does now.

### 3. Rules

1. [Author decision] A Crusader-culture lord's pasture raises pigs. An Arab lord's pasture raises sheep. Sources: `shcde-byzantine-mod: docs/design/LIVESTOCK_ECONOMY.md` lines 10-11, and Codex thread 01a12c50, 20:41 UTC ("pigs for crusaders") and 20:57 UTC ("Great, sheep it is").
2. [Author decision] Pigs and sheep are new animal sets. The in-game goats are not a substitute, either as a look or as a stand-in. Sources: LIVESTOCK_ECONOMY.md lines 10-11, and thread 20:44 UTC ("we can't use the goats in-game"). xCara's released Sheepfold herd uses vanilla goats (CrynCara/CrusaderDE `xCara_SheepAndCloth/src/Schaeferei.cs` lines 1-2), which conflicts with this rule; see "xCara's existing chains and how this spec fits them", item 1.
3. [Author decision] A pasture takes roughly the same space as the Dairy Farm (thread 20:57 UTC: "We'll make a pasture that takes roughly the same space as the dairy farm. As Crusaders it'll be a pig farm."). This is not yet written in LIVESTOCK_ECONOMY.md. Add it there before building.
4. [Author decision] Butchers and direct-slaughter Tanners take an eligible pasture animal before any dairy cow. When none is eligible, the Tanner may take a cow by default. The Butcher may take one only if the owner turns on **Use dairy cattle**. That setting is saved and shown beside the Butcher's current source. Sources: LIVESTOCK_ECONOMY.md lines 13-17, and thread 22:44 UTC.
5. [Author decision] While the owner has a Butcher, the Tanner takes only Stockpile Rawhide and otherwise waits (thread 22:44 UTC: "When the butcher is around, the tanner waits for rawhide"). [Specified by Claude, adopting the Codex write-up, LIVESTOCK_ECONOMY.md lines 18-22] The Butcher must be completed, a paused Butcher still counts, and without a Butcher the Tanner uses stored Rawhide first, then a pasture animal, then a dairy cow (the last two, in that order, are the author's, rule 4). These adopted points need the author's ruling (open decision 38).
6. [Author decision] Butchers must not burn through the herd. Meat is paced by Butcher work and herd regrowth, not by a free periodic spawn. Sources: LIVESTOCK_ECONOMY.md lines 25-26, and thread 21:46 UTC ("we have to be careful not to make them burn through it too quickly").
7. [Author decision] Pigs and sheep are expected to become the main source of meat and leather. Dairy is a risky meat source (thread 21:46 UTC). The balance targets in section 4 exist to deliver this.
8. [Author decision] One animal gives Meat and Rawhide, and the herd paces the Butcher (thread 21:46 UTC). [Specified by Claude, adopting the Codex write-up, LIVESTOCK_ECONOMY.md lines 23-26 and production rules 1-3, lines 59-68] An animal is reserved once before work. Its job then finishes or cancels exactly once. Meat and Rawhide come from one award, never from separate callbacks that could be replayed.
9. [Specified by Claude] There is one building type with two kinds. The kind is chosen once, when the pasture is placed, from the owner's lord culture: European gives Pig, Non-European gives Sheep. It is saved with the pasture and never changes later, even if the lord changes or the building changes owner. Reason: swapping a living herd's look in the middle of a game would confuse players and complicate saves. The author's rule ties the animal to the culture, not to later events.
10. [Specified by Claude] A Byzantine-controlled pasture raises **pigs by default**. This is a setting ("Byzantine pasture animal: Pig or Sheep"). The same setting decides when the culture is still Unknown at placement time. Whether the owner is Byzantine comes from the one shared lord query, `TryIsByzantineLord` ("Later production mod", section 6.1). While that query cannot answer, the owner is treated as non-Byzantine: the culture rule applies, and the setting decides only if the culture is also Unknown. Reason: Sol proposed "Crusader and Byzantine lords: pig pen" on 2026-10-11 at 20:42 UTC and the author did not object. LIVESTOCK_ECONOMY.md lines 11-12 leave it open as a presentation decision. The author still needs to rule on it.
11. [Specified by Claude] Pigs and sheep use **identical numbers** for capacity, growth, maturity, Meat and Rawhide. Reason: culture picks the animal, the player does not, so any difference would make one culture's economy stronger. Separate settings exist for later tuning but default to equal values. The draft contract already gives both the same candidate yields (LIVESTOCK_ECONOMY.md lines 45-46).
12. [Specified by Claude] Placement uses the Dairy Farm's farm-grass rule for both kinds, with no limit on how many a player may build. The cost is the native Dairy Farm's cost, read from the game at runtime so that other mods' cost changes still apply. Reason: the author put pastures in the same land contest as cows and apples (thread 21:46 and 22:08 UTC), and the farm-grass rule is native already (`shcde-naval-mod: docs/BUILDINGS_FEASIBILITY.md` line 56). Sheep do not get poorer ground, so the two cultures stay even.
13. [Specified by Claude] The display names are "Pig Farm" (the author's term, 20:57 UTC) and "Sheep Pasture". A player sees only their own culture's button, in the farm build menu next to the Dairy Farm. The Dairy Farm stays available and unchanged.
14. [Specified by Claude] One worker (the herder). The herd grows only while the pasture is staffed. Reason: in Stronghold Crusader a building without its worker produces nothing, and the peasant is the pasture's population cost, as for every farm. The herder delivers no goods.
15. [Specified by Claude] No byproduct: no milk, cheese or wool. If the native carrier would make cheese, it is switched off for pastures (see section 6). Reason: nothing in the author's words asks for one, and a byproduct would compete with the Dairy Farm's cheese. Exception: where xCara's Sheep & Cloth is installed, their Weaver shears the sheep herd for wool ("xCara's existing chains and how this spec fits them", item 1); the pasture itself still makes no good.
16. [Specified by Claude] Herd cycle. While a pasture's herd (young + adult + reserved) is below capacity, one young animal appears every growth interval. It becomes mature after the maturity time. It leaves only when a Butcher or Tanner finishes a job on it, or when it dies.
17. [Specified by Claude] An animal is **eligible** only if all of these are true: it has the same owner as the worker; it is mature; it belongs to a completed pasture of that owner; it is not reserved; and taking it still leaves at least **F** mature animals in that pasture (F defaults to 1). Reason: this is how the author's "don't burn through" request is enforced. F = 1 keeps every pasture alive and able to regrow even if native breeding needs an adult.
18. [Specified by Claude] Choosing between pastures. Take from the pasture with the **most eligible animals** first. Break ties with the pasture nearest the worker's building, then the oldest animal, then the lowest unit ID. Reason: at 21:46 UTC the author wanted the Butcher to "select the source of meat based on abundance". The order is fixed so it plays out the same on every machine. This changes the current prototype, which only picks the oldest animal (`shcde-byzantine-mod: runtime/livestock/LivestockPolicy.cs` lines 77-91).
19. [Specified by Claude] A reserved animal stays in its pasture and counts toward capacity until the worker collects it. If the job is cancelled (worker death, path failure, demolition), the reservation is released exactly once and the animal becomes eligible again.
20. [Specified by Claude] Pig, sheep, cow and hunted meat all go into the existing native **Meat** food. There is no separate Pork good. Reasons: the native goods arrays are fixed (`runtime/economy/ADDING_GOODS.md`; LIVESTOCK_ECONOMY.md lines 99-101), and the later food plan already counts all meat as one category (line 119). Sol's question about a Pork good for Arab lords is still for the author to rule on.
21. [Specified by Claude] No ordinary Hunter, own or enemy, ever hunts pasture animals, and they are never used as siege ammunition. The carrier type is registered with APIShared `HuntablePrey` (with `WithOwnPlayerPrey`) only so that the Butcher can take it, and the Butcher's target policy refuses every Hunter except a tagged Butcher (Butcher section 6.3). Vanilla Hunters hunt only deer and goats (`SHCDE-APIShared: docs/HUNTING.md` line 3). If native catapult "cow" shots take live cows from farms, tagged pastures are excluded. xCara's Sheepfold differs (own Hunters may take animals above its breeding stock of 6); see "xCara's existing chains and how this spec fits them", item 1.
22. [Specified by Claude] Demolition or destruction removes the pasture's unreserved animals with it, with no Meat or Rawhide refund, the same as any Stronghold building that loses its contents. Reserved animals first finish or cancel their job under rule 19, then are removed. On an owner change the herd and its kind go with the building. No marked animal may survive as a stray.
23. [Specified by Claude] If enemy troops kill pasture animals (only if native cows can be attacked, which is [unverified]), the dead animal yields nothing and frees space in the herd.
24. [Specified by Claude] First release: single-player and the map editor only. The pasture button is hidden in multiplayer lobbies, as the Rawhide plugin excludes multiplayer (`runtime/livestock/rawhide/README.md` line 7). Every decision is still made on the simulation tick and in a fixed order, so multiplayer can be added later without a redesign.
25. [Specified by Claude] AI lords do not build pastures in the first release. They keep using Dairy Farms. AI pastures arrive together with AI Butchers (LIVESTOCK_ECONOMY.md work item 7, lines 105-106). Reason: without a Butcher, an AI Tanner that follows rule 5 would take a pig worth 1 leather before a cow worth 3, which would weaken the AI's leather supply.
26. [Specified by Claude] **Mod removed, or a save re-saved without it.** A pasture is a tagged Dairy Farm placement with cow-carrier animals, so without the mod it is a plain Dairy Farm and its animals are ordinary cows, drawn as cows; it may then make cheese. When the mod is loaded again, a pasture whose `BuildingStates` mark and herd records survived is restored, and records whose units are gone are dropped (section 6). Whether a save written without the mod keeps the mark is [unverified] (test 17).

### 4. Numbers

None of these numbers is approved balance. Each is tagged with where it comes from and the test that should confirm it.

| Value | Number | Tag and source | Test that confirms it |
|---|---|---|---|
| Footprint | Same as the Dairy Farm. Script Extender building scale 10, the same as the apple orchard (`shcde-script-extender: src/SHCDESE.BepInEx/API/BuildingScales.cs` lines 277-278). Probably 10x10 tiles [unverified in game]. | Author decision (size), measured from source (scale) | Place both side by side and log both footprints |
| Building cost | Native Dairy Farm cost, read at runtime | Claude | Log both deductions in one test game |
| Workers | 1 herder | Claude. One worker matches the Dairy Farm's single cattle farmer, type `CHIMP_TYPE_FARMER_CATTLE` 14 (`shcde-landscape-themes: docs/research/animal_native_logic_r1/BINDINGS.json` line 25). The Dairy Farm's worker count is [unverified] in the repositories. | Phase 0 audit |
| Herd capacity | 2 x the native Dairy Farm's measured cow cap, at most 8 per pasture. Placeholder until Phase 0 measures it: 6. | Claude. Pigs and sheep are smaller animals on the same land and each is worth a third of a cow's hide. The cap of 8 limits unit count. | Balance target A below, plus the performance test in section 8 |
| Growth interval | The native Dairy Farm's measured interval between new cows, divided by 3. Placeholder: 30 game seconds at normal speed, converted to simulation ticks once the tick rate is measured. | Claude. Reason: 3 pasture animals x 2 Rawhide = 6, the same as one cow through a Butcher (LIVESTOCK_ECONOMY.md line 44). A pasture then matches a Dairy Farm on hides per area of land without costing any cheese, and its extra Meat puts it ahead, as the author expects (rule 7). | Target A |
| Maturity time | 2 x the growth interval (placeholder: 60 s) | Claude. A short young period means overbuilt Butchers actually go idle, which is the author's "burn through" concern, while an emptied pasture still recovers within a few minutes. | Target C |
| Breeding floor F | 1 mature animal per pasture | Claude (rule 17) | Acceptance test 6 |
| Rawhide per animal through the Butcher | 2 | Draft contract candidate (LIVESTOCK_ECONOMY.md lines 45-46). The twofold Butcher advantage itself is an author decision (lines 31-34). | Rawhide section's yield runs |
| Leather per animal, Tanner slaughtering directly | 1 | Draft contract candidate (lines 45-46) | Acceptance test 9 |
| Cow, for comparison | 3 leather direct, 6 Rawhide through a Butcher | The 3 is a manual anchor (the official Crusader manual, recorded in LIVESTOCK_ECONOMY.md lines 38-40). Native Tanners add three good-5 hides per cow, from the native audit of the DLL (`runtime/livestock/rawhide/README.md` line 5). The 6 is the author's doubling (thread 22:44 UTC) | Static audit; confirm in the Butcher section's cow run |
| Meat per animal through the Butcher | 6 | Claude starting value, equal to the vanilla Hunter's base of 6 Meat per animal (`SHCDE-APIShared: docs/HUNTING.md`, "Meat per animal", line 117). The Butcher section owns this number. It is repeated here because pasture balance depends on it. | Target A |
| Butchers per pasture | 1 Butcher per pasture is the design ratio: busy about 80% of the time at the assumed job time J = 0.8 x the growth interval G, herd near the floor F. 2 Butchers on one pasture are each idle about 60%; 1 Butcher for 2 pastures is busy all the time and the herds stay up | Claude design target (Butcher section 4, J row) | Target B |
| Market prices | Live animals cannot be traded. Meat and Leather Armour keep their native prices. No new price is added. | Claude | Not applicable |

**Balance targets** (Claude). Measure them with the matched-map method in LIVESTOCK_ECONOMY.md lines 110-120.
- **A. Pastures are the main source.** On the same farm-grass area and over 20 minutes, one staffed pasture plus one Butcher must produce at least as much Meat plus Rawhide, valued at the game's own sell prices, as one Dairy Farm whose cows go to a Butcher with its cheese counted. Pasture Meat per fertile tile must be at least the Dairy Farm's cheese per fertile tile. Acceptable range: 1.0x to 1.5x the Dairy Farm. Tune growth first, then capacity, and leave the per-animal yields alone.
- **B. No burn-through at the design ratio.** With 1 pasture and 1 Butcher, the Butcher waits for animals no more than 40% of the time, and the pasture's herd never drops below F.
- **C. Recovery.** A pasture that has been taken down to F returns to capacity within about (capacity minus F) growth intervals plus one maturity time.

### 5. Art and animation needed

**Exists [Current build].** Unmodified CC0 Quaternius Farm Animal Pack Pig and Sheep `.blend` files, with Idle, Walk, WalkSlow, Run, Jump and Death clips (Pig 283 vertices, Sheep 307), and three Workbench inspection renders each. There are also headless inventory and preview scripts. Evidence: `shcde-byzantine-mod: art/livestock/README.md` lines 3-14, `art/livestock/source_inventory.json`, `art/livestock/sources/quaternius_farm_animals/`. The README calls these "animation/shape donors or first placeholders, not approved game art" (lines 16-22). They have no grazing clip and no young animals.

**Missing:**
1. The author's 3D verdict on the faceted low-poly look. Any refinement goes on derived copies and the originals stay untouched (README lines 16-21). **3D route.**
2. Sprite banks for every state the chosen carrier uses: eight facings, plus shadows and death or corpse frames, at the native animal scale. The landscape boars on the hyena carrier are a precedent, at 80 pixels per unit with 944 frames in eight directions (`shcde-landscape-themes: runtime/releases/animals_r6/README.md` lines 12 and 34-35, PROPOSED, not installed). Frame counts come from the cow carrier's native state chart, which has not been made yet (LIVESTOCK_ECONOMY.md work item 2, lines 91-93). **3D route.**
3. A grazing or eating clip, only if the native cow has that state. **3D route.**
4. [Specified by Claude] Young animals use the adult sprites in version 1, and the pasture panel shows the young count. Piglet and lamb banks come later, and only if the carrier has a young state [unverified] or the author asks for them.
5. Pasture building tiles, built and under construction, for each kind. [Specified by Claude] The Pig Farm is a low wooden pen with a mud wallow, a trough and a small shelter. The Sheep Pasture is a wattle-hurdle fold with a hay rack and a shepherd's hut. Both fill the Dairy Farm footprint. Version 1 may keep the Dairy Farm's construction stages. Size: the Dairy Farm footprint (rule 3). The skill lists no Dairy Farm template (`references/formats.md` lines 38-42 cover the Woodcutter, Hunter, Inn, Brewery and Tanner), so first extract and measure the Dairy Farm's tile file, frame and tile count, at 64 x 32 px per tile (line 29), lit from the upper right (line 90). **2D, shc-nanobanana-assets.**
6. Two build-menu buttons (Pig Farm, Sheep Pasture) and two panel icons (pig, sheep). Buttons come from a native template (sources about 121 to 157 px wide, shown 58 px high in a slot of about 70 px; `references/formats.md` lines 77-78 and 82-86); icons are 100 x 100 px with the object 60 to 80 px, plus a hover copy (line 76). **2D, shc-nanobanana-assets.**
7. The herder uses the native cattle-farmer look in version 1. A swineherd or shepherd look is optional later work on the 3D route.
8. Credits: neither the Sheep nor the pig used as a pasture mesh has a row in `shcde-byzantine-mod: CREDITS.md` or `tools/release/third_party_models.json`. Only the landscape pig *animation* donor is registered (CREDITS.md lines 397-403, `third_party_models.json` line 4). Add both rows before any release.

**Who can make what.** The animals walk and die on screen, so they are animated units and stay on the 3D-to-sprite pipeline (`shcde-byzantine-mod: art/2D_ASSETS.md` lines 3-6). xCara already renders full units in Blender in 8 directions with team-colour masks and shadows (their Dervish skin, CrynCara/CrusaderDE `xCara_DervishSkinDE/README.md` lines 5-8 and 26-33), so [Specified by Claude] the pig and sheep sprite banks are theirs by default, after the author's 3D verdict on the donors (open decisions 33 and 34). The public `llm-art-pipeline` (docs/PROCESS.md, ANIMATION.md, SPRITES.md) documents the matching scale, facings and masks. One correction to earlier notes: `llm-art-pipeline: docs/ANIMATION.md` line 607 lists a *different* Quaternius pack (Ultimate Animated Animal Pack) as a shippable CC0 source. The pasture donors come from the Farm Animal Pack, which is also CC0 (`art/livestock/README.md` lines 3-6). xCara can make the building tiles, buttons and icons with shc-nanobanana-assets. The skill paints on magenta and packs an atlas for `Override/Atlas` or for a plugin (`art/2D_ASSETS.md` lines 13-18).

**Carry.** A pasture carries nothing, and the herder delivers nothing. Unlike the Armourer's lamellar, **pastures need no 3D carry art.** Carrying happens at the Butcher. A cross-reference for the Butcher section: the native Hunter has an "other prey" carcass-carry sprite band (1672-1799, 16 frames x 8 facings) that native code picks for any non-deer prey (`shcde-landscape-themes: docs/research/animal_native_logic_r2/README.md` lines 62-70). If the Butcher's worker is drawn on the Hunter carrier, that band can stand in for a pig or sheep carcass with no new 3D work [untested].

### 6. Technical approach

**Phase 0: native audit [Specified by Claude].** Work offline first, then in silent logged runs (`shcde-byzantine-mod: AGENTS.md` rule 6 and CONVENTIONS.md section 10). This answers LIVESTOCK_ECONOMY.md work item 1 (lines 85-90) for livestock. Questions to answer:
1. Does a Dairy Farm herd regrow from zero, or only breed from adults? What are its cap and its interval between new cows? Do new cows have a young or maturity state?
2. Does growth need the cattle farmer?
3. How is a cow linked to its farm? Is there an owner or farm field reachable by a named Script Extender member (AGENTS.md rule 4 forbids unnamed `N0000...` fields)?
4. Can cheese be switched off for one building without stopping growth?
5. How does a native Tanner choose its cow, and is there a safe point to reorder or refuse that choice? Does `OnTannerStoreCowHides` identify the cow?
6. Do cows save and load with their farm? What happens to cows when a farm is demolished?
7. Does the catapult cow shot (`GM_BODY_MISSILE_COW` 135) use up live cows?
8. Can troops attack cows?
The audit also produces the cow carrier's state chart that the art needs.

**Carrier [Specified by Claude].** If Phase 0 allows, a pasture is a *tagged Dairy Farm placement* (`MAPPER_CATTLEFARM` 73), and its animals are cow-carrier units (`CHIMP_TYPE_COW` 51) marked Pig or Sheep. Both IDs are in `shcde-landscape-themes: docs/research/animal_native_logic_r1/BINDINGS.json`. Reasons: this gives the author's footprint exactly, and native placement, ownership, growth and pathing already exist. Vanilla Hunters ignore cows, while goats are wild prey. Placement follows the Garrison pattern: our own button arms placement of the carrier, and the committed placement is tagged as ours. Placement rules may only *add* blocks, through `OnPlacementValidation` (`shcde-naval-mod: docs/BUILDINGS_FEASIBILITY.md` lines 42 and 73-92). APIShared BuildMenuAvailability cannot create a new button (`SHCDE-APIShared: docs/BUILD_MENU.md` lines 1-5), so the button is ours. Farm grass is already a native rule, so no extra block is needed.

- *Faster growth than native:* if the native growth rate cannot be changed, the mod adds extra marked animals to the pasture with `CreateUnitWorld(owner, colour, x, y, height, CHIMP_TYPE_COW)` (`shcde-script-extender: API/GameUnitManagerAPI.cs` line 594), up to the pasture's capacity, on its own saved timer.
- *Fallback carrier:* if the Dairy Farm fails the audit, use another tagged farm carrier and a herd that the mod spawns, keeps inside the pasture and times itself. Do not use APIShared Herds goats: they are wild (owner 0), they flee, and they "grow, wander and flee by Vanilla's rules" (`SHCDE-APIShared: docs/HERDS.md`, "Spawn herds").

**Cheese off.** Try these in order: (a) a per-building switch found in Phase 0; (b) cancel the pickup at `OnCattleFarmerPickUpCheese` [unverified whether it can be cancelled]; (c) take the delivered cheese back out at `OnCattleFarmerDropOffCheese` and log it, accepting a visible cheese trip in version 1 (`shcde-script-extender: EventAPI/UnitR3EventHooks.cs` lines 106-111).

**Tanner gate.** Rules 4 and 5 must hold before pastures ship. The preferred route is the native reorder or refusal point from audit question 5. If there is none, the fallback is the ByzantineRawhide method: the mod feeds the Tanner's hide slot from a pasture animal (removing the animal and supplying 1 hide) before the native cow trip starts (`runtime/livestock/rawhide/README.md` line 7) [unverified that this pre-empts the cow trip]. If a native Tanner still takes a marked animal as a cow, correct the award at `OnTannerStoreCowHides`, leaving 1 hide instead of 3, and log it.

**Identity, save and UI.**
- The pasture's kind and owner at placement are stored in APIShared **BuildingStates**. These are saved per-building values whose owner changes are synchronized (`SHCDE-APIShared: docs/BUILDING_STATE.md` lines 1-7).
- Each animal has a record in one **VersionedSaveData** record (`docs/SAVE_DATA.md` lines 1-7). Records are keyed by GlobalId plus carrier type, following the LandscapeAnimals record (`shcde-landscape-themes: runtime/releases/animals_r6/src/AnimalRuntime.cs` lines 76-81). Each holds the kind, pasture, birth tick, maturity and reservation. Newborns are caught with `OnUnitCreate`. Records whose units are gone are dropped after load.
- UnitIdentities was built for troops and checks "Vanilla combat liveness" (`SHCDE-APIShared: docs/UNIT_IDENTITIES.md` lines 1-8 and 22-26 on develop), so it is [untested] for animals and not required.
- A **BuildingPanelSections** panel shows the kind, adults, young, eligible, reserved and the floor F (`docs/BUILDING_PANELS.md` lines 1-7).

**Drawing.** Use APIShared PaintEvents: `BodySprite` on body file 63 (`GM_BODY_COW`) for *marked* units only, and `TileGraphic` for tagged pasture tiles only (`SHCDE-APIShared: docs/PAINT.md` lines 40-48, develop). A global `Override/Atlas` swap is not acceptable, because it would also redraw every real Dairy Farm and cow.

**Culture.** Read it from APIShared `LordCulture`. The Crusader, Scribe, CrusaderFemale and Bessy skins are European. Arabic, Bedouin, ArabicFemale and BedouinFemale are Non-European (`src/Presentation/LordVariants/LordIdentityReader.cs` lines 109-127, develop). The culture stays Unknown until the lord has spawned (`docs/LORD_GRAPHIC_VARIANTS.md` line 192), and rule 10 covers that case. There is no verified way yet to detect a Byzantine player [unverified]. Use the one shared lord query, `TryIsByzantineLord`, once it exists ("Later production mod", section 6.1), and treat the owner as non-Byzantine until it answers (rule 10).

**APIShared version.** PaintEvents, LordCulture and UnitIdentities exist only on develop (0.87.0). The game has 0.84.0 installed (checked 2026-12-10 in `APIShared_Serp/info.json`). Before the visual step, an APIShared release that contains them must be installed through `shcde-byzantine-mod: tools/dependencies/update_apishared.py`, never by hand.

**Policy code.** Extend `runtime/livestock/LivestockPolicy.cs`. Add the pasture identity, abundance-then-nearest-then-oldest ordering (rule 18), the floor F and maturity. Fill `Mature` and `BreedingReserve` (lines 10-19) from the saved herd records, and keep the offline check binary (`runtime/livestock/checks/Program.cs`) as the regression gate.

**AI and multiplayer.** No AI pastures in version 1 (rule 25). The Byzantine AI economy covers only dairy (`runtime/ai/alexios/CASTLE.md` line 39). Multiplayer is off in version 1 (rule 24). BuildingStates already syncs owner changes through a tick-synchronous Chore (BUILDING_STATE.md lines 3-6), which supports a later multiplayer step.

**Compatibility.** Check coexistence with Serpens66's ImprovedHunters. It owns a Tanner route and can change the Tanner's cow yield (`SHCDE-APIShared: docs/WEAPON_PRODUCTION.md` lines 72-73, `docs/WORKER_PRODUCTION_BONUS.md` lines 237-244).

**Evidence and installs.** Every log line follows the BZSTAT rule (`shcde-byzantine-mod: AGENTS.md` rule 9): placement, kind, birth, maturity, reservation, finish or cancel, removal, and periodic counters. Installs follow CONVENTIONS.md section 4, with an AbiCheck after every write.

### 7. Current state and the next three build steps

**Current state [Current build]:**
- **Design contract:** drafted by Sol on 2026-10-11, NEEDS AUTHOR RULING. It states "No game integration or author QA is claimed" (LIVESTOCK_ECONOMY.md line 3; `OWNERS.md` line 68).
- **Policy prototype:** offline only. It reran on 2026-12-10 with "PASS 17 livestock policy assertions". It has no herd, growth, pasture identity, distance or abundance (`runtime/livestock/README.md` lines 3-9).
- **Pig and Sheep donors:** staged and unmodified, with no 3D verdict (`art/livestock/README.md`).
- **Pasture building, herd rule, native livestock audit, save, panel and AI:** not started. There is no code and no art (LIVESTOCK_ECONOMY.md work items 1, 3 and 7).
- **ByzantineRawhide 0.1.2:** installed, author QA pending. It covers cow hides only and "does not enable pigs, sheep, Butchers or Hunter rawhide" (`runtime/livestock/rawhide/README.md` line 3).
- **Tracking:** the S-LIVESTOCK row is in HEAD `ISSUES.md` line 31 but not in `PROJECT_WORK_ITEMS.json`, so the next `--render` deletes it (`shcde-framework-plan: handoffs/BYZANTINE.md` line 427). There is no GitHub issue. Ownership is split between Sol (OWNERS.md line 68), Codex's "new animals" scope (OWNERS.md lines 11-22) and the planned handoff to xCara, and none of these is recorded as final.

**Before step 1 (housekeeping):**
- Write the Dairy Farm footprint decision and the author's own pasture words into LIVESTOCK_ECONOMY.md.
- Add S-LIVESTOCK to PROJECT_WORK_ITEMS.json and open one GitHub issue.
- Record the owner in OWNERS.md.

**Next three build steps:**
1. **Phase 0 native audit** (section 6 questions 1-8). Output: the measured Dairy Farm numbers that replace the placeholders, the cow carrier's state chart, and a go or no-go on the Dairy Farm carrier and on the Tanner gate.
2. **Policy plus greybox pasture.** Extend LivestockPolicy.cs and its checks with pasture identity, abundance order, F and maturity. Then build a logged greybox: a tagged Dairy Farm placement with the kind saved, marked animals, cheese off, the panel counts, and save/load. Animals are still drawn as cows. This proves the mechanics before any art and is tested silently with BZSTAT lines.
3. **Art and visuals.** Get the author's 3D verdict on the donors and render sprite banks from the state chart (3D route; xCara by default). xCara makes the pasture tiles, buttons and icons with shc-nanobanana-assets. Install an APIShared release with PaintEvents and LordCulture through the gated updater, then switch on drawing for marked units and tagged tiles. Add the CREDITS and third-party rows.

### 8. Acceptance tests

1. **Placement.** The Pig Farm or Sheep Pasture button places only on farm grass, with a footprint identical to a Dairy Farm placed beside it. The gold and wood deducted equal the Dairy Farm's cost. A BZSTAT placement line names the kind, owner and building slot.
2. **Culture.** A Crusader-skin lord gets Pig and an Arabic-skin lord gets Sheep. A Byzantine owner, or a culture that is Unknown at placement, gets the setting's value (default Pig). After save and reload, every pasture keeps its kind.
3. **Staffing.** An unstaffed pasture gains no animals in 5 minutes. A staffed one fills to capacity at the configured growth interval and maturity, within one simulation tick of the logged schedule.
4. **No cheese.** In a game with only pastures and no Dairy Farm, Granary cheese stays at 0 for 10 minutes, and any cheese-correction line is logged.
5. **Visuals (author verdict).** Marked animals show pig or sheep sprites. Vanilla Dairy Farm cows and Dairy Farm tiles in the same game still look native.
6. **Eligibility.** A Butcher never takes a young animal, another player's animal, a reserved animal, or the last F mature animals of a pasture. The log's counters show zero violations over a 20-minute run.
7. **Abundance.** With pasture A at 4 eligible animals and pasture B at 1, the next three Butcher jobs come from A. Ties go to the nearer pasture.
8. **Dairy fallback.** With all pastures at F and "Use dairy cattle" off, the Butcher waits and takes no cow. Turned on, it takes one cow. Turned off again, it stops taking cows at the next selection.
9. **Tanner without a Butcher.** The order is stored Rawhide, then a pasture animal (1 Leather Armour), then a dairy cow (3). With a completed Butcher, paused or not, the Tanner takes no live animal. The paused-Butcher and stored-first parts check rules adopted from the Codex write-up (rule 5); update them if the author rules otherwise.
10. **Save mid-job.** Save while an animal is reserved, then reload. The job finishes or cancels exactly once. There is no duplicate Meat or Rawhide and no lost animal, and records for vanished units are cleaned up.
11. **Hunters and siege.** Over a 20-minute run next to pastures, no Hunter targets a pasture animal, and no siege engine fires one.
12. **Demolition and owner change.** Demolishing a pasture removes all its unreserved animals, and the removal count is logged. A reserved job resolves once. An owner change keeps the herd and its kind.
13. **Multiplayer.** In a multiplayer lobby the pasture button is hidden and no pasture code subscribes.
14. **Performance.** 10 full pastures (up to 80 animals) on a medium map keep average frame time within 5% of the same map with 10 Dairy Farms.
15. **Balance.** Targets A, B and C in section 4 pass on the matched-map runs.
16. **Install hygiene.** Whole-game AbiCheck is clean after install, and there is no `ABI guard:` refusal in `BepInEx/LogOutput.log`.
17. **Mod removed.** Save with a pasture holding a reserved animal, load without the mod, save again, then load with the mod. No crash; record whether the pasture and its herd records come back (rule 26); no Meat or Rawhide is paid twice.

## Fishing Wharf and fishing boat (Fish production)

**Status in one line:** the runtime loop is INSTALLED as ByzantineNaval 0.2.9.1 (single fishing stop per voyage) and has passed only a windowless test fixture, not the author's review. The multi-stop voyage and the versioned save are on naval `main` (0.2.11) and are not installed. The final boat, fishermen and building art is PROPOSED or missing, and Fish is not edible yet.

File paths are in the shcde-naval-mod repository unless another repository is named. Line numbers are for naval `main` (version 0.2.11.4 in `runtime/src/NavalPlugin.cs` line 56, commit b35b1ae, checked 2026-12-10) unless marked. The installed 0.2.9.1 is tag `naval-0.2.9.1-installed`, where the same code sits at other lines: for example the multiplayer check at `runtime/src/FishingController.cs` line 122 (135 on `main`), the Granary delivery at lines 209-234 (about 249-274 on `main`) and `FindGranary` at line 288 (337 on `main`).

### 1. What it is and why it matters

The Fishing Wharf is a coastal food building. Five peasants crew a fishing boat. The boat sails to two or three spots on open sea, casts and hauls nets, then comes home, and one fisherman carries the catch to the nearest Granary as **Fish**. Fish is a separate food, never Meat in disguise. The Wharf turns the coastline itself into a resource. On maps with little fertile land or wildlife, a player who holds a good shore gets food without farmland. The price is paid in three ways: workers (five per Wharf, where a farm or Hunter's Hut uses one), site quality (the Wharf needs a land door with a path to the Keep and a bay deep enough for the hull), and walking distance (the next voyage waits until the carrier is back from the Granary). Once Fish becomes edible (see the Fish good section), it adds a fifth food to the variety mix on poor land and a new Market good. The boat also becomes a visible, raidable part of the economy: archer arrows cannot hurt it, but crossbow bolts, siege rocks and fire can.

### 2. Production chain

| Step | Building or place | Worker | Input | Output | Where it is stored | Who consumes it |
|---|---|---|---|---|---|---|
| Build | Food build page, extra button above the native Hunter button | Player | Native Hunter's Hut cost (5 wood in the test fixture), plus 15 wood per boat launch (Claude, rule 6) | Fishing Wharf: a tagged Hunter's Hut on a 3x3 land plot, with a separate berth offshore | - | - |
| Staff | Wharf door, then aboard | 5 idle peasants | - | Full crew aboard; the boat is created at the berth | Crew roster in Naval's save | - |
| Fish | Open sea 8 to 24 tiles from the berth, 2 or 3 stops | Boat and 5 crew | Nothing (no map resource, no depletion) | 12 Fish per voyage, credited per completed haul | Aboard the boat (Naval save) | - |
| Deliver | Nearest owned Granary with room | Crew member 1 (the carrier) | The whole catch | Fish stock | Naval's private per-Granary Fish ledger (cap 100), later the shared Granary capacity (rule 19) | Today: Market buy/sell only. Later: the population through rations (Fish good section) |

### 3. Rules

**Purpose and identity**

1. [Author decision] Fish is a distinct food with its own stock, consumption and presentation. Do not disguise native Meat as fish. Source: shcde-naval-mod `docs/COASTAL_STRUCTURES_AND_FISH.md` lines 37-50 ("Requested experience"); `BRIEF.md` line 32 (fish-as-meat and timer-only ideas superseded).
2. [Author decision] A separate player-owned fishing building sends autonomous worker boats out, varies their fishing spots, visibly casts nets and brings the catch home. Several real civilian workers gather at the coastal Wharf, board, fish close to home, return, and carry Fish to a Granary. Civilian and military boats ignore each other's collision reservations. Source: `docs/FISHING_PROTOTYPE.md` lines 11-14; `docs/COASTAL_STRUCTURES_AND_FISH.md` lines 37-50.
3. [Author decision] A voyage must look like work on a boat, not a stationary timer: fishermen move about the deck, cast nets, bring the catch aboard, sail to another spot, repeat, and return to the Wharf. Source: `docs/FISHING_VOYAGE_CYCLE_2026-10-15.md` lines 3-5.

**Building and placement**

4. [Current build: 0.2.9.1] The Wharf is a tagged native Hunter's Hut (`MAPPER_HUNTER`), built through the native builder at scale 3 with rotation 0. Its door is therefore always the land tile (x+1, y+3) on the south side. Only the tagged building changes; ordinary Hunter's Huts and the Hunter button are untouched. Source: `runtime/src/FishingPlacementAction.cs` lines 58-92, 125-226; `runtime/src/FishingModel.cs` lines 70-99.
5. [Current build: 0.2.9.1] The player clicks shore or nearby water. The resolver looks for a 3x3 land plot within 4 tiles whose water side has a straight open-water channel to a berth where the full hull clearance disk (69 cells, radius 4 tiles) fits. Narrow inlets are rejected. When the water is to the south, one land tile must lie between the plot and the sea so the door stays on land. A site is also rejected unless the door has a walking path to the owner's Keep door. Source: `runtime/src/FishingModel.cs` lines 41-99; `runtime/src/FishingPlacementAction.cs` lines 113-124.
6. [Specified by Claude] **Cost:** the Wharf costs the native Hunter's Hut price at placement (5 wood measured in the test fixture). Each boat launch, the first included, then costs **15 wood**, taken from the Stockpile when the fifth crew member boards. If the wood is not there, the Wharf waits and its panel shows "Needs 15 wood for a boat". *Reason:* five workers and a 15 m vessel for the price of a one-man hut is too cheap. Charging at launch instead of at placement leaves the proven native placement and refund path alone, and it makes sinking an enemy boat cost him something, as rebuilding does everywhere else in Stronghold. Today the boat, and any replacement boat, is free (`runtime/src/FishingController.cs` lines 198-204, 360-379).
7. [Author decision] The author's 2026-10-05 complaint: clicks at the water's edge "snap to land", the Wharf showed "no access to keep" with its back to the water, and no walking peasants were visible (`docs/CLAUDE_HANDOFF_2026-10-05.md` lines 10-14). [Specified by Claude] Keep the resolver, because the land door is what gives Keep access. Change what the player sees: the placement preview shows the building, its water side and the berth outline together, and a rejected click shows the reason the resolver already tells apart in its log (no sea channel, berth too small, no path to the Keep).

**Crew**

8. [Current build: 0.2.9.1] Five idle peasants are assigned one at a time (native Hunter type, unit type 6). They walk visibly to the Wharf door (visible since 0.2.2) and board: they are hidden, frozen and made unselectable. The native building has only four safe worker slots, so the five-person roster lives in Naval's save. A workforce hook makes the Wharf report 5 required and n present and adds the shortfall to the player's worker-shortage count. A missing crew member is refilled from idle peasants automatically. Source: `runtime/src/FishingController.cs` lines 112-126, 168-197, 282-294.
9. [Specified by Claude] While the boat is moored, the four crew who stay aboard are shown as idle deck crew in the moored boat frames. Only the carrier walks ashore. *Reason:* the author asked to see fishermen walk (rule 7), and one carrier keeps traffic and save state simple.

**Boat**

10. [Current build: 0.2.9.1] One boat per Wharf, created at the berth only after all five crew are aboard. It is a tagged native Catapult unit registered as the civilian ship kind "fishing". The player cannot select it. It uses the warships' sea planner and full-hull water check. Source: `runtime/src/FishingController.cs` lines 198-204; `runtime/src/ShipCatalog.cs` lines 24, 55; `runtime/src/ShipTraffic.cs` line 7.
11. [Author decision] Ships, the fishing boat included, are invulnerable to ordinary archer arrows. [Current build: 0.2.9.1] Damage only: ordinary arrows do 0 damage to registered ships. Archers still aim at ships, and bolts, rocks, fire and melee are unchanged. Source: `docs/CLAUDE_HANDOFF_2026-10-05.md` line 12; `ISSUES.md` N-15; `runtime/CHANGELOG.md` 0.2.9.1.

**Voyage**

12. [Current build: naval main 0.2.11, not installed] A voyage plans 2 or 3 stops from the Wharf's saved random stream. Each stop lies 8 to 24 tiles (straight-line) from the berth, takes the whole hull, and has a sailable route. Consecutive stops are at least 8 tiles apart. At each stop the 480 work ticks of the voyage are shared out, about 2:1 between **Fishing** (cast and wait) and **Hauling**. Fish is put aboard only when a haul completes (6 + 6, or 4 + 4 + 4). If no further spot is reachable, the boat goes home with what it has. Source: `runtime/src/FishingController.cs` lines 212-245, 301-316; `runtime/src/FishingModel.cs` lines 119-141; `docs/FISHING_VOYAGE_CYCLE_2026-10-15.md` items 1-5. (Installed 0.2.9.1 makes one stop and puts all 12 Fish aboard after 480 ticks.)
13. [Specified by Claude] **Spot reservation:** a boat reserves its current stop until it sails off. A candidate stop within 8 tiles of another boat's reserved stop, or within 8 tiles of any Wharf berth, is rejected. No fish depletion and no visible shoals in version 1. *Reason:* the design asks for boats to spread out and stay clear of berths (`docs/COASTAL_STRUCTURES_AND_FISH.md` lines 159-163). Today the code checks only the hull, the route and the gap between one boat's own stops. With reservation, a crowded bay gives partial catches (rule 12), which naturally limits Wharf spam without a depletion system.
14. [Current build: naval main] If the home berth is blocked, the return order is retried every 64 ticks without awarding the catch twice. Source: `runtime/src/FishingController.cs` lines 238-244.

**Delivery**

15. [Current build: 0.2.9.1] Back at the berth, crew member 1 comes ashore with the whole catch and walks to the nearest owned Granary (straight-line from the Wharf) that holds fewer than 100 Fish. If that Granary fills or is lost on the way, he is sent to another. If no Granary has room, the boat waits at the berth with the catch and the Wharf pauses. Once he has delivered, he walks back and reboards, and only then does the next voyage start. Source: `runtime/src/FishingController.cs` lines 209-234 and 288 onward at the installed tag; lines 246-281 and 337-352 on `main`.
16. [Specified by Claude] Keep the rule that the next voyage waits for the carrier's round trip. *Reason:* distance from a food building to the Granary is the main layout decision in Stronghold. Letting the boat leave without him would make Wharf placement relative to the Granary meaningless.

**Losses** (the catch exists in one place at a time: boat, carrier's hands, or Granary)

17. [Specified by Claude] Adopt the written design rule "the catch exists in one place at a time ... Fish aboard a destroyed boat is lost" (`docs/COASTAL_STRUCTURES_AND_FISH.md` lines 165-169), with these cases:
    - a. Boat sunk: Fish aboard is lost. Surviving crew come ashore and gather at the Wharf door (current build). A new boat is launched for 15 wood once the roster is full (rule 6).
    - b. Carrier killed ashore: the Fish in his hands is lost. The boat stays moored, and the roster refills from idle peasants.
    - c. A crew member killed while walking to board: the roster refills. The boat, if it exists, is **not** deleted.
    - d. Boat sunk while the carrier is ashore: the carrier **finishes** his delivery.
    - e. Wharf destroyed or captured: the boat is deleted and Fish aboard is lost. The crew are released for native jobs, and the carrier's in-hand Fish **and his native carry field** are cleared and logged.
    - f. Granary destroyed or captured: the Fish stored in it is lost (current build).

    *Reason:* the current source does not match this design rule. A lost crew member or lost boat resets the whole trip in every phase, which deletes the boat and zeroes the Fish of a carrier who is already walking to the Granary. Retiring a lost Wharf does not clear the carrier's native carry field (`runtime/src/FishingController.cs` lines 167-168, 209-210, 353-379). Whether the native Hunter routine could then deliver that leftover amount as Meat is [unverified]. Cases c, d and e change the source. These faults were found by reading the code and have not been seen in game.

**Storage, trade and consumption**

18. [Current build: 0.2.7 to 0.2.9.1] Fish goes into Naval's private per-Granary ledger, keyed by Granary and owner, capped at 100 per Granary and kept outside the native shared food capacity. It is never written to native Meat. The Granary food report and the Trading Food overview show Fish counts read-only. The Market sells and buys Fish by hand (rule 21). Source: `runtime/src/FishingModel.cs` lines 169-178; `runtime/src/FishingMarketPanel.cs` line 24; `ISSUES.md` N-12. Not an author decision: on 2026-11-27 the lead decided to keep Fish on this private ledger during the APIShared migration (`ISSUES.md` N-12).
19. [Specified by Claude] When Fish becomes edible, move it into the shared Granary capacity through APIShared NativeStorage, importing the private ledger, so Fish competes for Granary space like the four native foods. *Reason:* a private extra 100 per Granary would be free storage that only coastal players get. This changes gameplay, which the 2026-11-27 lead decision deliberately avoided, so **the author must confirm it** before it ships. Until then, rule 18 stands.
20. [Current build] Fish is not eaten, not in rations, not in food variety and not used by the AI (`ISSUES.md` N-12). [Specified by Claude] Edibility, rations, variety and price are specified in the Fish good section of this document. Do not present the Wharf to players as food production until that lands. Working contract to respect there: Fish earns a variety bonus only when it is actually being eaten, and adding Fish must not raise the maximum variety bonus without a separate author decision (shcde-byzantine-mod `docs/design/LIVESTOCK_ECONOMY.md` lines 117-120).
21. [Current build: 0.2.8] Market: buy at 4 gold and sell at 2 gold per Fish, in lots of 5 (25 with Shift). Source: `runtime/src/FishingMarketPanel.cs` line 24; `ISSUES.md` N-19 (buying 5 costs 20 gold, selling 5 gives 10).

**Presentation**

22. [Author decision] Art policy: original Blender art is the default. No stock DE art retiled or recoloured, and no Firefly assets. Static 2D art (building tiles, goods icons, build buttons, Granary food) goes through the shc-nanobanana-assets skill; animated units stay on the 3D pipeline. Source: shcde-naval-mod `BRIEF.md` line 42; shcde-byzantine-mod `AGENTS.md` "For static 2D art" paragraph.
23. [Author decision] Boat: the Iolla boat is rejected entirely. The replacement is fan3d's Tartane (CC BY 3.0). Approved so far: the hull silhouette and the ~15 m scale with room for five 1.7018 m fishermen ("Good, wonderful! I like it.") and the R6 deck walk and turn ("That's good"). Do not stretch a smaller model to get a bigger silhouette. The author also wants a wood-coloured boat, 8 facings and sea foam at the bow while it moves. Source: `art/fishing/APPROVALS.md` rows 1-2; `art/fishing/BOAT_SOURCE_SEARCH_2026-10-14.md` "Author's acceptance boundary"; `docs/CLAUDE_HANDOFF_2026-10-05.md` lines 10-14; `ISSUES.md` N-16, N-21.
24. [Author decision] Land fisherman: tan skin, hair, practical hat, Quaternius peasant outfit with a twine rope belt, looser tunic, no sleeve strap, and big, heavy visible wear (R12 direction). The carry is a wide, shallow, handle-free tub of fish, "In his arms, not resting on his fingertips", cupped from below and resting against the chest. Fish count: "26 fish on the tray and 26 in the tub", 26 fish is 1 unit, and trays stack vertically with no stair-step offsets, reviewed only beside other foods. Source: `art/fishing/LAND_FISHERMAN_R1.md` lines 7-9, `LAND_FISHERMAN_R12.md` lines 3-6, `LAND_FISHERMAN_CARRY_R3.md` line 3, `LAND_FISHERMAN_CARRY_R5.md` lines 3-5, `art/fishing/round14/changes.md` lines 3-7, `round16/changes.md` lines 3-6.
25. [Specified by Claude] The carried tub is a **load marker**: one full tub per carrier trip, whatever the quantity (12 Fish today). The "26 fish = 1 unit" rule applies to Granary piles. *Reason:* one walker cannot show 12 tubs, and this keeps both author statements true where they can be seen. **Needs author confirmation.**
26. [Specified by Claude] Haul action, following the R7 research (`art/fishing/tartane_r7/changes.md`; `docs/FISHING_VOYAGE_CYCLE_2026-10-15.md` lines 45-52). Each of the five casters hauls his own net hand over hand with his feet planted. The weighted rim closes into a pouch, which is lifted over the gunwale and emptied into a deck tub, and the empty net is gathered. A free neighbour may help only with a heavy pouch. Fish appear in the tub only at the end of the Hauling phase. Build it from a human-made full-body action (motion-capture donor or filmed reference) with a cloth-like net, never a reversed throw (R7 was rejected for that).
27. [Specified by Claude] **Boat scale:** keep the approved model scale and render the boat at the same pixels per metre as the land fishermen, so the deck crew match the walkers. Give the fishing boat its own clearance footprint, canvas, pivot and berth, computed from the rendered hull (as `art/fishing/TARTANE_R1.md` "Next candidate changes" item 3 already requires; the game scale of 57.37 pixels per metre is documented in llm-art-pipeline `docs/SHCDE.md` section 5). Then rerun the Wharf site search on the Archipelago map and count the coast sites that survive. *Reason:* the author approved the crew-to-hull scale and forbade stretching, and shrinking the crew would break the walk-ashore match. If too few sites survive, this becomes an author decision (section 7).
28. [Specified by Claude] **Wharf selection panel:** crew present n/5; current activity (waiting for crew / needs wood for a boat / at sea, stop k of n / hauling / returning / delivering to Granary / Granary full); Fish aboard or in hand; voyages completed; total Fish delivered. All of these values already exist on the saved Wharf record (Crew, Phase, CastsCompleted/CastsPlanned, Cargo, Trips, Delivered: `runtime/src/FishingModel.cs` lines 102-110). Clicking a Wharf today presumably shows the native Hunter's Hut panel [unverified].

**AI and multiplayer**

29. [Specified by Claude] AI does not build or staff Wharfs until Fish is edible. Otherwise it would spend five peasants on a good nobody eats. Once Fish is edible, the AI uses the same placement action as the player (the same principle as `ISSUES.md` N-07, "same orders as the player"). Starting values: an AI lord whose Keep has a valid Wharf site within 40 tiles builds at most one Wharf per owned Granary, at most two in total, and only while it has 10 or more idle peasants. Confirm with the AI test in section 8.
30. [Current build] Fishing is skipped and Wharf placement is refused in multiplayer (`runtime/src/FishingController.cs` line 135; `runtime/src/FishingPlacementAction.cs` line 42). [Specified by Claude] Hide the Wharf button in multiplayer rather than show a button that does nothing, and keep fishing single-player until there is a synchronization design. APIShared's cargo calls also refuse real multiplayer (SHCDE-APIShared `docs/NATIVE_STORAGE.md` "External production cargo", on `origin/develop`).
31. [Specified by Claude] **Scenarios and score.** Fish trade follows the per-map Legacy/Allowed/Disabled switch that every tradable good gets ("How a custom good works", 4.8 and section 5 item 6). Fish score-screen rows wait until Fish is edible (Fish section).

### 4. Numbers

Kinds: **author** (approved by the author), **build** (the value in code, provisional and not a balance decision, per `docs/FISHING_PROTOTYPE.md` lines 33-38), **measured** (seen in a test), **Claude** (Claude's starting value plus the test that should confirm it).

| Quantity | Value | Kind | Source, or test that confirms it |
|---|---|---|---|
| Crew per Wharf | 5 | build; matches the author-approved five-fisherman hull | `runtime/src/FishingController.cs` line 22; `art/fishing/APPROVALS.md` row 1 |
| Catch per voyage | 12 Fish | build, kept as Claude's starting value | line 22; tune only through the food-rate test below |
| Stops per voyage | 2 or 3 | build (main) | `docs/FISHING_VOYAGE_CYCLE_2026-10-15.md` item 2 |
| Fish per haul | 6 + 6 or 4 + 4 + 4 | build (main) | same doc, item 4 |
| Work ticks per voyage | 480, split about 2:1 cast/wait to haul | build | `runtime/src/FishingController.cs` line 43; real-time length [unverified], see test 14 |
| Fishing range | stops 8 to 24 tiles from the berth (straight-line) | build | lines 301-316 |
| Gap between one boat's stops | 8 tiles or more | build (main) | line 308 |
| Gap to other boats' stops and to berths | 8 tiles or more | Claude | test 6: two Wharfs on one bay never fish within 8 tiles of each other |
| Blocked-berth retry | every 64 ticks | build | lines 238-244 |
| Spot search | 32 tries per departure | build | line 303 |
| Ship clearance | 69 cells, radius 4 tiles | build, shared with warships | `runtime/src/ShipFootprint.cs` lines 6-11; to be replaced for the Tartane (rule 27) |
| Wharf plot | 3x3 land, door at (x+1, y+3) | build | `runtime/src/FishingModel.cs` lines 75-79 |
| Wharf price | native Hunter's Hut cost; 5 wood | measured in the fixture | `docs/evidence/fish-0.2.6-native-20261009/trace.txt` line 14 ("wood 50 cost 5") |
| Boat price | 15 wood per launch, first included | Claude | test 15: after a raid, players rebuild rather than abandon the Wharf, and Wharfs are not built before the first farms in normal play |
| Granary Fish cap | 100 per Granary, private | build, provisional | `runtime/src/FishingMarketPanel.cs` line 24; `ISSUES.md` N-12; replaced by rule 19 once confirmed |
| Market price | buy 4 gold, sell 2 gold per Fish; lots 5 / 25 | build, provisional | `runtime/src/FishingMarketPanel.cs` line 24; final price is set in the Fish good section |
| Target food rate | Fish per crew worker per minute = 0.8 x Apple Orchard food per worker per minute, same map and same Granary distance | Claude | test 15. *Reason:* Fish needs no fertile land, so it should be slightly worse per worker than an orchard where land exists. One Wharf (5 workers) then equals about four orchards. Adjust the catch size or the work ticks, never by feel (`docs/design/LIVESTOCK_ECONOMY.md` lines 108-120: "Do not tune production from intuition") |
| AI limits | site within 40 tiles of Keep; 1 per Granary, at most 2; only with 10+ idle peasants | Claude | test 13 |
| Legacy boat art | 512x448 canvas, pivot (256,128), 5 phases x 8 facings = 40 frames | build (installed, rejected art) | `runtime/src/ShipArt.cs` lines 12-18 |
| Tartane hull | 14.98 x 4.54 m, about 19 tiles long at 0.789 m per tile | author (scale about 15 m); measured | `art/fishing/TARTANE_R1.md` lines 33-34 |
| Fisherman height | 1.7018 m | author | `art/fishing/APPROVALS.md` row 1 |
| Fish per Granary tray | 26 mackerel = 1 Fish unit | author | `art/fishing/round14/changes.md` lines 3-7 |
| Build button | 44x38 px, 54 px above the Hunter button | build | `runtime/src/FishingBuildButton.cs` lines 22-58 |
| Fish icon | 48x32 normal and hover, European mackerel | build (installed 0.2.7) | `ISSUES.md` N-18 |

### 5. Art and animation needed

| Piece | Exists today | Still missing | Route |
|---|---|---|---|
| Wharf building | Stock Hunter's Hut sprite as a placeholder (`ISSUES.md` N-11) | A 3x3 timber fish house with its door on the south edge (the native build is always rotation 0), plus a short landing stage drawn on the water-facing edge, in **four variants**, one per water direction 0-3 (`FishingSite.Direction`) | **2D, Nano Banana skill.** Swap the art only for tagged Wharfs through a plugin building-paint hook. Precedent: the building paint in shcde-byzantine-mod `runtime/economy/armorer-ui/MediumWorldArt.cs` lines 15-40. Never use a global Script Extender Override/Atlas of the Hunter's Hut: the skill notes that such an override changes every building using those images, so every ordinary Hunter's Hut would change too (shc-nanobanana-assets `references/formats.md` "Two ways into the game"). A separate over-water jetty sprite is later work, because its draw order over the water is [unverified] |
| Build button icon | Legacy side-view sailboat, `assets/menu_fishing.png` | Icon matching the final Wharf or Tartane | 2D, Nano Banana skill |
| Fish goods icon | Mackerel 48x32 icon installed (0.2.7) | Author review only | 2D (done) |
| Granary Fish piles | R16-R18 rack renders, PROPOSED (`art/fishing/round16/changes.md`, `round18/changes.md`) | Author review beside native foods; plugin binding to the world Granary sprite | Art exists; the binding is plugin work |
| Fishing boat | Rejected Iolla atlas installed, 5 bob phases x 8 facings, no fishing actions (`ISSUES.md` N-21) | Tartane travel rig and sailing pose; 8-facing frames for every action in the table below; bow foam while moving; warm, worn timber (N-16); new canvas and footprint (rule 27) | **3D route only** (author's pipeline) |
| Deck crew actions | R6 deck walk and turn accepted as concept motion; R5 five-station cast PROPOSED; R7 haul REJECTED | Haul (rule 26), securing the net, moving between stops, moored idle | **3D route only** |
| Land fisherman | Native worker art (stock Hunter art is likely, [unverified]); R12 model PROPOSED (`ISSUES.md` N-17) | 8-direction walk and idle sheets | **3D route only** |
| Fish-tub carry | R6 carry PROPOSED; palm-support check still red, toe-first gait and backward lean open (`art/fishing/LAND_FISHERMAN_CARRY_R6.md` lines 29-40) | Fix the hands, then 8-direction carry-walk sheets | **3D route only** |

[Specified by Claude] **Boat action channel.** The ship atlas line format today is `frame phase facing x y w h pivotX pivotY` (one line per frame; llm-art-pipeline `docs/SPRITES.md`). Add an action field, and render every action for all 8 facings with one shared waterline and pivot:

| Runtime phase | Boat action shown |
|---|---|
| Staffing, and moored while the carrier is ashore | Moored idle, four crew idle on deck |
| Outbound, ReturnPending, Returning | Travel: sail set, crew steady, one at the helm, bow foam |
| Arrival at a stop | Deck walk to the five rail stations (the accepted R6 motion) |
| Fishing | Staggered five-net cast, then waiting |
| Hauling | Haul (rule 26); fish appear in the tub at the end |

Pick the frame from the runtime phase and how much of that phase's ticks have passed, and log the visual action next to the runtime phase so tests can compare them (`docs/FISHING_VOYAGE_CYCLE_2026-10-15.md` lines 53-61).

**How the 3D-to-2D carry works (the part xCara does not have).** The full method is in "How our 2D units carry things (the 3D route)" (public background: llm-art-pipeline `docs/SPRITES.md`, `docs/SHCDE.md` section 6, `docs/RUNTIME.md` section 2). For this building: animated pieces are rendered headlessly in Blender from the fixed 30-degree game camera and lighting in shcde-naval-mod `art/sprite_config.json`, packed into `atlas.png`, a team-colour mask `atlas_m.png` and `atlas.txt`, and swapped in by a `SpriteMapping.SetBodySprite` post-hook for tagged unit IDs, which falls back to stock art if another mod already changed the sprite (shcde-naval-mod `runtime/src/ShipSprites.cs` lines 14-22). The Byzantine Armorer's lamellar carry uses the same unit hook with a 256-sprite carry atlas, plus a building hook for the armory racks (shcde-byzantine-mod `runtime/economy/armorer-ui/MediumWorldArt.cs` lines 15-40).

[Specified by Claude] **Hand-over.** The author's side renders every animated piece (boat actions, land fisherman, tub carry) with that pipeline, gets the author's approval, and delivers finished `atlas.png` / `atlas_m.png` / `atlas.txt` sets. xCara owns the runtime binding. The five crew IDs are already saved in the Wharf roster. Bind them to the fisherman atlas with: empty walk and idle while going to or from the Wharf; tub-carry walk for the carrier only during Delivery; empty walk on the way back. First map which native Hunter frame slots (walk, idle, carry) these frames replace, because that mapping is [unverified]. Whether the stock Hunter sprite shows any load while its carry field holds Fish is also [unverified].

### 6. Technical approach

- **Plugin home.** [Current build] Everything is in the ByzantineNaval BepInEx plugin (shcde-naval-mod `runtime/`). It runs single-player only, on the official Script Extender plus the ByzantineSdk plugin. [Specified by Claude] xCara should extend ByzantineNaval rather than start a separate plugin. Two plugins detouring the same native Hunter routines would conflict, and the crew roster save, ship planner and civilian/military traffic rules already live there. Coordinate with its owner of record, Sol (shcde-byzantine-mod `OWNERS.md` line 51). Build on naval `main` 0.2.11, the line the author asked to merge on 2026-12-07 (`WORK_LOG.md` line 133).
- **Placement.** Script Extender `GameMapperAPI.OnStarted/OnPlacement` and `BuildingR3EventHooks.OnPlacementValidation` (Pre phase) arm a Hunter placement only when the Wharf button started it. The click is skipped and queued. On the next simulation tick `GameBuildingManagerAPI.CreatePrefab(owner, x, y, MAPPER_HUNTER, 3, 0, false)` builds the real Hut under native validation. Resources are compared before and after and reconciled. A wrong door or failed tag deletes the building and refunds. Keep access uses `GamePathingManagerAPI.ArePathComponentsConnected` to the Keep door (`runtime/src/FishingPlacementAction.cs` lines 58-92, 113-226). The 15-wood boat charge (rule 6) should check wood the way `CanAfford` already does (`GamePlayerManagerAPI.GetGoodAmount(owner, eGoods.STORED_WOOD_PLANKS)`, lines 40-44) and debit through the same calls the placement reconciliation uses.
- **Workers.** Native detours ("RedBird", in one transaction, on `CrusaderDE.dll` addresses pinned to one game build and guarded by `NativeBuildGuard`). The Hunter unit routine is skipped for Wharf crew, the Hunter building routine is skipped for Wharfs, and the workforce recount is replaced by the saved 5-person roster. Native calls assign idle peasants and lift units off or back onto map tiles (`runtime/src/FishingController.cs` lines 44-59, 83-126, 317-336; `docs/FISHING_PROTOTYPE.md` lines 77-114). A game patch moves these addresses, so the plugin must refuse to start on an unknown build (it already does).
- **Simulation.** `GameTimeManagerAPI.OnTick` under `ByzantineSdk.GameSimulationAPI.SyncRoot`, at most 64 elapsed ticks per call, skipped in multiplayer (`runtime/src/FishingController.cs` lines 127-153). Each Wharf is a small state machine: Staffing, Outbound, Fishing, Hauling, ReturnPending, Returning, Delivery, ReturnCarrier, plus Blocked after an exception.
- **Boat.** `GameUnitManagerAPI.CreateUnitWorld(CHIMP_TYPE_CATAPULT)`, tagged by `ShipController.TagShip` as kind "fishing". It sails with `ShipController.SailAutomatic` and the full-hull water check (`ShipFootprint.Fits`, `WaterMap.IsWater`). Berth check: `ShipCollision.CanPlaceFishingBoat` (`runtime/src/ShipCollision.cs` line 50). Traffic filter: `ShipTraffic.Blocks`. Arrow immunity: Script Extender `UnitR3EventHooks.OnUnitTakeProjectileDamageEx` Pre. [Specified by Claude] Add the stop reservations of rule 13 to the spot choice (`TrySailToFishingSpot`, lines 301-316).
- **Carry and ledger.** The carrier's native carry amount (`r_CarryOverGoodsAmount`) is set to the catch, Script Extender `MoveToTile` walks him to the Granary door, and `FishingStore.Deposit` credits the private ledger (`runtime/src/FishingController.cs` lines 246-280; `runtime/src/FishingModel.cs` lines 169-178). [Specified by Claude] Change `ResetTrip` and `Retire` to follow rule 17 (`runtime/src/FishingController.cs` lines 353-379), and write one log line per lost lot: Wharf, where it was lost (boat / carrier / Wharf retired), and quantity.
- **Saves.** Installed 0.2.9.1 saves under the Script Extender key `ByzantineNaval.Fisheries` as a binary "FISH" blob. `main` wraps a v3 blob in an `APIShared.Savegames.VersionedSaveData` envelope (`runtime/src/FishingSaveAdapter.cs`, `FishingSaveState.cs`; `runtime/README.md` "Proposed versioned Fish persistence"). That needs APIShared 0.85.0 or newer; the installed APIShared is 0.84.0 (`shcde-byzantine-mod/WORK_LOG.md:4578`). The blob holds, per Wharf: identity, owner, boat, cargo, Granary, target, remaining ticks, phase, trips, delivered, site, random-stream state, stop counts and the crew with their aboard flags; then per-Granary Fish and owner (`runtime/src/FishingModel.cs` lines 226-291). Reloading must not reroll a stop or create a second boat. [Specified by Claude] Add the stop reservations and a "boat paid" flag in a v4 blob that still reads v1-v3.
- **APIShared for the later move (rule 19).** SHCDE-APIShared `origin/develop` (5cca5236, not yet in a release) has **NativeStorage**, custom goods that take real Granary space, and **External production cargo** (`TryCreateCargo`, `TryGetCargo`, `TryDepositCargo`, `TryDiscardCargo`). Its compiled example registers "external-fish" (`examples/ThirdPartyMod/ExternalCargoExample.cs` line 13; `docs/NATIVE_STORAGE.md` "External production cargo", "Checkpoints and bounded retries", "Importing an existing owner ledger"). The framework's remaining quantity is then the only cargo count; the doc forbids keeping a second authoritative `Cargo` integer. [Specified by Claude] Create one cargo lot per completed haul, keep the lot keys on the boat, hand them to the carrier, deposit each at the Granary, and call `TryDiscardCargo` for each lot lost under rule 17. Granary storage alone does not make Fish edible (same doc); eating is the Fish good section's job.
- **UI.** Noesis HUD injection for the build button, the Granary report and the Market Food/Prices panels (`FishingBuildButton.cs`, `FishingGranaryPanel.cs`, `FishingMarketPanel.cs`). [Specified by Claude] Add the Wharf panel (rule 28) and the placement preview with reasons (rule 7) the same way.
- **Sprites.** MonoMod hook on `SpriteMapping.SetBodySprite` (`runtime/src/ShipSprites.cs`) for the boat. Extend it to the crew (section 5) and add a building-paint hook for tagged Wharfs.
- **AI.** None today (`ISSUES.md` N-07 "later"). Add it only after Fish is edible (rule 29).
- **Multiplayer.** Off (rule 30).

### 7. Current state and the next three build steps

| Piece | State | Evidence |
|---|---|---|
| Wharf placement, 5 crew, boat, single-stop voyage, carrier delivery | INSTALLED 0.2.9.1, author review pending | shcde-naval-mod `runtime/installed.json`; `ISSUES.md` N-11 |
| Native loop proof | PASS in a windowless fixture only: paid Wharf, five crew boarded, boat sailed and returned, 12 Fish delivered to the Granary, native Meat unchanged, save/load | `docs/evidence/fish-0.2.6-native-20261009/trace.txt` |
| Author's live review | 0.2.1 FAILED (Keep access, snap to land, no visible walkers); nothing later reviewed | `docs/incidents/2026-10-08_FISHING_WHARF_ACCESS.md`; `ISSUES.md` N-11 |
| Multi-stop voyage, versioned save | On `main` (0.2.11), not installed; no maintained test scenario for multi-stop | `runtime/CHANGELOG.md` 0.2.10, 0.2.11; `docs/RECONCILE_0.2.11_PLAN.md` line 88 |
| Fish ledger, Granary and Trading counts, Market buy/sell | INSTALLED 0.2.6 to 0.2.8, author review pending | `ISSUES.md` N-12, N-19 |
| Fish as food | Not built | `ISSUES.md` N-12 |
| Boat art | Rejected Iolla installed; Tartane hull approved as a base, everything else PROPOSED or missing | `art/fishing/APPROVALS.md`; `ISSUES.md` N-21 |
| Fisherman and tub carry | PROPOSED 3D, no sprites | `ISSUES.md` N-17 |
| Wharf building art, selection panel, AI, multiplayer | None | `ISSUES.md` N-07, N-11 |

**Next three build steps**

1. **Make the loop trustworthy in game.** Take naval `main` 0.2.11. Apply the loss rules (rule 17), the 15-wood boat charge (rule 6) and the spot reservation (rule 13). Add a maintained test scenario that covers multi-stop voyages, losses and save/load in every phase. Before install it needs an APIShared release of 0.85.0 or newer that carries #202 (`docs/RECONCILE_0.2.11_PLAN.md` section 6). Then get the author's live check of all four coast directions, visible walking crew and delivery.
2. **Make the Wharf readable.** Nano Banana Wharf art in four water-direction variants, with the tagged-Wharf paint hook. Add the Wharf panel, the placement preview with rejection reasons, a new build icon, the multiplayer button hide, and the Granary Fish pile binding once the author approves R16-R18.
3. **Make the voyage visible.** Settle the Tartane canvas, footprint and berth together (rule 27). The author's side renders the 8-facing boat actions, the land fisherman and the tub carry. xCara binds them to the runtime phases and crew IDs with the action channel and visual-phase log (section 5).

After these: Fish as food (Fish good section), then the move to shared Granary capacity (rule 19), then AI (rule 29).

**Author confirmations needed**

- Who builds it: xCara extending ByzantineNaval (owner of record Sol), or xCara's own plugin?
- May the fishing boat be a ~19-tile hull, larger than the warships, if the approved 15 m scale requires it, or should all ships share a compressed gameplay scale?
- Is the carried tub a load marker (rule 25)?
- Should Fish move into shared Granary capacity once edible (rule 19)?
- Boat cost of 15 wood per launch (rule 6).
- Which rig for travel and fishing poses: a lateen rig (the Yenikapi 14 reference in `art/fishing/BOAT_SOURCE_SEARCH_2026-10-14.md`) or a simplified version of the source rig?
- On the Crusader DE modding Discord, another modder recently showed a harbor and fish mod. Has anyone checked whether it conflicts with the Hunter's Hut carrier or the Fish good?

### 8. Acceptance tests

Run each in a single-player skirmish on a coastal map (Archipelago first). Before every run, the log must show the plugin version line and no "Fish Market extension disabled" line (`ISSUES.md` N-19).

1. **Placement, four directions.** Place one Wharf with the water to the north, east, south and west of it. Each is accepted, and its crew walk visibly from the campfire to the door ("initialized for land walk" log line). No "no access to keep" appears. A click on water resolves to a shore plot, and the preview shows the building, its water side and the berth.
2. **Placement refusals.** Inland, river, a narrow inlet, a cliff, a blocked door and the map edge are each refused, and the stated reason matches the log.
3. **Staffing.** The Wharf shows 5 required. The worker-shortage count rises by the missing crew. The boat appears only after the fifth peasant boards ("boat created only after full crew boarded"), and 15 wood leaves the Stockpile at that moment (rule 6).
4. **Voyage.** Each voyage logs 2 or 3 "casting net at stop k/n" lines at stops 8 to 24 tiles from the berth and at least 8 tiles apart. Fish aboard rises only on "net aboard; accumulated Fish=", in steps of 6 or 4. The boat's visual action log matches the runtime phase in every frame sample.
5. **Delivery.** "carrier disembarked; walking catch to granary" is logged, and, if the carry art is installed, the carrier is seen walking with the tub; without it, he shows no native food sprite (Fish rule 23). Then "delivered Fish=12; native meat unchanged" (less after a partial catch): the Granary Fish count rises by the delivered amount and native Meat is unchanged.
6. **Two Wharfs on one bay.** Their stops are never within 8 tiles of each other or of either berth. On a crowded bay, partial catches appear in the log rather than overlap.
7. **Full Granary.** Fill the only Granary to 100 Fish. The boat waits at the berth with its catch and the panel says "Granary full". Build a second Granary: delivery resumes, and the totals show no Fish lost or doubled.
8. **Losses.** Sink the boat mid-voyage: the Fish aboard is logged as lost, and the crew gather at the Wharf. Kill the carrier ashore: his Fish is logged as lost and the boat stays moored. Sink the boat while the carrier walks: he still delivers. Destroy the Wharf while the carrier walks: his carry field is cleared, the loss is logged, and the Granary's native Meat does not rise afterwards.
9. **Save/load in every phase** (Staffing, Outbound, Fishing, Hauling, Returning, Delivery, ReturnCarrier). After loading, there is exactly one boat, the same next stop is chosen as in a run without the save, and Fish counts are identical.
10. **Ordinary Hunter's Hut unchanged.** A normal Hut beside the Wharf keeps stock art, hunts and delivers Meat.
11. **Arrows.** Archers do 0 damage to the fishing boat; crossbow bolts still damage it.
12. **Market.** Buying 5 Fish costs 20 gold and selling 5 gives 10 gold (Shift: 25 Fish, 100 and 50 gold).
13. **AI** (after Fish is edible). On Archipelago, an AI lord with a valid site builds at most two Wharfs. Its worker-shortage count and its other food buildings' staffing stay no worse than in the same game without Wharfs.
14. **Timing.** Log the game tick and clock time at voyage start and at delivery at normal game speed, to settle the real-time length of 480 ticks.
15. **Balance** (`docs/design/LIVESTOCK_ECONOMY.md` "Later food-balance experiment"). On matched coastal maps and populations, measure Fish per crew worker per minute against Apple Orchard food per worker per minute at the same Granary distance. Adjust the catch size or work ticks until the ratio is about 0.8. Also record wood spent, time to the first delivery, and whether players rebuild boats after raids.
16. **Multiplayer.** The Wharf button is absent, and no fishing log lines appear.

## Fish (a distinct fifth food in the Granary)

**Status on 2026-12-10:** catching, storage, the Granary display and Market trading are installed in Naval 0.2.9.1. The author has not checked them in game yet. Eating Fish, food variety, a Fish allow toggle, piles drawn in the Granary and carried-Fish art are not built. The code lives in `shcde-naval-mod` (plugin ByzantineNaval). The owner row for Naval is Sol, a ChatGPT Codex session (`shcde-byzantine-mod/OWNERS.md` lines 15-19 and 51). The author needs to move that row to xCara before xCara changes Naval code. Naval line numbers below are for `main` unless marked; see the note at the top of the Wharf section for the installed tag.

### 1. What it is and why it matters

Fish is a fifth food alongside Bread, Cheese, Meat and Apples (a sixth where xCara's Honey & Candles is installed, which already makes Honey the fifth: CrynCara/CrusaderDE `xCara_HoneyAndCandles/README.md` line 15). A Fishing Wharf on the coast sends a boat out to sea. When the boat returns, one crew member walks the catch to the nearest Granary. There Fish is kept as its own stock with its own icon, and it can be bought or sold at the Market. It is never Meat in disguise.

Why it makes the economy more interesting:
- Coastal and island maps get a food that needs neither farmland nor game animals, so holding the shore becomes an economic goal.
- With Claude's variety rule (rule 17), Fish can replace any one missing inland food. That lets a seaside town reach the top food-variety bonus with one fewer kind of farm.
- It plays differently from a farm. A Wharf ties up five peasants and a coastal site, and food arrives in batches when a boat comes home rather than as a steady trickle. That rewards players who plan their stores around the boat trips.

### 2. Production chain

| Step | Building or place | Worker | Input | Output | Stored in | State |
|---|---|---|---|---|---|---|
| 1 | Fishing Wharf: a native Hunter's Hut tagged by Naval, with a separate sea berth (FishingController.cs lines 72-81; CLAUDE_HANDOFF_2026-10-05.md line 20) | 5 peasants assigned as crew, hidden while aboard | nothing (open sea) | one fishing trip | - | Installed |
| 2 | Fishing boat: a tagged native Catapult unit drawn with the fishing-boat art (runtime/README.md line 17) | the crew | sails up to 24 tiles from the berth and fishes for 480 ticks | 12 Fish aboard | boat cargo | Installed |
| 3 | Shore to Granary | crew member `Crew[0]` as carrier | 12 Fish | walks the whole catch to the nearest owned Granary under its Fish limit | carrier's hands | Installed |
| 4 | Granary (native STRUCT_GRANARY) | - | Fish | stock in that Granary's Fish ledger | Granary, in a ledger owned by the mod | Installed |
| 5 | Granary to people | the population | Fish | eaten in turn with the four native foods | - | **Not built** (specified below) |
| 6 | Market (native) | the player | Fish and gold | buy or sell in lots of 5 or 25 | Granaries | Installed, author check pending |

Who consumes Fish today: only the Market. No recipe uses Fish, and none is planned. Target consumer: the population, eating from the Granary the same way it eats a native food.

Evidence (all in `shcde-naval-mod`):
- Constants: `runtime/src/FishingController.cs` lines 22 and 43 (main).
- Carrier route: lines 249-275 and 337-352.
- Ledger: `runtime/src/FishingModel.cs` lines 144-178.
- Native fixture with two deliveries of 12 Fish and a save/load, PASS: `docs/evidence/fish-0.2.6-native-20261009/trace.txt` lines 17-19.
- Live log from the game, 2026-12-08: `BepInEx/LogOutput.log` line 2634 reads `[NAVAL] Fishing Wharf runtime enabled; separate Fish ledger and native Hunter cost`.

### 3. Rules

**Author decisions**

1. [Author decision] A new economy building must produce fish as food (`shcde-naval-mod/BRIEF.md` line 38, item 4, 2026-09-27).
2. [Author decision] Fish is a distinct food with its own stock, its own consumption and its own presentation. Never disguise native Meat as Fish, and do not build a fishery that only runs a timer (`shcde-naval-mod/docs/COASTAL_STRUCTURES_AND_FISH.md` lines 43-44; `docs/BUILDINGS_FEASIBILITY.md` lines 3-9).
3. [Author decision] "I want to see the food in the granary, and I want to see the new trade icon (just a placeholder) for the new fish good injected as expertly as the medium armor" (`docs/CLAUDE_HANDOFF_2026-10-05.md` line 14). The same message asks to "see the fishermen peasants walk to the building".
4. [Author decision] The fish is European mackerel, and the carried tub's size is good enough (`art/fishing/MACKEREL_R7.md` lines 3-6).
5. [Author decision] One Fish unit is drawn as one tray of 26 mackerel. Each additional unit adds a tray stacked straight up: compact, aligned, no stair steps. Review Fish beside the native foods (`art/fishing/round14/changes.md` lines 3-8: "1 tray should be about 1 unit"; `round15/changes.md` lines 3-5; `round16/changes.md` lines 3-5).
6. [Author decision] A full carried load is drawn as 26 mackerel in the tub (`art/fishing/round9/changes.md` lines 3-5).
7. [Author decision, 2026-12-10] New static 2D art, including Granary food and goods icons, is made with the `shc-nanobanana-assets` skill. Animated units stay on the 3D pipeline. Paid images need the author's yes first (`shcde-byzantine-mod/art/2D_ASSETS.md` lines 3-6 and the "Paid images" rule).

**Current build (installed Naval 0.2.9.1, source commit 51139a4; `runtime/installed.json` lines 4-9)**

8. [Current build] Fish never gets a native goods ID. It lives in a mod-owned ledger keyed by each Granary's GlobalId plus its owner (`FishingMarketPanel.cs` lines 17-20; `FishingModel.cs` lines 144-178). No native goods enum or array is extended (COASTAL_STRUCTURES_AND_FISH.md lines 179-181).
9. [Current build] Each Granary holds at most 100 Fish, in addition to its native food. This is a provisional value hard-coded in `FishingController.cs` line 261 and `FishingMarketPanel.cs` line 24.
10. [Current build] The carrier delivers to the nearest owned Granary with fewer than 100 Fish. If that Granary fills, the carrier keeps the rest in hand and walks to another one. If no Granary has room, the boat waits at its berth with the catch. No Fish is created or destroyed along the way (`FishingController.cs` lines 249-275).
11. [Current build] A destroyed or captured Granary loses its Fish. The check runs every 64 ticks (`FishingModel.cs` line 214 onward; `FishingController.cs` line 139).
12. [Current build] The Market has:
    - a Fish button and count in the native Trading Food panel, and a price entry;
    - buying and selling in the native trade view, 5 Fish per click or 25 with Shift;
    - whole lots only, planned across all of the player's Granaries, never a partial trade;
    - a requirement that the player owns a Market;
    - single player only.

    Sources: `FishingMarketPanel.cs` lines 73, 77, 111 and 277; `FishingModel.cs` lines 181-211.
13. [Current build] The Market entry turns itself off if `Assembly-CSharp.dll` or the Script Extender's `HUD_Buildings.xaml` changes. Their SHA-256 hashes are pinned at `FishingMarketPanel.cs` lines 48-56. When it turns off, the read-only Fish count is shown instead.
14. [Current build] The BepInEx setting `Fishing.Enabled` (default true) turns the whole Wharf and Fish feature on or off (`runtime/src/NavalPlugin.cs` line 124 on `main`, line 119 at the installed tag).

**Specified by Claude (gap decisions)**

15. [Specified by Claude] **Eating.** 1 Fish = 1 food unit, the same whole unit the native routine removes from Bread, Cheese, Meat or Apples.
    - Fish takes its turn in the same rotation as the native foods that are allowed and in stock. With Bread and Fish both available, about half the units eaten are Fish.
    - The ration level changes how fast food is eaten, never which food is eaten.
    - Reason: the native routine removes whole units (section 6.2), so whole Fish units keep the books exact. An equal turn follows the rotation suggested by the native field `r_FoodTypeConsumptionIndex` (meaning [unverified] until the audit in section 7). It also means Fish is neither drained first nor hoarded until last.
16. [Specified by Claude] **Fish-only diet.** A population that has Fish but no allowed native food is fed. It gets the popularity of its ration level, not the no-food penalty.
    - Reason: the author asked for a full food (rule 2), the requirement table asks for Fish-only diets at every ration level (COASTAL_STRUCTURES_AND_FISH.md line 187), and island maps without farmland need it.
17. [Specified by Claude] **Food variety.** A food counts toward variety only when it was actually eaten. Tiers: 2, 3 and 4 sorts pay the native bonus; 5 sorts pay a fifth tier of +1 popularity, the one xCara's Honey already pays (CrynCara/CrusaderDE `xCara_HoneyAndCandles/README.md` line 15; `src/HonigEssen.cs` line 21 adds 25 in the popularity calculation); 6 sorts (Fish and Honey together) pay the same as 5 until the author sets a value.
    - So Bread + Cheese + Meat + Fish earns the same bonus as all four native foods, and Fish with all four native foods earns the five-sort tier.
    - Reason: the Script Extender's popularity code pays a variety bonus only for 2, 3 or 4 types; a count of 5 matches no case and pays nothing (`shcde-script-extender` `src/SHCDESE.BepInEx/Detours/BulkPlayerDetours.cs` lines 214-226). So the native code must never see more than 4, and the tier above 4 is paid on top in the popularity calculation, where Honey adds its 25. How Honey keeps the native count from reaching 5 is [unverified] until their code is read. Honey already shipped a fifth tier, so Fish uses the same tier rather than a second, different one.
    - Both foods go through one shared food service ("xCara's existing chains and how this spec fits them", item 2), so the tiers are counted once. These tiers replace the earlier cap at 4 (COASTAL_STRUCTURES_AND_FISH.md line 190; `shcde-byzantine-mod/docs/design/LIVESTOCK_ECONOMY.md` lines 118-120); the author can still set other values (open decision 23).
18. [Specified by Claude] **Allow toggle.** A Fish allow/disallow button sits beside the four native food buttons in the Granary panel. It is saved per player and defaults to allowed.
    - Disallowed Fish is not eaten and does not count for variety, but it is still delivered, stored and traded.
    - Reason: native foods behave this way, and the requirement exists (COASTAL_STRUCTURES_AND_FISH.md line 191). The Script Extender's allowed-food accessor covers only the four native foods (`GamePlayerManagerAPI.cs` lines 1985-2010), so the flag is ours to keep.
19. [Specified by Claude] **Capacity.** Once Fish is edible, it shares each Granary's native food space instead of getting 100 extra places. APIShared documents that space as 250 pooled places per Granary, native and mod goods combined (`SHCDE-APIShared` `docs/NATIVE_STORAGE.md` lines 23-26, origin/develop 5cca5236).
    - Reason: every native food shares that space. Edible Fish with 100 private places per Granary would be free storage: Granaries 40% larger for coastal players, and Fish strictly better than every other food.
    - For the target design, this replaces the 2026-11-27 lead decision (`ISSUES.md` row N-12). That decision was a Claude call made during a save migration, to avoid a gameplay change while Fish was not yet edible.
    - The private 100 stays until the shared-storage step ships. That step needs an APIShared release that contains NativeStorage, and the newest tag, v0.84.1, does not have one.
20. [Specified by Claude] **Totals and labels.** When Fish is edible, it counts in every native food figure: the Granary report total, the "food remaining" estimate, shortage warnings, and the food-types figures in the popularity panel. The "(not yet edible)" text is removed (`FishingGranaryPanel.cs` line 69).
    - Reason: COASTAL_STRUCTURES_AND_FISH.md line 191 requires these to agree with consumption.
21. [Specified by Claude] **Price.** Fish costs the same per unit as a native food. The starting value is 8 gold to buy and 4 to sell per Fish, which is 40/20 per lot of five.
    - The current 4/2 per Fish is half the native food price under the per-five reading: native Bread, Cheese, Meat and Fruit are 40/20 (`crusader-de-tweaker` `Config/Toml/ConfigGenerator.cs` lines 412-415). Whether those native numbers are per unit or per five is [unverified]; see the price row in section 4.
    - Reason: a cheap Fish would let any player with a Market buy a variety bonus at half price, and a cheap sale price would make Fish a poor export.
22. [Specified by Claude] **Granary piles.** One tray per Fish, up to 4 trays in one pile position (4 Fish). The next Fish starts a new pile position, the same way native piles advance one frame per unit and spill into the next of the Granary's 16 visible positions (`art/fishing/round16/changes.md` lines 20-33).
    - Fish uses only positions the native foods leave free. When none are free, the extra Fish is counted but not drawn.
    - Reason: this keeps the author's one-tray-per-unit rule and their "not too much space" limit (4 trays is the tallest stage in every proposal). It also never redraws a native food's pile (`round11/changes.md` line 13).
    - Known limit: at most 64 Fish can be drawn. The author may prefer 1 tray = 4 Fish instead (section 7, item 5).
23. [Specified by Claude] **Carrying.** Until the 3D carry sprites exist, the carrier is a native peasant with no Fish drawn, and it must never show a native food sprite (rule 2). Later, the carrier becomes the R12 fisherman with the tub.
    - The tub shows a full load of 26 mackerel whatever the actual count. That fits the author's "full load" wording in R9, while the Granary tray keeps the 1-tray-per-unit rule from R14.
24. [Specified by Claude] **No processing step and no spoilage.** Neither was requested, and the ledger has no decay.
25. [Specified by Claude] **AI.** Follows Wharf rule 29: the AI does not build Wharfs until Fish is edible, then uses the player's placement action with Wharf rule 29's starting limits. N-07 (one productive AI fishery on an explicit naval map profile; `ISSUES.md` N-07; COASTAL_STRUCTURES_AND_FISH.md line 214) is the target. The eating code runs the same way for human and AI players, so Fish an AI holds is eaten. The AI does not trade Fish.
26. [Specified by Claude] **Multiplayer** stays refused, as it already is for production and trade (`FishingController.cs` line 135; `FishingMarketPanel.cs` line 73). Every new code path checks for multiplayer and does nothing there.
27. [Specified by Claude] **Text.** The rollover word "Fish" (`FishingMarketPanel.cs` line 277) and the Granary label move to localization keys.
28. [Specified by Claude] **Off switch.** Eating is behind a new setting, `Fishing.EdibleFish` (default true). A fault can then be switched off without uninstalling, and Fish goes back to being stored and traded only.
    - Reason: eating touches every player's food and popularity, so it needs its own switch separate from `Fishing.Enabled`.
29. [Specified by Claude] **Code line.** Build on main (0.2.11.x), not on the installed 0.2.9.1 branch.
    - Reason: main already holds the multi-stop voyage, the versioned save and the 0.2.9.1 arrow guard after the 2026-12-04 merge (`runtime/CHANGELOG.md` lines 58-75). A fork off 0.2.9.1 would create a third line to merge again.

### 4. Numbers

| Number | Now | Kind | Spec value | Test that confirms it |
|---|---|---|---|---|
| Fish per voyage | 12 | Test value (`docs/FISHING_PROTOTYPE.md` lines 33-38: "not a balance decision") | Claude's starting value: keep 12 | Balance run below |
| Crew per Wharf | 5 | Test value (same source) | Keep 5 | Balance run |
| Sea range | 24 tiles from the berth | Test value | Keep | Balance run |
| Fishing time | 480 ticks (64 in the test fixture) | Test value | Keep | Balance run |
| Stops per voyage | 1 installed; 2 or 3 on main, total still 12 (`FishingModel.cs` lines 119-141) | Proposed, not installed | Keep main's 2 or 3 | Fishing Wharf section |
| Wharf cost | Native Hunter's Hut cost (log line 2634) | Current | Set in the Fishing Wharf section | - |
| Fish per Granary | 100 private, on top of native food | Provisional (rule 9) | Shared 250-place Granary space (rule 19) | Acceptance test B9 |
| Food value | Not edible | - | 1 Fish = 1 food unit | B2, B6 |
| Variety | Fish not counted | - | Counted when eaten, total capped at 4 | B3 |
| Prices | 4 buy / 2 sell per Fish (20/10 per 5; 100/50 per 25) | Current (`FishingMarketPanel.cs` line 24) | 8 / 4 per Fish (40/20 per 5; 200/100 per 25) | In game: buy 5 Bread. If gold drops by 40, native prices are per five and 8/4 is right. If it drops by 200, they are per unit, and Fish becomes 40/20 per Fish. |
| Trade lot | 5, or 25 with Shift | Current; same as Medium armour (`shcde-byzantine-mod/runtime/economy/ADDING_GOODS.md` lines 15-26) | Keep | A1 |
| Pile | Not drawn | - | 1 tray per Fish, at most 4 trays per pile position, using the Granary's 16 positions with native food | B10 |
| Native pile sizes | 32 Bread, 8 Apples, 16 Cheese, 16 Meat per pile; 16 positions | Measured read-only from CrusaderDE.dll (`round16/changes.md` lines 20-33) | - | - |
| Pile sprite sizes | R16: 92 px wide, 50/74/98/122 px high. R17 and R18: 58 px wide, 41 to 121 px high | Measured (`round16` lines 9-13; `round17` lines 10-14) | R18 first | Author views beside native foods |
| Fish icon | 48 x 32, normal and hover | Installed | Keep | A1 |
| Ownership check | Every 64 ticks | Current | Keep | B8 |
| Food demand per tick | Population x FoodConsumptionRate (native comment: "3 * total pops") | Script Extender source, read (section 6.2) | Native, unchanged | B6 |
| Consumption threshold | Global default 15000 | Script Extender source | Native, unchanged | Audit, step 1 |
| Balance target | None | - | Claude's starting target: Wharf food per worker per minute within 20% of an Apple Orchard's on the same map | Matched-map run from LIVESTOCK_ECONOMY.md lines 112-126 (food per minute, workers, startup time, shortage periods), on a coastal map, Wharf against Orchard |

The balance reasoning: Fish is a one-step raw food like Apples and depends on no scarce resource, so parity with the plainest farm food keeps it a location and variety choice rather than a dominant strategy. Also record the longest gap between two Fish deliveries. If a Fish-heavy town starves between boats, shorten the fishing time before raising the catch size.

### 5. Art and animation needed

| Asset | Exists | Missing | Route | Who |
|---|---|---|---|---|
| Fish icon (Market, Granary report, selected Granary) | Installed: two mackerel, 48 x 32, normal and hover, embedded in the DLL (`art/tools/build_fish_market_icons.py`; `runtime/ByzantineNaval.csproj` lines 31-32) | Nothing, unless the allow button needs another size | 2D. Reuse it; for a new size, remake with Nano Banana from this icon | xCara |
| Fish allow button | None | Allowed and disallowed states in the native food-button style | 2D, same as above | xCara |
| Granary piles | R16 trays, R17 paired racks and R18 limp piles: 4 transparent stages each, tracked in git, all PROPOSED. `art/fishing/APPROVALS.md` records no pile approval. | Author's choice and the runtime that draws the piles | 2D. Default: convert R18 (no cost). If the author rejects it, make 4 Nano Banana stages using native food frames only as size templates (2D_ASSETS.md "Game art is a template only"), about $0.034 per image, with a yes first | xCara |
| Carrier with Fish | R12 fisherman walking with a shallow tub of 26 mackerel: 3D previews only (`art/fishing/LAND_FISHERMAN_CARRY_R6.md`; ISSUES.md N-17) | Finished walk-with-tub clips, 8-direction sprites, runtime binding | 3D only, because it is an animated unit | Author's 3D side renders; xCara binds the sprites |
| Wharf building, boat, crew on deck | See the Fishing Wharf section | - | - | - |

**How a 2D unit carries something made from our 3D models** (for xCara, who already renders full units on Route B; this summarizes the project's own settings). The fisherman is a fully 3D worker, Route B in "How our 2D units carry things (the 3D route)". In short: the tub is a separate model on a hand or shoulder slot of the rigged walker (llm-art-pipeline `docs/GEAR.md` section 5, for example `right_shoulder_carry` at line 86); the walk is rendered in 8 directions with the game's camera, scale, canvas, pivot, shadow, team-colour mask and frame numbering (`docs/SPRITES.md` sections 1-3 and 6-8); and the frames are packed into an atlas that a plugin loads per unit identity (`docs/RUNTIME.md` sections 2-5).

xCara's side of the work is the binding: the Fish carrier shows the "walking with tub" atlas while carrying Fish, and the native peasant otherwise.

Licence: the mackerel is Randibu's model, CC BY 4.0, and the credit must be kept (`art/fishing/MACKEREL_R7.md` lines 9-19). It is not one of the "No AI" models 2D_ASSETS.md keeps out of Nano Banana references. Whether the author accepts sending its renders to Gemini is open (section 7, item 6).

### 6. Technical approach

**6.1 What exists**
- Production: FishingController detours three native routines in a RedBird HookTransaction, which installs a set of hooks on raw game functions together. They are the hunter worker tick (RVA 0x12FC70), the Hunter's Hut tick (0xAE570) and the workforce count (0xC98A0) (`FishingController.cs` lines 54-58). Voyage logic runs on the Script Extender's `GameTimeManagerAPI.OnTick` under `GameSimulationAPI.SyncRoot`, the simulation lock (lines 60, 127-153).
- Ledger: `FishingStore` in `FishingModel.cs` lines 144-225, with Deposit, whole-lot Trade and Reconcile.
- Granary UI: `FishingGranaryPanel` adds Noesis text and image elements to the native building panel and the food report (lines 50-71). Noesis is the game's UI library.
- Market: `FishingMarketPanel` patches `FatControler.NoesisGUIUpdateChecksInGame` with MonoMod, a method-patching library. While a Fish selection is open in the native trade view, it borrows the native Buy/Sell commands and restores them on exit. A visible native food button is used only as a screen anchor, never as stand-in Fish (lines 100-141, 169-194). This deliberately copies the Medium armour Market pattern (ADDING_GOODS.md lines 15-26).

**6.2 Native food facts.** These come from the Script Extender source in the local fork 2.12.0. Whether the installed official 2.15.2 has the same code is [unverified].
- `OnPlayerFoodConsumptionTick` lets a mod change only the per-tick demand number, population x FoodConsumptionRate. It does not say which food was eaten, or whether any was (`BulkPlayerDetours.cs` lines 77-113). Subtracting Fish from that number would leave Fish-only towns starving and the food UI wrong (COASTAL_STRUCTURES_AND_FISH.md lines 196-202).
- Per-player fields: `r_FoodStockBread/Cheese/Meat/Fruit/Total`, `r_PreferredFoodType`, `r_FoodVarietyAmount`, `r_FoodTypeConsumptionIndex`, `r_ConsumptionRateThisTick` and `r_ConsumptionAccumulator` (`Interop/GamePlayerResources.cs` lines 2097-2107). There is also a threshold global, `FoodConsumptionTickThreshold`, default 15000 (`GameGlobals/GameGlobalsManager.cs` lines 2358-2373). The names suggest that demand builds up in the accumulator and one unit is removed each time it passes the threshold, chosen by the rotation index. That reading is [unverified].
- The Script Extender's popularity code treats `r_PreferredFoodType > 0` as "has food" and applies the ration-level modifier. Otherwise it applies `RationsPopModifierNoPreferredFood` (`BulkPlayerDetours.cs` lines 172-206). The variety bonus exists only for 2, 3 or 4 types (lines 214-226).
- APIShared's popularity display reads `food_types_available`, `food_types_eaten` and `foodsEaten_popularity` from the game's PlayState (`SHCDE-APIShared` `src/ScriptExtenderFixes/Popularity/PopularityPresentation.cs` lines 56-60, develop).

**6.3 Eating adapter (to build after the audit in step 1)**

This adapter must be one shared food service, not a second patch. xCara's Honey already patches the native food routines in its group "Beehive.HoneyFood": the total food stock at 0xCE1AD, a full replacement of the "sorts in stock" function at 0xCB9D0, and the variety, rotation and eating code at 0xCEE38 (CrynCara/CrusaderDE `xCara_HoneyAndCandles/src/HonigEssen.cs` lines 6-10 and 75-77). Two mods replacing the same routine cannot both work. [Specified by Claude] Generalize that group into a custom-food service, in xCara Core or in APIShared, where Honey and Fish each register a food, and build the steps below on it. Whether `c_game_player_food_consumption_update` in step 1 is the routine at 0xCEE38 is [unverified].

1. Hook the instruction in `c_game_player_food_consumption_update` that removes one unit of the chosen food. When the rotation reaches Fish (allowed and in stock), skip the native removal and take one Fish from the player's Granary that holds the most Fish, through the shared food service.
2. Hook the no-food branch, so a player with Fish but no native food is treated as fed. The audit must list every reader of `r_PreferredFoodType`, so that the fed state is consistent and no empty native stock is ever debited.
3. After native variety is computed and before the popularity code reads it, the shared food service passes the native code a variety count of at most 4 (it pays nothing for 5, rule 17) and adds the tiers above 4 in the popularity calculation: +1 at 5 and at 6 sorts. Keep the PlayState food-type figures consistent with it.
4. Add Fish to the Granary report totals and to the food-remaining and shortage text.
5. Use one code path for every player slot 1-8, human or AI.

Every hook goes through the same guarded HookTransaction pattern, with byte checks that fail closed: if the game bytes do not match, eating stays off and the reason is logged. It must also log one evidence line per player at a fixed interval, for example `[NAVAL] FISHFOOD player=1 pop=40 ration=Full ateFish=5 ateNative=15 fishLeft=45 variety=3 fed=true`. That line is what the acceptance tests read.

**6.4 Allow toggle.** A Noesis button is injected beside the native food toggles in the Granary panel. It writes a per-player flag in our save, and the adapter reads it.

**6.5 Storage and capacity.** The target is APIShared NativeStorage:
- It registers Fish as a virtual good in the Granary pool. Its "external cargo" feature hands a lot from the boat to the carrier with a creation key and deposits it on proven arrival (`docs/NATIVE_STORAGE.md` lines 5-26 and 244-293).
- Destroyed or captured buildings lose virtual stock (lines 205-215).
- NativeStorage does not make a good edible, so the adapter in 6.3 is still required (line 293). It has no rack art, so the piles in rule 22 are drawn by Naval (lines 745-748).
- Importing the existing Fish keeps the quantities but not the separate 100-per-Granary rule (`shcde-framework-plan/.local/autonomous-20261112/legacy_native_storage_import_20261113/DESIGN.md` lines 19-27). That is the intended change under rule 19.

**6.6 Piles.** Granary piles need a scoped native route that allocates pile positions and draws them (`round11/changes.md` line 13). Step 1's audit also reads the Granary routine that turns stock into sprites, which round16 found (`round16/changes.md` lines 20-33). From it, find which positions native food occupies, then draw Fish sprites in the free ones.

**6.7 Saves**
- Installed: a raw v2 record through the Script Extender's `ModSaveDataAPI`, key `ByzantineNaval.Fisheries` (log line 2633).
- Main: a v3 record inside APIShared `VersionedSaveData`, which needs APIShared 0.85.0, not yet released. Older Naval builds cannot read a rewritten save (`runtime/README.md` lines 52-66).
- Spec: add a v4 record with each player's Fish allow flag, Fish rotation position and "Fish eaten this variety period" flag. Readers accept v1 to v4, with defaults of allowed, 0 and false.

**6.8 AI.** Nothing new now; see rule 25. The AI's native food logic does not see Fish, so an AI holding Fish may still buy native food. That is acceptable until N-07.

**6.9 Multiplayer.** Refused; see rule 26. N-10 is the later synchronisation work.

**6.10 Release checklist**
- After any game or Script Extender update, the Fish Market turns itself off with `[NAVAL] Fish Market extension disabled; fishing and ships continue` (ISSUES.md N-19). Re-read the native trade view and `HUD_Buildings.xaml`, then update the two pins (`FishingMarketPanel.cs` lines 51-56) and `runtime/tests/check_fish_market_contract.py`.
- The same applies to the byte checks on the new food hooks.
- Run AbiCheck after every install (shcde-byzantine-mod AGENTS.md rule 1).

### 7. Current state and the next three build steps

| Part | State |
|---|---|
| Wharf, boat, 12-Fish catch, carrier delivery, full-Granary rerouting | Installed 0.2.9.1; native fixture PASS; author's visual check pending (ISSUES.md N-11) |
| Fish ledger per Granary, loss on capture or destruction, saves | Installed (raw v2); v3 on main is proposed and waits for APIShared 0.85.0. The main line is parked until that release (`runtime/CHANGELOG.md` line 18; commit f47e365) |
| Granary count and food-report icon | Installed; startup line seen 2026-12-08 (LogOutput.log line 2969) |
| Market buy and sell | Installed; startup line seen 2026-12-08 (line 2970). No trade appears in any log; the author's trade test is pending (N-19) |
| Eating, variety, allow toggle, food totals | Not built |
| Granary piles | Art proposed (R16, R17, R18); no runtime |
| Carry art | 3D previews only; in game, a native peasant |
| Shared Granary capacity | Designed in APIShared develop; not released; not adopted |
| AI, multiplayer | Not started; refused |

Before building: the author checks the installed Market. Buying 5 Fish should cost 20 gold and selling 5 should pay 10 (N-19 acceptance). The author also moves the Naval owner row to xCara.

**Step 1: food-cycle audit (no gameplay change).**
- Read `c_game_player_food_consumption_update`, the variety and preferred-food computation, and the Granary sprite routine.
- Add an opt-in probe that logs each player's demand, accumulator, chosen food, stocks before and after, variety and preferred food for every unit removed, in a skirmish with known stocks.
- Output: a short note naming the exact hook points and byte patterns for "remove one unit", "no food", "variety computed" and "pile positions".

**Step 2: edible Fish on the main line.**
- Rules 15-18, 20, 21, 27 and 28: rotation, Fish-only fed, variety capped at 4, allow toggle, totals, price parity, localization and the setting.
- The v4 save record.
- Ships with APIShared 0.85.0. Acceptance tests B1-B8 and B11-B13.

**Step 3: Granary piles.**
- Draw route (rule 22) plus the author's pile choice: R18 by default, with a Nano Banana remake if they reject it. Acceptance test B10.

After that:
- shared Granary capacity through NativeStorage once it is released (rule 19, test B9);
- the 3D carry sprites;
- the AI fishery (N-07).

**Needs the author's answer** (each has a default above):
1. Shared 250-place capacity (default) or a separate 100 per Granary.
2. Variety tiers: 5 sorts +1 popularity, as xCara's Honey pays, and 6 sorts the same as 5 (default), or other values.
3. Price parity at 8/4 per Fish (default) or keep Fish cheaper.
4. Which pile art (R18 default).
5. Is 4 trays per pile position (at most 64 Fish drawn) acceptable, or should one tray stand for 4 Fish?
6. May CC BY mackerel renders go to Gemini as references?
7. Fish-only diets allowed (default yes).
8. The ownership handover from Sol to xCara.

### 8. Acceptance tests

**A. Installed build, still pending with the author**
- A1. A fresh `BepInEx/LogOutput.log` has these lines and no `Fish Market extension disabled` line:
  - `Loading [Byzantine naval and Fishing Wharf <version>]`
  - `[NAVAL] Fish stock icon attached to native Granary food report`
  - `[NAVAL] Fish entry attached to native Market food and prices panels; manual trades use saved Fish stock only`

  In a skirmish with a Market and at least 25 Fish:
  - buying 5 Fish costs 20 gold and selling 5 pays 10;
  - with Shift, 25 Fish cost 100 and pay 50;
  - without a Market, the Buy and Sell buttons are disabled.
- A2. The author watches the carrier walk from the Wharf to the Granary. It shows no Bread, Cheese, Meat or Apple sprite. The Naval log shows `delivered Fish=12; native meat unchanged`.

**B. Edible Fish and later steps**
- B1. **Fish-only.** Set up 40 peasants, Normal rations, 100 Fish, no native food. Over 5 minutes:
  - the Fish count falls;
  - the popularity panel shows the Normal-ration food value, not the no-food penalty;
  - `FISHFOOD ... fed=true` lines appear and nobody leaves for lack of food.
- B2. **Mixed rotation.** Start with 50 Bread and 50 Fish. After about 20 units are eaten, Bread and Fish have each fallen by about half the total (within 1 unit).
- B3. **Variety.** Compare these setups:
  - Bread+Cheese+Meat+Apples and Bread+Cheese+Meat+Fish show the same variety bonus.
  - Fish with all four native foods shows the five-sort tier, +1 over four; with Honey also eaten, six sorts show the same as five.
  - Bread+Fish shows the two-type bonus.
  - Fish alone shows no variety bonus.
- B4. **Disallow.** With Fish disallowed and Bread present, the Fish count stays flat for 5 minutes and variety excludes Fish. Delivering, buying and selling Fish still work.
- B5. **Every ration level.** Run each of None, Half, Full, Extra and Double with Fish only. Fish used per minute matches a Bread-only run with the same population, within 1 unit per minute.
- B6. **No double eating.** With 50 Bread and 50 Fish, total units removed per minute equals the Bread-only baseline within 1 unit.
- B7. **Save and load.** Save mid-rotation with Fish disallowed, then load. Fish per Granary, native stocks and the toggle are identical, and no Fish is eaten in the first minute.
- B8. **Loss.** Destroy a Granary holding 30 Fish. Within 64 ticks, the report total drops by 30 and the variety count drops if that was the last Fish.
- B9. **Shared capacity** (after the NativeStorage step). A Granary with 240 native food accepts only 10 Fish, and the carrier walks the rest to another Granary. Buying 25 Fish with only 10 places free shows `Not enough Granary space.` and gold is unchanged.
- B10. **Piles.**
  - 1, 2, 3 and 4 Fish show 1 to 4 aligned trays; the 5th Fish starts a second pile.
  - No native food pile changes when Fish is added.
  - The author approves the look beside native foods in game.
- B11. **Totals.** The Granary report total and the food-remaining estimate rise when Fish is delivered, and "(not yet edible)" is gone.
- B12. **Regression.** With `Fishing.EdibleFish=false`, or with no Fish at all, food use and popularity match a run without Naval.
- B13. **Guards.**
  - A test copy of `HUD_Buildings.xaml` with a changed hash produces `Fish Market extension disabled`, and the read-only count returns.
  - In a multiplayer game there is no Fish Market entry and no Fish is eaten.
  - An AI player given 20 Fish by the test fixture eats them in rotation, with no exception lines.

## Imperial Arsenal (Munitions Depot): Vanguard javelins and Fire Siphoner Greek-fire fuel

**Status in one line:** the author designed it. Agents built a prototype as a source-only plugin that is switched off by default and **not installed**. In today's game, Vanguards have unlimited javelins and Fire Siphoners have unlimited fire.

All paths are relative to the `shcde-byzantine-mod` repository unless another repository is named.

### 1. What it is and why it matters

The Imperial Arsenal is a castle building that supplies two Byzantine specialist units.

- **The Vanguard** is heavy sword-and-shield infantry with three anti-cavalry javelins. He is recruited with no javelins and can only get them at the Arsenal. Javelins are free and unlimited there, so they cost the player time and walking, not goods.
- **The Fire Siphoner** sprays Greek fire. He carries a limited tank of bursts, and each refill at the Arsenal takes one raw pitch from the owner's stockpile, so Greek fire becomes a running cost paid from the native pitch economy.

The author named Stronghold's boiling-oil engineer as the model (`DESIGN.md:267`, `:353`): ranged power on the walls is strong but limited, and where you build the supply building relative to your walls and towers decides how long your defenders stay in the fight. It also makes the Vanguard a burst weapon (three throws, then the sword) instead of an endless skirmisher, and gives raw pitch another use for the Byzantine player.

### 2. Production chain

| Step | Building | Who moves | Input | Output | Where it is kept | Consumed by |
|---|---|---|---|---|---|---|
| Pitch | Native Pitch Rig on marsh [unverified in these repos] | Native pitch worker [unverified] | none | Raw pitch (native good `STORED_PITCH_RAW`, value 7: `runtime/garrison/checks/PitchHostBindings.cs:37`) | Owner's Stockpile | Siphoner recruitment, Siphoner refills, plus the native uses of pitch |
| Vanguard recruitment | Imperial Garrison | none | 80 gold + 1 sword from the Armoury (`runtime/garrison/src/GarrisonRecruitment.cs:108-109`) | 1 Vanguard with **0 javelins** | none | none |
| Javelin refill | Imperial Arsenal | The Vanguard walks there himself | Nothing (free, unlimited) | His javelin count set to **3** | On the soldier: a per-unit ammunition record saved with the game | His thrown javelins: 1 per javelin actually thrown, hit or miss |
| Siphoner recruitment | Imperial Garrison | none | 350 gold + 1 raw pitch from the Stockpile (`GarrisonRecruitment.cs:118-119`) | 1 Fire Siphoner with a **full tank of 6 bursts** | On the soldier | His flame bursts |
| Fuel refill | Imperial Arsenal | The Siphoner walks there himself | **1 raw pitch**, removed from the owner's Stockpile when he arrives. Nobody carries it. | His tank set to **6 bursts** | On the soldier | 1 per flame burst |

The chain adds **no new good, no stockpile pile and no worker who carries anything.** The soldier walks to the building himself.

A possible later consumer is the Dromon's Greek-fire burst "with recharge and fuel" (`shcde-naval-mod/docs/NAVAL_IMPLEMENTATION_PLAN.md:120`). That is an idea only.

### 3. Rules

**The building**

1. [Author decision] One building supplies both Vanguard javelins and Fire Siphoner fuel. On 2026-10-09 the author asked for a working placeholder "based on the boiling-oil/pitch building" (`runtime/ordnance-depot/README.md:5-7`; `ISSUES.md` S-DEPOT-04, line 237). The author's exact words are not in the repo.
2. [Specified by Claude] The display name is **Imperial Arsenal**. `DESIGN.md:350` calls it "Munitions Depot" and the author once said "arms depo". All three names mean this one building. "Imperial Arsenal" is the most recent usage (the prototype, and the 2026-10-11 audit `art/vanguard/game_ready_r139/AUDIT.md:19`). If the author prefers another name, it is only a text change.
3. [Author decision] The Arsenal gets its own placeable icon in the **military buildings menu**. The existing icons are resized to make room, and ordinary Oil Smelters and the other military-menu actions keep working (`AUDIT.md:19`; that file paraphrases the requirement in a table). [Current build] The prototype only adds a plain 150x24 text button at a fixed spot on the build menu (`runtime/ordnance-depot/src/ArsenalUi.cs:53-56`), which does not meet this.
4. [Author decision] It can only be built inside the area where castle walls and other castle buildings can be built (`DESIGN.md:354-355`).
   - [Specified by Claude] Enforce this with our own explicit placement check: refuse the click and log the refusal. Do not rely on the Oil Smelter's native rule, because nobody has checked what that rule allows (S-DEPOT-01 recipe in `docs/issues/verification-queue-20261012/TRIAGE.json`).
   - Which menu tab the icon sits in (rule 3) and where the building may be placed (rule 4) are separate questions, so both author statements apply together.
5. [Current build] Under the hood the Arsenal is a native Oil Smelter, placed with the Oil Smelter's mapper (the game's placement tool). The one new building made by that click is then tagged by its global ID, the game's unique building number that is never reused. Ordinary Oil Smelters stay untagged (`src/OrdnanceRuntime.cs:23-24`, `:96-121`).
   - [Specified by Claude] Keep this approach for v1, with the native Oil Smelter's footprint and build cost shown in the Arsenal's tooltip. The repos do not record those values [unverified]. Read them from the game on the first build and put them to the author for approval.
6. [Specified by Claude] The Arsenal is a **pure service building**: no worker, no boiling-oil production, no stock.
   - Reason: the author said there is "no stock to keep up" (`DESIGN.md:353`) and never asked for a worker. A hidden Oil Smelter job would add a second requirement nobody explained (the native building's worker [unverified]).
   - The prototype suppresses nothing today (`art/vanguard/game_ready_r139/evidence/ammo_independent_review.md` A9, lines 186-191).
   - If native production cannot be switched off safely, ship it as a working Oil Smelter, add "Also works as an Oil Smelter" to the tooltip, and ask the author.
7. [Author decision] The Arsenal hands out javelins without limit, so there is no stock to keep up (`DESIGN.md:353-354`).
8. [Current build] A building counts as an Arsenal only while it is alive, still tagged and owned by the soldier's own player. A destroyed or captured Arsenal stops serving (`src/OrdnanceRuntime.cs:122-127`).
   - [Specified by Claude] v1 keeps this owner-only rule: allies' troops cannot refill at your Arsenal. Reason: fuel is paid from the soldier owner's stockpile, and per-player records stay simple. Revisit only if the author wants supply shared between allies.
9. [Specified by Claude] A player may build any number of Arsenals.
   - Refill orders go to the nearest owned Arsenal. v1 keeps the prototype's straight-line distance (`src/OrdnanceRuntime.cs:166-183`).
   - If the trip fails (timeout, see Numbers), the unit gets nothing and the Refill tooltip says "Arsenal unreachable".
10. [Specified by Claude] The Arsenal icon shows whenever the Imperial Garrison is available to that player, since only Garrison troops use it. It has no other prerequisite.

**Vanguard javelins**

11. [Author decision] A Vanguard starts with 0 javelins and holds at most 3. He can get javelins only at the Arsenal, and one visit fills all three (`DESIGN.md:267`, `:350-353`; behaviour-base table `DESIGN.md:297`). Vanguards placed in the map editor and Vanguards recruited at the Garrison both start at zero (`AUDIT.md:10-19`; the requirement table is paraphrased).
12. [Current build, prototype] One javelin is spent for each javelin projectile the game confirms it created, hit or miss. An attempted throw that never releases costs nothing (`runtime/ordnance-depot/SupplyLedger.cs:104-111`; `src/OrdnanceRuntime.cs:233-240`).
    - [Specified by Claude, from review A3] The game has two javelin projectile types: 0x26 (thrown at a unit) and 0x27 (thrown at the ground). Both must be blocked when the unit is empty and counted when thrown. The prototype only handles 0x26.
13. [Author decision] How the javelins look (`DESIGN.md:267`):
    - one javelin ready in the throwing hand whenever he has one;
    - at most 2 spares in the left hand;
    - a distinct look for 3, 2, 1 and 0 javelins;
    - with none, he holds the sword;
    - in melee he always uses the sword.

    The last throw must finish its animation before the look changes to the sword (`runtime/vanguard/AMMO_DEPOT_ROUTE.md:34-35`).
14. [Specified by Claude] Interim look until the 3/2/1 sprite sets exist: show the existing javelin kit while the count is above 0 and the sword kit at 0. Drive this from the count, not from the native throw cooldown. Reason: the installed kit follows the cooldown, so an empty Vanguard can look armed (review A10, lines 205-213).
15. [Author decision, related work item] Javelins do Skirmisher javelin damage with a big bonus against cavalry, and the Vanguard prefers cavalry targets (`DESIGN.md:267`; `ISSUES.md` P-10, line 570). The numbers so far are proposals only (`runtime/BYZANTINE_BALANCE_CANDIDATE.md:139-146`). This is tracked separately from supply.
16. [Specified by Claude] The Garrison's Vanguard offer tooltip reads "Starts without javelins. Collects 3 at an Imperial Arsenal." Reason: otherwise an empty recruit with no Arsenal built looks like a bug.

**Fire Siphoner fuel**

17. [Author decision] The Fire Siphoner costs gold plus pitch from the stockpile (`DESIGN.md:216`).
    - [Current build] 350 gold + 1 raw pitch, installed in Garrison 0.5.5.4 (`runtime/garrison/src/GarrisonRecruitment.cs:118-119`; `runtime/garrison/CHANGELOG.md:31-43`). The real purchase and the author's in-game check are still open (`CHANGELOG.md:65-66`).
    - The amounts are not author-set (`DESIGN.md:203-205`).
18. [Author decision, direction] Greek fire is a stream that pauses between bursts, uses up a limited fuel supply and needs restocking. The author left the amount and the refill place open (`runtime/FIRE_SIPHONER_RESEARCH.md:10-15`). The 2026-10-09 request (rule 1) makes the Arsenal the refill place.
19. [Specified by Claude] A newly recruited Fire Siphoner starts with a **full tank (6 bursts)**: the pitch paid at recruitment is his first load. Siphoners placed in the map editor also start full.
    - Reason: otherwise the player pays pitch twice before the first burst, which the research advises against (`FIRE_SIPHONER_RESEARCH.md:351-352`).
    - The difference from the Vanguard is deliberate. The Vanguard's empty start is an author decision and his javelins are free; fuel is paid.
    - [Current build] The prototype starts him empty (`runtime/ordnance-depot/README.md:16-17`). Change that.
20. [Specified by Claude, keeping the prototype's proposal] A refill fills the tank to 6 bursts and costs exactly **1 raw pitch** from the soldier owner's Stockpile, whatever the tank level. A unit that is already full is not charged (`SupplyLedger.cs:93`). The proposal is in `README.md:23-24`.
21. [Current build] Payment works in three checks:
    1. read the owner's raw pitch;
    2. remove 1;
    3. read it again, and grant fuel only if the stock fell by exactly 1 (`src/OrdnanceRuntime.cs:291-304`).

    No pitch means no fuel.
22. [Current build] Fuel accounting (`SupplyLedger.cs:114-125`, `:136-137`; `FIRE_SIPHONER_RESEARCH.md:348-350`):
    - one burst is spent when a flame burst actually starts;
    - a burst that is cut short still costs a burst;
    - a burst whose visual the game rejected is refunded;
    - loading a save in the middle of a burst ends it with no refund.
23. [Specified by Claude] An empty Siphoner never falls back to native grenades or any other free attack (`README.md`: the bridge "does not replace unpaid streams with native grenades"). What he does instead (stands still, or fights in melee) has not been checked [unverified]. Observe it in the game and report it to the author.

**Orders and controls**

24. [Author decision] Vanguards stationed on walls or towers who run out walk to the Arsenal by themselves, refill and return to their post, like the boiling-oil engineer (`DESIGN.md:267`). [Current build] Not built: only a manual Refill order exists (`README.md:169`; `ISSUES.md` S-DEPOT-02).
25. [Specified by Claude] How the automatic trip works:
    - **Post.** The unit's post is saved when the player orders him onto a wall, tower or gatehouse tile, and cleared by any other player order. It is saved per unit in the save file.
    - **When he leaves.** He leaves when his count reaches 0 and his last throw animation has finished. If he is fighting in melee at that moment, he finishes the fight with the sword first.
    - **Hold fire** never starts a trip, because the count does not fall.
    - **After refilling** he walks back to the saved post tile. If that tile no longer exists (wall destroyed) or cannot be reached, he stops at the Arsenal and the post is cleared.
    - **If the trip fails** (the Arsenal is destroyed or captured, or the trip times out), he gets no ammunition and walks back to his post empty.
    - **Any player order** during the trip cancels it and clears the post. The prototype already cancels a pending refill on any player move (`src/OrdnanceRuntime.cs`, `OnMove`).
    - **Loading a save during a trip** cancels it without granting ammunition (current build, `README.md`). His post is kept, so on the next simulation step the empty, posted unit starts a new trip.
26. [Specified by Claude] Fire Siphoners on walls or towers make the same automatic trip, but only if the owner has at least 1 raw pitch when the tank runs dry.
    - Without pitch, he stays at his post and the HUD shows "No pitch". He leaves as soon as pitch arrives.
    - If the pitch runs out while he is walking, he waits at the Arsenal until the timeout, then goes back to his post empty.
    - Reason: it is the same building and the same command model, and the author requires Siphoners to fight from walls (`FIRE_SIPHONER_RESEARCH.md:19-20`).
27. [Specified by Claude] Units without a post (in the field) never leave by themselves. A Vanguard fights on with the sword, a Siphoner holds, and the player uses Refill. This matches `runtime/vanguard/AMMO_DEPOT_ROUTE.md:5-7`.
28. [Specified by Claude] In v1 the refill is instant on arrival, as in the prototype. A short pause (suggested in `FIRE_SIPHONER_RESEARCH.md:353-355`) is optional polish once the author has seen it.
29. [Author decision] A hold-fire button on the Vanguard's command bar lets troops save ammunition during a siege. `ISSUES.md` V-05 (line 501) also asks for a "cancel-javelin icon" (see also P-10, line 570).
    - [Specified by Claude] Use troop action buttons that appear when the selection contains at least one Vanguard or Siphoner:
      - **Hold fire / Fire at will**: one toggle. Its Hold icon is the "cancel-javelin" icon (a javelin with a line through it).
      - **Refill**.
      - **Counts** in the button tooltip ("Javelins 2/3", "Fire 4/6"), plus an optional small badge.
    - Hold applies to both units, is saved per unit and defaults to Fire at will. It stops ranged attacks only; melee is unchanged.
    - Refill is greyed out, with a tooltip saying why, when the player owns no Arsenal or, for Siphoners, has no raw pitch.
    - In a mixed selection, ordinary troops' native buttons are left alone.

**AI**

30. [Author decision] The AI must build the Arsenal and make sure Vanguards collect javelins before sending them into action (`ISSUES.md` P-10; `runtime/vanguard/AMMO_DEPOT_ROUTE.md:3-9`).
31. [Specified by Claude] Rules for the Byzantine AI lords:
    1. Build one Arsenal inside its castle area as soon as its plan includes Vanguards or Siphoners, and before recruiting the first one. Rebuild it if it is lost.
    2. Give every new Vanguard or Siphoner a Refill order first. Only a full unit gets an attack or wall order.
    3. An attack group does not set out until all its Vanguards have 3 javelins and all its Siphoners a full tank.
    4. AI wall troops use the same automatic trip as the player's.
    5. Keep a protected reserve of 2 raw pitch for each living Siphoner. This follows the plan's "protected emergency reserve" (`runtime/ai/alexios/ECONOMY.md`, build-order item 6).
    6. The AI does not use Hold fire in v1.

    The first user is Alexios's profile, which targets 6 Vanguards and 2 Fire Siphoners (`runtime/ai/alexios/ECONOMY.md:33-38`; castle plan `runtime/ai/alexios/CASTLE.md:44`).

**Scope and safety**

32. [Current build] Only units with the exact saved tags `byzantine:vanguard` or `byzantine:fire_siphoner` on their matching base unit (the Bedouin Skirmisher, and the Arabian Fire Thrower/Grenadier) are affected. Ordinary Skirmishers and Fire Throwers keep their native, unlimited behaviour (`src/SupplyIdentityBridge.cs:40-41`).
33. [Specified by Claude] If the ammunition service fails (a fault, a missing provider, an unreadable save), tagged Vanguards and Siphoners may not throw or spray, and a fault line is logged. They never quietly go back to unlimited ammunition, and ordinary units are unaffected. Reason: the independent review (A6) found that the prototype goes back to unlimited firing when it fails.
34. [Specified by Claude] Ship javelins first, with no dependency on Greek-fire fuel. Fuel follows only after the Fire stream code passes its own release gate (`runtime/units/FIRE_RELEASE_QA.md`). Reason: review A2 found the prototype refuses to run any supply logic unless the Fire stream code is present.
35. [Current build, plus Specified by Claude] v1 is single-player only.
    - The prototype switches itself off in multiplayer (`src/OrdnanceRuntime.cs:87`).
    - In multiplayer the Arsenal icon is hidden, and Garrison troops keep native unlimited ranged attacks.
    - Byzantine multiplayer is listed as a non-goal in the framework plan (`shcde-framework-plan/evidence/INTEGRATION_MATRIX_07089d1.md`, section 7).
36. [Specified by Claude] Map makers may pre-place an Arsenal (the prototype already shows its button in editor mode 1, `src/ArsenalUi.cs:70-71`), provided its tag survives saving and reloading the map. If it does not, hide the button in the editor. Editor-placed units start as in rules 11 and 19.
37. [Specified by Claude] The Arsenal has no popularity, food, ale or market effect. The only good involved is native raw pitch, traded at native Market prices [prices unverified].
38. [Specified by Claude] **Mod removed, or a save re-saved without it.** The Arsenal is a tagged Oil Smelter, so without the plugin it is an ordinary Oil Smelter, and Vanguards and Siphoners keep native unlimited ranged attacks. Saved javelin counts and fuel are ignored. When the plugin is loaded again, a building whose tag survived is an Arsenal again, and units without a saved count start as in rules 11 and 19. Whether a save written without the plugin keeps the tag is [unverified] (test 18).

### 4. Numbers

| Number | Value | Tag and source | Test that confirms it |
|---|---|---|---|
| Vanguard javelin capacity | 3 | Author (`DESIGN.md:267`, `:352`) | none needed |
| Javelins at recruitment and editor placement | 0 | Author (`DESIGN.md:352`; `AUDIT.md:10-19`) | Test 3 |
| Javelin price at the Arsenal | free, unlimited | Author (`DESIGN.md:353`) | none needed |
| Javelins per refill | fill to 3 | Author | Test 4 |
| Javelins spent | 1 per confirmed projectile, types 0x26 and 0x27 | Current build (`SupplyLedger.cs:104-111`); Claude adds 0x27 (review A3) | Tests 5, 6 |
| Pause between throws | Native Skirmisher cooldown: 400 updates after each throw (an unnamed 2-byte field at unit offset 0x44C) | Read from native code (review A3, A5; `AMMO_DEPOT_ROUTE.md:13-14`). The field is 2 bytes; the older note calling it 4 bytes is superseded. | Claude's starting value: keep the native pause. Test: a standing Vanguard with 3 javelins against a Knight charging from maximum javelin range. Target: all 3 thrown before contact, because the balance proposal only wins if all three hit before melee (`BYZANTINE_BALANCE_CANDIDATE.md:136-139`). If they are not, shorten the pause for tagged Vanguards only. |
| Vanguard recruitment | 80 gold + 1 sword | Installed (`GarrisonRecruitment.cs:108-109`). Gold + sword is the author's (`DESIGN.md:210`); the 80 is not author-confirmed (`DESIGN.md:203-205`). | Author approval |
| Fire Siphoner recruitment | 350 gold + 1 raw pitch | Installed (`GarrisonRecruitment.cs:118-119`). Gold + pitch is the author's (`DESIGN.md:216`); the amounts are not. | Test 12, author approval |
| Fuel tank | 6 bursts | Proposal (`README.md:23-24`), kept as Claude's starting value. Make it a setting. The ledger accepts 1 to 32 (`SupplyLedger.cs:55`). | 3 skirmishes against a stock-AI siege, with 2 Siphoners on a wall. Target: a median of 4 to 8 bursts per Siphoner per AI attack wave (one tank lasts about one wave). Below 3, the tank is too big for the pressure: try 4. Above 12: try 8. |
| Fuel price | 1 raw pitch per refill | Proposal, kept as Claude's starting value | Over a 60-minute skirmish, log the pitch spent on refills next to the pitch produced. Target: one native Pitch Rig [output rate unverified] keeps a pair of Siphoners supplied, but not more. |
| Siphoner starting fuel | 6 (full tank) | Claude | Test 12 |
| Burst shape | About 1 to 1.5 s of spray, 1.5 to 2 s of recovery, reach about 3 to 4 tiles | Research suggestion only (`FIRE_SIPHONER_RESEARCH.md:344-347`). Not measured; the installed stream decides the real values. | Log simulation steps per burst during Test 12 |
| Refill time | instant | Current build, kept by Claude | Author looks at it in game |
| Refill trip timeout | 2400 simulation steps | Current build (`src/OrdnanceRuntime.cs:277`) | Walk from the farthest tower of a large castle to the Arsenal. The walk must take under 1800 steps (75% of the timeout); otherwise make the timeout depend on distance. |
| Arsenal build cost and footprint | The native Oil Smelter's | Claude's v1 default; the values are [unverified] | Read them from the in-game tooltip on the first build, record them, and get the author's approval |
| Arsenals per player | no limit | Claude | none needed |
| AI Arsenals | 1, rebuilt if lost | Claude | Test 14 |
| AI pitch reserve | 2 raw pitch per living Siphoner | Claude | In a 60-minute AI game, no "fuel payment refused" line for the AI while it holds pitch |
| AI unit targets | 6 Vanguards, 2 Fire Siphoners (provisional) | `runtime/ai/profiles/alexios.json`, via `ECONOMY.md:33-38` | none needed |
| Save record | Key `ByzantineOrdnance.ImperialArsenal.v1`; header magic 0x41535A42, version 1, fuel capacity stored in the header | Current build (`src/OrdnanceRuntime.cs:22`; `SupplyLedger.cs:141-180`). Claude: version 2 adds the post tile and accepts a changed capacity by clamping saved counts. Today any capacity change makes the save load fail (`SupplyLedger.cs:161`). | Test 10 |

### 5. Art and animation needed

| Item | What exists | Route | Who |
|---|---|---|---|
| Arsenal building tile | Nothing. In game it looks exactly like a native Oil Smelter; `art/buildings` holds only `imperial_garrison`. | 2D, Nano Banana skill. Must fit the Oil Smelter footprint [size unverified; read it from the game]. | xCara |
| Military-menu icon | A text button only (`src/ArsenalUi.cs:53-56`) | 2D, Nano Banana. Resizing the menu to make room is code, not art. | xCara (art), builder (layout) |
| Building panel | A text box only (`src/ArsenalUi.cs:24-34`) | 2D background or header, plus the counts as text | xCara |
| Troop buttons: Hold fire (the "cancel-javelin" icon), Fire at will, Refill | Plain text buttons (`src/ArsenalUi.cs:60-67`). Hold fire is still PROPOSED in `art/vanguard/APPROVALS.md:16`. | 2D icons that fit 35x35 HUD units (`SHCDE-APIShared/docs/API_CATALOG.md`, "Own-troop action buttons") | xCara |
| Ammunition count badge (optional) | none | 2D | xCara |
| Vanguard javelin kits for 3/2/1/0 | The 3D poses are authored (`art/vanguard/gear/kits.py`; table in `art/vanguard/gear/NOTES.md:329-334`). The sprite sheets are PROPOSED, not exported (`art/vanguard/APPROVALS.md:17`). | **3D model to sprite route only** | The author and Claude |
| Interim two-kit look | The installed javelin kit and sword kit already exist. Switching between them by count is code. | Code | Builder |
| Fire Siphoner fuel level | Not needed. The author never asked for a visible fuel level, and the stream visual is already installed (`runtime/units/src/FireSiphonerFlames.cs`). | none | none |
| Workers carrying goods | Not needed: nobody carries anything | none | none |

**Licence caveat:**
- The Vanguard's javelin (diolator "Javelin Medieval") and helmet (PolyNex "War helmet") are CGTrader models licensed "No AI" (`DESIGN.md:267`). Renders that contain them must never be sent to Nano Banana as references (`art/2D_ASSETS.md`).
- Original game sprites may be used as size templates only and never ship (`art/2D_ASSETS.md`).

**How the carried javelins reach a 2D game (background for xCara).** In this mod, "carrying" something means drawing a different, complete set of sprites, rendered from the rigged 3D Vanguard: each prop (the ready javelin, the spare javelins, the sword) hangs on a named socket (`llm-art-pipeline/docs/GEAR.md` section 3), a kit says which props are shown (GEAR.md section 5; `art/vanguard/gear/kits.py`), every action in every kit is rendered in 8 facings with a team-colour mask (`llm-art-pipeline/docs/SPRITES.md`), and a plugin swaps in the right set for the exact tagged unit (`llm-art-pipeline/docs/RUNTIME.md` section 2). The whole route is in "How our 2D units carry things (the 3D route)".

So 3, 2, 1 and 0 javelins mean four full sprite sets, which is why this part cannot be done by editing 2D images and stays with the author's 3D pipeline. Everything else in this section is static 2D work that fits xCara's Nano Banana skill.

### 6. Technical approach

Some terms used below:
- **Hook:** a callback the Script Extender runs when the game does something.
- **Global ID:** the game's unique number for a unit or building, unlike its reusable slot number.
- **Ledger:** the saved per-unit record of ammunition.

The prototype is `runtime/ordnance-depot`, BepInEx plugin `ByzantineOrdnance` 0.1.0 (net481). Its parts:

- **Building and placement.**
  - Today: SDK `GameMapperAPI.BeginPlacement(MAPPER_OIL_SMELTER)`. A placement Pre hook snapshots the existing building IDs, and the Post hook tags the single new Oil Smelter of that owner at that position and size (`src/OrdnanceRuntime.cs:88-121`).
  - Castle-area rule: reuse the game's own castle-area test (the one wall placement uses) rather than a home-made radius. Finding that test is the first task [unverified].
  - Refusing the click: refuse it in the placement Pre hook. Whether Pre can refuse a click (for example through `SkipOriginal`) must be verified [unverified]. APIShared `PlacementValidation` reads the effective placement arguments in Post (`SHCDE-APIShared/docs/THIRD_PARTY_GUIDE.md`, "Reading effective placement arguments"). It cannot veto anything.
- **Military-menu icon.** APIShared `BuildMenuAvailability` can only allow or veto existing mappers (`SHCDE-APIShared/docs/BUILD_MENU.md`). It cannot add an icon. A new icon needs build-menu injection, which the framework plan marks MOVE-UPSTREAM as FW-25 (`shcde-framework-plan/evidence/INTEGRATION_MATRIX_07089d1.md:164`). Until that exists, any local layout must be reversible and needs the contract test that AGENTS.md rule 4 requires for private UI access. xCara Core 1.0.0 already puts extra build buttons on one grid per page (`BuildMenuLayout`, CrynCara/CrusaderDE `xCara_Core/src/BuildMenuLayout.cs` lines 7-8 and 22) and adds variant buttons with `VariantUi` (`xCara_Core/README.md` lines 56-57). [Specified by Claude] Use that before a new local layout.
- **Arsenal flag.** v1 keeps the tag in the plugin's own save record. When the plugin moves onto APIShared, `BuildingStates` (per-building saved values, synchronised in multiplayer; `SHCDE-APIShared/docs/BUILDING_STATE.md`) is the natural home.
- **Panel and tooltip.**
  - Today the panel uses SDK `GameBuildingUIAPI.RegisterRecruitmentPanel("byzantine:imperial_arsenal", ...)` (`src/ArsenalUi.cs:24`), and the build button and troop strip are added through reflection into `MainViewModel.instance`. Reflection here means reading another program's private internals, with no contract test (review A9).
  - Replace both with APIShared `BuildingPanelSections` / `BuildingActions` (`docs/BUILDING_PANELS.md`; the actions exist since 0.73.0, and the installed APIShared is 0.84.0), plus `TooltipPresentation` (`docs/TOOLTIPS.md`).
- **Troop buttons.** Use APIShared own-troop action buttons (`ModApiClient.TryGetUnitHudPresentation`, then `IUnitHudActionButtonsCapability`). They are 35x35 and sit beside Control Groups. The consumer keeps its own multiplayer policy (`docs/API_CATALOG.md`, "Own-troop action buttons").
- **Unit identity.** The prototype reads Units' private `UnitPlacement.TryReadTag` by reflection and checks it against the native global ID, owner and base unit (`src/SupplyIdentityBridge.cs`). [Specified by Claude] Units should publish a small versioned public service ("exact tag, count, kit") so that no outside plugin reads private members.
- **Javelin gate** (keeps empty or held Vanguards from throwing):
  - Each simulation step, the Skirmisher cooldown field (`N00000206`, an unsigned 2-byte number at unit offset 0x44C) is held at 2 or more for empty or held Vanguards. This is guarded by a SHA-256 fingerprint of the native Skirmisher code (`src/CooldownContract.cs:10-20`; `src/OrdnanceRuntime.cs:286-288`).
  - A projectile-spawn Pre hook cancels a javelin as a last guard, and the Post hook counts one confirmed projectile by its global ID (`src/OrdnanceRuntime.cs:219-243`).
  - Still missing: guarding and counting the 0x27 type (A3); registering the AI-state tracker early enough (A4: subscribing alone does not install it); proving the order in which the game updates things (A5); and an accounting step that cannot lose a released javelin when Hold changes between Pre and Post (A7).
- **Fuel gate.** Units-side `ByzantineSupplyApi` (`MayFire` / `SpendFire` / `RefundRejectedFire`, `runtime/ordnance-depot/ByzantineSupplyApi.cs:24`) is called by the Fire stream code. With no provider registered, fire stays unlimited (line 6). Rule 33 says it must fail closed for tagged Siphoners instead. This bridge exists only in a staging copy built against old Units .60 (`README.md:35-41`) and has to be rebased onto the current Units.
- **Refill orders and trips.**
  - Today: `GameUnitManagerAPI.MoveToTile` to the Arsenal's native access tile. Arrival counts only when the unit stands exactly on that tile in AI state 11 (`src/OrdnanceRuntime.Arrival.cs:8-11`; `:274-285`). Any other player move cancels the refill (`OnMove`), and it times out after 2400 steps (`src/OrdnanceRuntime.cs:147-188`, `:277`).
  - New work: save the post tile when the unit is stationed, start the trip by itself at 0, and move back to the post afterwards (rules 25 to 27).
- **Payment.** `GamePlayerManagerAPI.GetGoodAmount` / `RemoveGood(STORED_PITCH_RAW, 1)`, checked before and after (`src/OrdnanceRuntime.cs:291-304`). The `uncertainPayments` latch must be cleared on map change (A8): today one failed payment blocks that player's refills in later maps too.
- **Save.** SE `ModSaveDataAPI` key `ByzantineOrdnance.ImperialArsenal.v1` (`src/OrdnanceRuntime.cs:22`, `:65-70`). Loading blocks supply until the next step checks the record against live units, Arsenals and projectiles. [Specified by Claude] Version 2 of the format adds the post tile and accepts a changed capacity.
  - Still missing: proof that loading waits until every unit's identity has been restored, and proper shutdown (A8).
- **AI.** The Byzantine AI controller (`runtime/ai`) has no Arsenal, javelin or fuel logic today (`ISSUES.md` S-DEPOT-03). It needs rules 31.1 to 31.6, applied only to exact tagged troops, while native AI behaviour stays unchanged.
- **Multiplayer.** Off in v1 (rule 35). If it is ever wanted, APIShared `BuildingStates` and its synchronised commands (Chores) are the route.
- **Diagnostics.**
  - The prototype logs `arsenal ...` lines but silently stops after 80 (`src/OrdnanceRuntime.cs:307`), which breaks `CONVENTIONS.md` section 9 ("a capped stream logs that it stopped").
  - Because the plugin writes per-unit state, it needs `BZSTAT` lines: a writer registry naming the 0x44C field, a counter line every 400 steps (javelins spent, refills, refused payments, trips) and fault lines, plus an offline log gate.
- **Framework-plan placement.** ORD-01 (mapper and panel use) is ADOPT-AFTER-UPSTREAM (FW-18, FW-23). ORD-02 (projectile and unit events, tick, save) is KEEP-LOCAL. ORD-03 (menu injection) is MOVE-UPSTREAM as FW-25 (`INTEGRATION_MATRIX_07089d1.md:162-164`).
- **Suggested work split [Specified by Claude, pending author confirmation; open decision 35]:**
  - xCara: the Arsenal plugin (building, placement check, panel, troop buttons, refills, trips, AI wiring) and all 2D art.
  - The author's side: the Units-side public identity, count and kit service, the 3D javelin kits, and the install gates (`AGENTS.md` non-negotiables).

### 7. Current state and the next three build steps

**Current state**
- **PROTOTYPE, not installed:** ByzantineOrdnance 0.1.0, disabled by default (`README.md:3`; `src/OrdnancePlugin.cs:21`). Its core passes offline checks only: 151, then 174, then 207 checks (`evidence/core_checks.log`; `README.md:101-103`, `:124-126`). Its native fixture passes 28 scenarios (`evidence/native_fixture_receipt.json`).
- **Known blockers in current source:**
  - wrong SDK dependency GUID: `ByzantineSdk` versus the real `byzantine.sdk` (A1; `src/OrdnancePlugin.cs:11`; `runtime/sdk/src/SdkPlugin.cs:25`);
  - the Vanguard limiter only runs if the Fire code is present (A2; `src/OrdnanceRuntime.cs:58-59`);
  - the 0x27 javelin type is not handled (A3);
  - no AI-state tracker (A4);
  - failure returns to unlimited ammunition (A6);
  - a hold-fire race can lose count of a released javelin (A7);
  - load readiness and shutdown are unproved (A8).
- **INSTALLED:**
  - Vanguards throw native unlimited, cooldown-based javelins (`AUDIT.md:10-11`; `runtime/balance/README.md:29-32`).
  - Fire Siphoners spray an unlimited stream. The author said it works, on Units 0.1.68 (`ISSUES.md` U-FIR-02, line 180).
  - The Garrison charges 350 gold + 1 raw pitch for a Siphoner (Garrison 0.5.5.4 and later).
- **NOT BUILT:** the automatic wall/tower trip, AI building and arming, the military-menu icon, the castle-area check, all Arsenal art, and the javelin count sprites.

**Next three build steps**
1. **Javelin limiter on its own.** Put the exact Vanguard count (start 0, cap 3, saved) beside the Units identity owner, independent of Fire and of any UI (review "Bounded next correction"). Fix A1, A3, A4, A6, A7 and A8, and switch between the two installed kits by count. Add Hold fire and Refill through APIShared troop buttons, with manual Refill at a tagged Oil Smelter. Then follow the normal review, ABI check, locked install and silent launch, and hand it to the author for in-game acceptance.
2. **The building proper.** Add the military-menu icon (xCara Core's `BuildMenuLayout` and `VariantUi`, FW-25, or a local layout with a contract test), the castle-area placement check, and the service-only decision (rule 6). Move the panel and tooltip to APIShared. Record the build cost from the game for the author. xCara makes the building tile, menu icon, panel art and command icons with Nano Banana.
3. **Automatic trips and AI arming.** Save the post, then build the trip to the Arsenal and back with its cancel cases (rule 25), and the AI rules 31.1 to 31.6, tested against Alexios's 6 Vanguards.

After these, Greek-fire fuel uses the same building once the Fire stream code passes `runtime/units/FIRE_RELEASE_QA.md` and the supply bridge has been rebased onto the current Units. In parallel, the author's 3D pipeline exports the 3/2/1/0 javelin kits.

### 8. Acceptance tests

Log lines refer to the plugin's BepInEx log (`arsenal ...` lines today, `BZSTAT` lines once added).

1. **Menu.** The Arsenal icon appears in the military buildings menu, and every existing military icon still works. Placing one logs `arsenal placed global=<id> owner=<p>`. Placing an ordinary Oil Smelter logs no tag line and that building never refills anyone.
2. **Castle area.** A click outside the castle-building area is refused, logs a refusal with its reason, creates no building and charges nothing (treasury read before and after).
3. **Empty start.** A Vanguard recruited at the Garrison shows 0 javelins and the sword kit. Engaged with enemy cavalry for 2 minutes, he throws no javelin attributed to his global ID and fights with the sword.
4. **Refill.** Refill sends him to the access tile and logs `arsenal refill global=<id> kind=Javelins depot=<id>`. The count reads 3 and the javelin kit shows. Ordering a refill when already full changes nothing.
5. **Three throws.** Against targets he throws exactly 3 javelins. The count goes 3, 2, 1, 0, and a fourth throw never happens. The kit changes to the sword only after the third throw animation ends.
6. **Ground throw.** A javelin thrown at the ground (type 0x27) is counted and is blocked at 0.
7. **Hold fire.** With Hold on, a Vanguard with enemies in range for 60 s throws nothing, his count is unchanged, and he still fights in melee. Hold survives save and load.
8. **Wall trip.** A Vanguard ordered onto a wall tile who empties walks to the Arsenal, refills and returns to the same tile. The logged post tile is the same before and after.
9. **Broken trip.** Destroying the Arsenal mid-trip ends the trip with no ammunition and he returns to his post empty. A player order mid-trip cancels the trip and clears the post.
10. **Save during refill.** Saving during a trip and loading logs `arsenal save reconciled: ... interrupted refill cancelled without grant`. No ammunition appears, and a posted empty unit sets off again.
11. **Untouched units.** Ordinary Bedouin Skirmishers and Arabian Fire Throwers in the same game keep native unlimited attacks.
12. **Fuel.**
    - A newly recruited Siphoner sprays 6 bursts, then stops, with no grenade fallback.
    - With 0 raw pitch, Refill is greyed out and no fuel is granted.
    - With 5 raw pitch, a refill leaves 4 in the Stockpile (read back) and a full tank.
    - The log shows the pitch amounts before and after.
13. **Wall Siphoner without pitch.** He stays at his post and shows "No pitch". When pitch arrives, he makes the trip and returns.
14. **AI.** In a skirmish against Alexios, the AI builds an Arsenal inside its castle area before its first Vanguard is recruited. Every AI Vanguard and Siphoner logs a refill before its first attack or wall order.
15. **Multiplayer.** In a multiplayer game the Arsenal icon is absent and no `arsenal` lines are logged.
16. **Failing closed.** With the ammunition provider forced to fail (test build), tagged Vanguards and Siphoners do not attack at range, a fault line is logged once followed by periodic `state=faulted` lines, and ordinary units are unaffected.
17. **Evidence.** The session log contains the BZSTAT writer-registry line for the 0x44C field and a counter line every 400 steps. The offline log gate passes on the author's preserved session (`CONVENTIONS.md` section 9).
18. **Mod removed.** Save with a tagged Arsenal and Vanguards holding javelins, load without the plugin, save again, then load with it. No crash; record whether the Arsenal tag returns (rule 38); every Vanguard's count is either restored or starts as in rule 11.

## Cheaper horse supply (Rouncy Stable) for Border Riders

**Status in one line:** the author's idea (2026-10-02, "I'm considering"), with no code and no art yet. Claude completed the design below because the author handed design gaps to Claude on 2026-12-10. Because tracking item U-BOR-05 says an undecided stable must not be built, the author should give a one-line yes to this section before coding starts. A fallback is defined in rule 16.

### 1. What it is and why it matters

The Border Rider is the Byzantine light horseman, recruited at the Imperial Garrison and carried by the native Horse Archer. Today it costs only gold, a spear and a bow, with no horse, so nothing in the economy limits how many the player can field. A **Rouncy Stable** gives light cavalry a supply chain of its own. The stable breeds a cheap light horse ("rouncy") at a steady rate and holds a few in reserve, and each Border Rider uses one up when recruited. This creates a real choice between two kinds of cavalry. Knights and Cataphracts stay on native stables, where each horse is tied to one living rider (4 per stable) and comes back when he dies. Border Riders are limited by how fast Rouncy Stables breed, not by how many riders are alive, so more stables means a faster stream of light cavalry. The rider also needs a spear and leather armour, so fielding light cavalry depends on the Poleturner and the Tanner. Through the Rawhide design, that leather comes from Hunters and the Butcher, so the livestock chain feeds the cavalry. This fits the author's direction: "they should be a bit more effort to get than horse archers" (Codex thread 01a0fa84, 2026-10-02 17:52 UTC; the balance proposal paraphrases it without a quote, shcde-byzantine-mod `runtime/BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md:37`, an untracked file). Native Horse Archers come from the Mercenary Post for gold alone (crusader-de-tweaker `Config/Core/StableTracking.cs:5-11`).

### 2. Production chain

| Step | Building | Worker | Input | Output | Stored where | Consumed by |
|---|---|---|---|---|---|---|
| 1 | Rouncy Stable (a native Stables building tagged as Rouncy) | none | nothing, only time | 1 light horse every 60 s at normal speed, while fewer than 4 are stored | Inside that stable, as a count kept per building. Not in the Stockpile, never carried. | Imperial Garrison, when a Border Rider is recruited |
| 2 | Native Poleturner, then Armoury | native | native | Spear | Armoury | Border Rider recruit (also Hoplite) |
| 3 | Native Tanner, then Armoury, supplied with Rawhide by Hunters and the Butcher (see the Rawhide section; shcde-byzantine-mod `docs/design/LIVESTOCK_ECONOMY.md:18-30`) | native | Rawhide or a cow | Leather armour | Armoury | Border Rider recruit (also Hoplite and Sentinel) |
| 4 | Imperial Garrison (a native Stone Barracks tagged as the Garrison, `runtime/garrison/src/GarrisonRecruitment.cs:144-146`) | none | 100 gold + 1 spear + 1 leather armour + 1 rouncy | One Border Rider, already mounted | none | The player's army |

### 3. Rules

1. [Author decision, idea stage] The author's words: "I'm considering making a distinct stable for them called a rouncy stable and renaming the existing one to destrier stable, making the rouncy one continue to produce horses at a constant rate up to a cap per stable even after horses are taken, making it a thing for light cavalry, however, all the other units will require native game supplies" (Codex thread 01a0fa84, 2026-10-02 16:32 UTC). shcde-byzantine-mod `DESIGN.md:213` and `:224-225` (working copy, not committed) record only that the Rouncy option is still open.
2. [Author decision] Heavy cavalry stays native. The Cataphract costs mace + medium armour + a native stable horse (`DESIGN.md:211`), and Knights are unchanged.
3. [Author decision] The author's latest Border Rider cost example is spear + leather. Whether a bow is also charged, and the horse rule, are left open (`DESIGN.md:201-205`, `:213`).
4. [Author decision] For balance comparisons only, a native stable horse counts as 80 gold. A native stable costs 400 gold and holds 4 horses, one Knight per horse (`DESIGN.md:218-223`).
5. [Specified by Claude] **The Border Rider uses the Rouncy Stable.** The author's open question, S-BALANCE-02 (`ISSUES.md:269`), offers three rules: Rouncy, native horse, or no horse with a higher fee. This picks Rouncy. Reason: it is the only option that gives the Border Rider a chain of its own, it matches the author's light versus heavy split, and it lowers the gold fee as they expected: "Depending on whether I end up making rouncy stables, we'll need more or less gold cost" (Codex thread 01a0fa84, 17:52 UTC).
6. [Specified by Claude] **Strict separation.** Knights and Cataphracts can never use a rouncy, and Border Riders can never use a native stable horse. Neither side falls back to the other. Reason: the author's "other units require native supplies". A fallback in either direction would blur both caps.
7. [Specified by Claude] **The building is a tagged native Stables.** The Rouncy Stable has its own build-menu button that starts native Stables placement and records the new building as Rouncy, the same way the Imperial Garrison button places a native Stone Barracks and records its ID (`runtime/garrison/src/GarrisonPlacementAction.cs:39-56`, `GarrisonIdentityStore.cs:43-47`). Reason: native placement, footprint, selection, damage and saving all come for free, so the mod avoids the full placement, ownership and save audit that a custom building needs (shcde-naval-mod `docs/COASTAL_STRUCTURES_AND_FISH.md:99-114`). Existing stables are never retagged.
8. [Specified by Claude] **Native horses are switched off on Rouncy stables.** On a Rouncy-tagged stable, every simulation tick the mod holds the native horse count (`r_TotalHorses`) at 0 and the native breeding timer (`r_HorseRechargeTimer`) at 0. The native stable therefore never offers a horse to a Knight or Cataphract, and the native code that picks a stable for a Knight (which is [unverified]) never needs to be found or patched. Rouncies are counted only in the mod's own per-stable value. The tag is refused, and the stable stays a plain native stable, if it already holds native horses or a linked rider when the tag would apply.
9. [Specified by Claude] **Breeding.** No worker, no input goods and no feed. A new stable starts at 0 horses. While it holds fewer than 4, it gains 1 rouncy after every 60 s of normal-speed game time. When it reaches 4, the count pauses and progress stays at 0, so a full stable does not bank time toward the next horse. Reason: the author asked for a constant rate up to a cap, and native stable horses need no feed (the native clock takes no goods; Serpens66 `UnitCosts/HorseLinkBehavior.md`, Disband section). With no worker, the stable takes no peasant from the campfire.
10. [Specified by Claude] **Storage.** Rouncies are a count kept per stable. They are never a Stockpile or Armoury good, are never carried by anyone, cannot be traded or sold at the Market, and do not appear in the native barracks horse counter.
11. [Specified by Claude, following the author's example] **Border Rider bill:** 100 gold + 1 spear + 1 leather armour + 1 rouncy. The bow is not charged as a separate item; its value is part of the fee, as in the 2026-10-02 proposal (`runtime/BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md:107-112`).
12. [Specified by Claude] **Which stable pays.** The horse comes from the recruiting player's Rouncy stable with the lowest building ID that holds at least 1, so every multiplayer peer picks the same stable.
13. [Specified by Claude] **Check and payment happen together**, copying the Garrison's existing Medium armour bill. The Border Rider offer is ready only if the player's total rouncy stock is at least 1 (the pattern in `GarrisonRecruitment.cs:150-155`). Exactly one rouncy is taken in the recruitment callback while the simulation lock is held (`GarrisonRecruitment.cs:169-184`). A native purchase that fails never reaches that callback, so no horse is taken.
14. [Specified by Claude] **Used up for good.** A rouncy does not come back when the rider dies, is disbanded or is lost in any other way. No stable link is written to the unit. Reason: "continue to produce horses even after horses are taken" means riders do not tie up stable capacity.
15. [Specified by Claude] **Losing the stable.** If a Rouncy stable is destroyed or demolished, its stored horses are lost. Riders already recruited are not affected. The game's normal building refund rules apply, and no horse is refunded.
16. [Specified by Claude] **Fallback if the author rejects the Rouncy Stable:** Border Rider = 140 gold + spear + leather, with no horse. This keeps the installed no-horse rule. Dropping the bow follows the author's latest example (spear + leather), but whether a bow is also charged is still open (rule 3), so that part waits for their answer (open decision 31). The native-horse variant (60 gold + the native horse flag) is not the fallback, because whether the horse flag works on the Archer payment row is [unverified] and no paid horse recruit has ever been logged (S-BALANCE-02).
17. [Specified by Claude] **Who can build it:** only the Byzantine lord. Correction: the Imperial Garrison button has no lord check today; it is shown whenever build screen 1 of the main HUD is open (`runtime/garrison/src/GarrisonBuildButton.cs:69-70` and `:107-110`). So the Rouncy button needs the one shared lord query, `TryIsByzantineLord` ("Later production mod", section 6.1), which the pastures and the Medium AI also use. While that query is not ready or cannot tell, the button stays hidden. Reason: the Garrison is the only consumer, so for any other faction the stable would be dead weight.
18. [Specified by Claude] **Which units use it:** the Border Rider only. The Mameluk (X-MAMELUKE-02) and later light cavalry can be added by the author's decision. The code keeps the list of paying unit keys so that adding one is a one-line change.
19. [Specified by Claude] **No "Destrier Stable" rename in the first build.** Renaming would change the native stable's name for every faction. The Rouncy Stable's own name and tooltip are enough: "Breeds light horses for Border Riders. Knights cannot use them." A rename shown only to the Byzantine lord can be added later if the author wants it.
20. [Specified by Claude] **AI.** The Byzantine AI lords do not exist yet (`ISSUES.md:557`, L-03). Until they do, no AI builds or uses Rouncy Stables, and any AI Border Rider request is refused because its stock is always 0. When L-03 is built, the AI rule is: build 1 Rouncy Stable after the Garrison once Border Riders are in its troop plan, with a maximum of 2.
21. [Specified by Claude] **UI.** The Garrison's Border Rider button shows "Light horses: n", the total across the player's stables. When n is 0 the button is disabled with the reason "Needs a light horse from a Rouncy Stable". The Rouncy Stable's tooltip or panel shows "Light horses n / 4, next in m:ss".
22. [Specified by Claude] **Guard against other mods.** If a Rouncy stable ever shows native horses, a linked rider or a native timer it did not set (for example from Serpens's ExtraFeatures, UnitCosts or CrusaderDETweaker StableTracking, none of which is installed today), those horses never count as rouncies. The native count is reset to 0 only when no rider slot is linked, and a conflict line is logged.
23. [Current build] The installed Border Rider bill is 140 gold + spear + bow, with no horse (`runtime/garrison/src/GarrisonRecruitment.cs:110-111`; Garrison 0.5.5.5, receipt 20261203-220043, `CURRENT_STATUS.md:17`). It does not match rule 11 or the author's example.
24. [Specified by Claude] **Multiplayer.** Version 1 is single player only. In a multiplayer game the Rouncy button is hidden, no stable is tagged, and the Border Rider keeps the bill he had before the Rouncy change (today 140 gold + spear + bow, rule 23), so the unit stays recruitable.
25. [Specified by Claude] **Mod removed, or a save re-saved without it.** A Rouncy Stable is a tagged native Stables, so without the plugin it is an ordinary stable that breeds native horses for Knights and Cataphracts, and its saved rouncy stock is ignored. When the plugin is loaded again, a stable whose `BuildingStates` mark survived is a Rouncy Stable again; rule 8 resets its native horses to 0 only if no rider is linked (rule 22). Whether a save written without the plugin keeps the mark is [unverified] (test 13).

### 4. Numbers

| Number | Value | Kind | Test that confirms it |
|---|---|---|---|
| Native stable cost | 400 gold | Author (`DESIGN.md:218-223`) | none |
| Native stable horse slots | 4 | Author, plus Serpens's static reading of the native code (`UnitCosts/HorseLinkBehavior.md`: it breeds only while the count is below 4) | none |
| Native horse comparison value | 80 gold | Author | none |
| Native breeding clock | timer passes 550 (0x226) stable updates, then +1 horse | Static reading of the native code (Serpens). Seconds [unverified] | Log a native stable's horse count and the map tick at normal speed, and record the seconds per horse |
| Rouncy Stable build cost | the native stable's cost (400 gold) in the first build | Claude. The proposal's 200 gold stays a later target. | The APIShared construction-cost services price a whole construction entry, not one tagged building ("aliases sharing a construction entry share configuration", SHCDE-APIShared origin/develop `docs/HUMAN_CONSTRUCTION_COSTS.md`), so a cheaper price would make every stable cheaper. Revisit only if a per-tag cost route appears. |
| Rouncy Stable workers | 0 | Claude | The building panel shows no worker, and the peasant count does not drop when it is placed |
| Stored-horse cap | 4 per stable | The proposal's experimental values, "not confirmed author rules" (proposal `:313-326`), adopted by Claude as starting values | 20-minute normal-speed skirmish: one stable supplies at most 4 + 20 = 24 riders. If light cavalry floods too easily, lower the cap to 2 before changing the fee |
| Breeding interval | 60 s of normal-speed game time | The proposal's experimental values, "not confirmed author rules" (proposal `:313-326`), adopted by Claude as starting values | Measure map ticks per 60 s at normal speed (APIShared `SimulationClock`) and set the interval in ticks. Log timestamps of 0 to 4 in about 240 s |
| Starting stock | 0 | Claude | The log shows stock 0 at placement and 1 after about 60 s |
| Border Rider gold fee | 100 | Claude starting value (proposal `:119`) | Author play test: with one Rouncy Stable, Border Riders should feel harder to mass than Horse Archers but steadier than Knights |
| Border Rider goods | 1 spear + 1 leather armour | Author's example | Recruit log: exactly one of each taken |
| Bow | not charged (counted in the fee). If the author wants it charged, add the bow and lower the fee by 31 | Claude, following proposal `:110-112` | none |
| Rouncy comparison value | 40 gold | Claude starting value (proposal `:108`) | Total check: 100 + 20 (spear) + 25 (leather) + 40 = 185 gold-equivalent |
| Item market values | spear 20, leather 25, bow 31 per item | Measured against the installed native buy table on 2026-10-02 (`runtime/BYZANTINE_BALANCE_CANDIDATE.md:233-240`) | none |
| Horse Archer comparison | 80 | Proposal value (`:119`), not measured in game | none |
| Rouncy market price | none, cannot be traded | Claude | The Market shows no rouncy row |
| Fallback fees | 140 with no horse; 60 with a native horse | Proposal `:119-121` | Only if rule 16 applies |

### 5. Art and animation needed

**What exists:** nothing for the stable. The horse the rider sits on is the Cataphract's horse body, shared by both units (author, 2026-09-30, `DESIGN.md`, "Shared Border Rider / Cataphract horse"). Six coats are 3D-approved (`art/border_rider/review/horse_coats_r140/AUTHOR_APPROVAL_2026-10-09.json`). That horse belongs to the Border Rider unit work (U-BOR-04 and U-BOR-06), not to this resource.

**What is missing.** All of it is static 2D, so xCara can make it with the `shc-nanobanana-assets` skill (shcde-byzantine-mod `art/2D_ASSETS.md`):

1. **Rouncy Stable building tile** at the native Stables footprint, which xCara should read from the game. It should be smaller in feel and plainer than the native stable so the two read as light versus heavy. Make **5 states** (empty, then 1, 2, 3 and 4 horses in the pen), shown by stock the way Stockpile piles show fill stages. To match the breed the rider uses, use the approved coat renders in `art/border_rider/review/horse_coats_r140/` as reference images for the pen horses. The skill lists no Stables template (`references/formats.md` lines 38-42), so measure it first: tile file, frame and tile count, at 64 x 32 px per tile (line 29), lit from the upper right (line 90).
2. **Build-menu button** for the Rouncy Stable, from a native button template: sources are about 121 to 157 px wide, shown 58 px high in a slot of about 70 px (`references/formats.md` lines 77-78 and 82-86).
3. **Small light-horse icon** for the "Light horses: n" count on the Garrison's Border Rider button and on the stable panel. The skill's icon format is 100 x 100 px with the object 60 to 80 px plus a hover copy (`references/formats.md` line 76); the count on the button may need a smaller size, measured from the Garrison button.
4. **Covering the native look.** The base is a native Stables, which has its own animation, `anim_stables` (SHCDE-APIShared origin/develop `docs/LORD_GRAPHIC_VARIANTS.md:152`). Draw the new tile over it the way the Garrison covers its Stone Barracks (`runtime/garrison/src/BuildingArtOverlay.cs`). Whether the native stable draws horses from its own horse count is [unverified]. If it does, rule 8 keeps that count at 0, so no native horses should appear. Check this in the first live test.

**3D route: not needed.** Horses are never hauled. The recruit leaves the Garrison already mounted, as Cataphracts do with native horses. Static pen horses are enough for the first build. Animated grazing horses would need sprite frames from the 3D horse through the llm-art-pipeline process; that is optional later work, not part of this spec.

### 6. Technical approach

- **Where the code lives.** A small provider plugin (working name `ByzantineRouncy`) owns the stables and the stock. It exposes `RouncyHorseApi.Stock(playerId)` and `ConsumeReserved(playerId, unitKey, unitGlobalId)`. The Garrison reaches it through a `RouncyHorseBridge`, a copy of `runtime/garrison/src/MediumArmorBridge.cs:8-29`, which finds `Stock` and `ConsumeReserved` by name. This keeps the Garrison's bill code the same for Medium armour and rouncies, and the stable can be tested on its own.
- **Placement and tag.** A build button and placement action copied from `GarrisonBuildButton.cs` and `GarrisonPlacementAction.cs` start native Stables placement (the exact native placement-tool name, the "mapper" enum, is [unverified]). When placement succeeds, the owner sets the tag.
- **Per-stable state and saving.** Use SHCDE-APIShared `BuildingStates` (origin/develop `docs/BUILDING_STATE.md`), a per-building value table that APIShared syncs and saves. Register one table on `STRUCT_STABLES` with three values: `rouncy` (the tag, OwnerRequest access, meaning the owner asks and APIShared syncs it to every peer), and `stock` and `progress` (Simulation access, written only by the tick code). APIShared saves the table as a versioned record and clears it for new buildings, so a destroyed stable's horses disappear with it (rule 15). Register the same table on every peer and call `TryRegisterMultiplayerResync`.
- **Clock.** Use APIShared `SimulationTickEvents.TryRegister` and `SimulationClock` (origin/develop `docs/API_CATALOG.md:139-151`), a callback on every simulation tick using the saved map tick. Each tick, for each Rouncy stable in ascending building ID: (a) hold `r_HorseRechargeTimer` and `r_TotalHorses` at 0 (rule 8), applying rule 22 if a rider slot is linked; (b) if stock is below 4, add to progress, and when progress reaches the measured 60-s interval, add 1 to stock and reset progress. The native fields are named, not unnamed reverse-engineered members (shcde-script-extender `src/SHCDESE.BepInEx/Interop/GameBuilding.cs:204-241`: `r_TotalHorses` at 0x297, `r_HorseRechargeTimer` at 0x29A, `r_UsedHorses` at 0x2A7). Those offsets come from the SE 2.12-2.14 fork and must be re-checked against the installed SE 2.15.2.
- **Why the mod uses its own clock.** Letting the native timer breed a horse and then moving it into stock would leave a window between ticks where a Knight purchase might take it. Whether purchases can run between the native stable update and the mod's tick callback is [unverified]. Holding the native count at 0 removes that window.
- **Recruitment.** Change the Border Rider entry in `GarrisonRecruitment.cs:110-111` to gold 100 + `STORED_SPEARS` + `STORED_LEATHER_ARMOUR`. Do **not** add `_SE_REQUIRE_HORSE`: the SDK would then require a native stable link (`runtime/sdk/src/Api/GameRecruitmentAPI.cs:281-289`). Add `UsesRouncy` beside `UsesMedium`. Extend `OfferReady` with `RouncyHorseBridge.Stock(player) > 0`, and in `OnReserved`, under `GameSimulationAPI.SyncRoot`, call `Consume` and throw if it fails, exactly as for Medium. Add `RouncyHorsePaid` and `RouncyStableGlobalId` to `GarrisonRecruitmentReceipt`. The provider keeps a set of the unit global IDs it has already charged, so a repeated callback or a reload can never take two horses for one rider.
- **Multiplayer.** The tag reaches every peer through the BuildingStates OwnerRequest path. Stock and progress change only in the tick callback and in `OnReserved`, both on the simulation, in a fixed building order. One known gap: `OfferReady` reads the local player's stock, as the Medium check does (`GarrisonRecruitment.cs:150-155`). It must be proven correct, or given the requesting player, before multiplayer is supported.
- **Logging and evidence.** Write one log line each for tag applied or refused, horse bred, horse consumed (with player, stable, unit and remaining stock), offer refused, and foreign writer. Follow the evidence discipline of shcde-byzantine-mod `CONVENTIONS.md` section 9 and ship a log gate that checks these lines.
- **Installation rules** (shcde-byzantine-mod `AGENTS.md`): install only from a commit, with a receipt, under the install lock, then run AbiCheck. A silent background launch is verified before the author tests.

### 7. Current state and the next three build steps

**Current state:** idea only. There is no Rouncy code, tag or art in any repository (no "rouncy" match in shcde-byzantine-mod runtime sources, art/buildings, shcde-naval-mod or SHCDE-APIShared docs). The author's Rouncy and 80-gold records exist only in the uncommitted `DESIGN.md` and the untracked `runtime/BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md` (git status 2026-12-10: `MM` and `??`). The roster-balance install explicitly leaves the Rouncy stable out (`runtime/roster-balance/installed.json:40`). U-BOR-05 and S-BALANCE-02 are open (`ISSUES.md:114`, `:269`). The native horse payment path that the Cataphract uses is installed, but no paid horse recruit has been logged.

**Next three steps:**
1. **Get the yes and secure the records.** The author confirms rules 5, 11 and 14 and the starting numbers, or chooses the rule 16 fallback. The owner of `DESIGN.md` and the proposal commits them so the record cannot be lost. If the author drops the bow (rule 3, still open), change the installed Border Rider bill to spear + leather; otherwise keep the bow until they answer.
2. **Build and measure the stable offline.** Build the `ByzantineRouncy` provider: BuildingStates table, tag on placement, tick clock, stock API, logging. Add a self-test that places a Rouncy stable in a background launch, measures map ticks per normal-speed minute, confirms the native horse count stays at 0, and records how a native stable starts (with 0 or 4 horses).
3. **Wire the bill and the art, then hand to the author.** Add `UsesRouncy`, fee 100, receipt fields and the button count and refusal text to the Garrison. xCara supplies the 5-state tile, the button and the icon. Install with a receipt and AbiCheck, then hand the author a play test.

### 8. Acceptance tests

1. **Placement:** placing a Rouncy Stable logs "tag applied" with stock 0, native horse count 0 and no linked slots, and gold falls by the native stable cost.
2. **Breeding:** at normal speed, stock goes from 0 to 1 at about 60 s and reaches 4 by about 240 s. It stays at 4 for 5 more minutes, with no breed lines logged while full.
3. **Native separation:** with only Rouncy stables, all full, hiring a Knight at the European barracks or a Cataphract at the Garrison is refused for having no horse. With one native stable added, the Knight links to the native stable, and the Rouncy stable's native horse count stays 0 in every logged tick.
4. **Recruit:** with stock 1, recruiting a Border Rider takes exactly 100 gold, 1 spear, 1 leather armour and 1 rouncy, takes no bow, and the receipt shows `RouncyHorsePaid=1` with the stable's ID.
5. **Refusal:** with stock 0, the button is disabled with "Needs a light horse from a Rouncy Stable", and no gold or goods are taken.
6. **Order:** with two stables holding 1 horse each, the first recruit takes from the lower building ID.
7. **Used up:** killing or disbanding a Border Rider leaves every stable's stock unchanged, and the unit has no stable link.
8. **Loss:** destroying a stable that holds 3 horses removes them. Existing Border Riders are unaffected, and a new stable on the same spot starts at 0.
9. **Save and load:** saving at stock 2 with about 30 s of progress and loading gives the same stock and progress. Loading does not charge any rider again.
10. **AI:** in a skirmish with native AI, no AI stable is tagged Rouncy, and no AI receipt shows a rouncy payment.
11. **Multiplayer:** in a multiplayer game the Rouncy button is hidden, no stable is tagged, no rouncy log lines appear, and the Border Rider recruits with his pre-Rouncy bill (rule 24).
12. **Install health:** AbiCheck reports no broken plugin after install, and the log gate finds every evidence line from section 6.
13. **Mod removed:** save with a Rouncy stable holding 2 horses, load without the plugin, save again, then load with it. No crash; record whether the stable is a Rouncy Stable again (rule 25), and no Knight's horse disappears when the native count is reset.

## Later production mod (custom production for all unit types)

**Status:** the author had this idea on 2026-09-24. There is no code, repository or work item for it yet (searched 2026-12-10), so this section is the buildable specification. All paths are relative to the named repository.

### 1. What it is and why it matters

The production mod lets a player's choice of lord decide how troops are paid for. Under a Byzantine lord, the eight Imperial Garrison units take their weapons and armour from that player's own Armory, and the European Barracks troops (Archer to Knight) cost gold only. Under any other lord it is the other way round: Garrison units cost gold only and the Barracks stay vanilla. So the lord pick becomes an economic plan. A Byzantine player gets full value from Fletchers, Poleturners, Blacksmiths, Armourers and Tanners, because a home-made spear costs one wood (about 4 gold at the default market price) while the gold-only route charges about 20 gold for the spear. Foreign troops are always available, but only as expensive "mercenaries". This is the same trade, convenience for gold, that Stronghold Crusader already makes between Barracks troops (weapons plus a small fee) and Arabian mercenaries (gold only). Phase 1 adds no new buildings, workers or animated sprites. An optional phase 2 adds axes and javelins as real Armory goods.

### 2. Production chain

| Building (all existing) | Worker | Input per batch | Output | Stored in | Consumer under a Byzantine lord | Consumer under any other lord |
|---|---|---|---|---|---|---|
| Fletcher | native Fletcher | 2 wood (bows) or 3 wood (crossbows) | bows, crossbows | Armory | Sentinel, Border Rider (bows) | native Barracks units whose live bill names the good, for example Archer (bows) |
| Poleturner | native Poleturner | 1 wood (spears) or 2 wood (pikes) | spears, pikes (pikes drawn as a true pike for a Byzantine lord) | Armory | Hoplite, Border Rider (spears); pikes have no consumer and are a Market good only (rule 14) | native bill |
| Blacksmith | native Blacksmith | 1 iron | maces or swords | Armory | Cataphract (mace); Vanguard, Icon Bearer (sword) | native bill, for example Knight (swords) |
| Armourer | native Armourer | 1 iron | metal armour; the Byzantine Armourer can switch to Medium armour, 2 suits per iron | Armory (Medium on its own ledger) | Cataphract, Icon Bearer (Medium); metal armour: none | native bill, for example Knight (metal armour) |
| Tanner | native Tanner | cow hides (1 per suit; a cow gives 3) | leather armour | Armory | Hoplite, Sentinel | native bill |
| Stockpile | none | raw pitch | none | Stockpile | Fire Siphoner | Fire Siphoner |
| Stables | none | horses | none | stable slot | Cataphract | Cataphract, Knight |
| Phase 2, off by default: Blacksmith "Axes" recipe | native Blacksmith | 1 iron | 1 axe (custom good) | Armory | Varangian (1 axe each) | nobody (Varangian stays gold only) |
| Phase 2, off by default: Poleturner "Javelins" recipe | native Poleturner | 1 wood | 3 javelins (custom good) | Armory | Vanguard refills at the Imperial Arsenal | nobody (refills stay unlimited) |

Sources: workshop inputs, SHCDE-APIShared `docs/WEAPON_PRODUCTION.md` (origin/main, "Ingredient cost per charge", lines 49-58). Medium yield, shcde-byzantine-mod `runtime/economy/ADDING_GOODS.md` lines 116-120. Garrison bills, shcde-byzantine-mod `runtime/garrison/src/GarrisonRecruitment.cs` (the `Entries` table, about lines 100-120). Knight and Archer bills, crusader-de-tweaker `CONFIGURATION_GUIDE.md` lines 404-418. Other native Barracks bills are read from the running game, because CrusaderDETweaker can change them. Leather armour is where this mod meets the Rawhide and Tanner chain described in its own section.

Note: the installed Garrison bills differ from the cost table in shcde-byzantine-mod `DESIGN.md` (lines 206-216) in two places. The Sentinel is installed as 20 gold + bow + leather, while the design says bow + gold. The Border Rider is installed as 140 gold + spear + bow, while the author's latest example is spear + leather. This mod converts whatever bill the Garrison offers at the moment of purchase, so it does not need to settle the difference.

### 3. Rules

**Scope**

1. [Author decision] A later, separate mod adding "custom production for ALL unit types, with new economic buildings". The weapon-based cost decisions are parked in it "until then" (shcde-byzantine-mod `DESIGN.md` section "Later: production mod", lines 388-391). It is outside the current roster work (`ISSUES.md` row X-03: "Later, separate scope").
2. [Specified by Claude] In phase 1, "all unit types" means the 8 Garrison units and the 7 European Barracks units. These are the units the native European purchase routine handles (payment IDs 22-28, stronghold-static-preview `RECRUITMENT.md` line 53). Arabian mercenaries, Bedouin units, engineers, siege engines and the Javelineer stay vanilla; the Javelineer has been out since 2026-09-24 (`DESIGN.md` line 285). Reason: these are the only units the parked rules name, and Arabian mercenaries already cost gold only under every lord (crusader-de-tweaker `CONFIGURATION_GUIDE.md`, WeaponType: "gold-only hire, like the Arabian mercenaries").
3. [Specified by Claude] Phase 1 adds no new buildings and no new worker types. The idea mentions new economic buildings (`DESIGN.md` line 390) but names none. Reasons: the lord-aware bill does not need any; every new building or worker needs animated sprites, which need the 3D-to-sprite route; and the economic buildings the author approved later (pastures, Butcher, Fishery, Dock) already live in the main mod and the naval mod.

**Who pays what**

4. [Author decision] With a Byzantine lord selected, Byzantine troops need Armory weapons and Crusader troops cost gold. Otherwise Byzantine troops cost gold. The rule needs the game to report which lord a player chose (`DESIGN.md` lines 394-395; commit e44926b37).
5. [Author decision] Between them, the units should use the Crusader Armory weapons, and some may cost gold only (`DESIGN.md` line 393). The Varangian costs gold only for every loadout (line 215). No Garrison unit needs metal armour, and no Byzantine unit uses crossbows or swords, except the swords of the Icon Bearer and the Vanguard (lines 194-199).
6. [Current build] The installed Garrison charges its goods bill to every lord and has no lord input (`GarrisonRecruitment.cs` `Entries` table; Garrison 0.5.5.5 installed 2026-12-03, `CURRENT_STATUS.md` line 17).
7. [Specified by Claude] The main mod keeps that fixed bill until this mod is installed. Reason: the author parked lord-dependent costs "until then" (`DESIGN.md` line 391), and the main mod cannot apply the rule without the lord record this mod adds.
8. [Specified by Claude] Gold-only conversion: each waived Armory good is replaced by its live Market buy price per item, rounded up, times a premium (default 1.0). The base gold fee stays. The conversion is worked out from the bill the Garrison or Barracks offers at that moment, never from a copied table, so CrusaderDETweaker price or cost overrides and later Garrison bill changes carry through. No Market building is needed: as with mercenaries, the price is only a reference.
9. [Specified by Claude] Stable horses and raw pitch stay in every bill under every lord. Reason: a horse is a stable slot the mounted unit occupies (crusader-de-tweaker `CONFIGURATION_GUIDE.md`, RequiresHorse), and the author values it at 80 gold only for comparisons, never as a charge (`DESIGN.md` lines 218-225). Pitch is a Stockpile raw material, not an Armory weapon, so the weapon rule does not cover it.
10. [Specified by Claude] A goods bill never turns into a gold charge on its own. If a Byzantine-lord player has no spear, the Hoplite button is disabled and the game does not buy the spear for them. Reason: Barracks recruiting already works this way, and it keeps the economic pull toward the workshops.
11. [Specified by Claude] Lord status is decided once per player per mission and saved. A human player counts as Byzantine when ByzantinePreview has tagged that player's Lord unit by its exact global ID. An AI slot counts when it is AI-controlled and registered under one of the four exact Byzantine custom-lord keys (shcde-byzantine-mod `runtime/preview/LORD_APPEARANCE.md` lines 16-21 and 69-92). The first such reading after the first Lord is created is frozen: a later Options change, the Lord's death or loading the save on a PC with another preference changes nothing. Until a status exists the player counts as "unknown", and every bill falls back to today's behaviour.
12. [Specified by Claude] Bills apply per purchase. Each unit in a bulk order is checked again, and the order stops at the first unit the player cannot pay for. This is the pattern the Medium route uses (`ADDING_GOODS.md` lines 170-185).

**Goods and art**

13. [Author decision] Only when a Byzantine lord is selected, the Armory's halberd-style pike item is shown as a true pike. It is the same goods item with new art: "a big change, judged worth it" (`DESIGN.md` lines 396-397; commit f3a01d6e3).
14. [Specified by Claude] Under a Byzantine lord nothing consumes pikes. The Hoplite pays a spear (firm author decision, 2026-09-26), and Crusader Pikemen cost gold only for that lord. The Poleturner keeps its pike recipe, and pikes stay a Market good for that player. Because the true-pike art is then cosmetic, it is the last item in phase 1. Letting the Hoplite pay a pike instead of a spear would change a firm author decision, so that stays the author's call.
15. [Specified by Claude] Where the true pike shows: in Armory racks owned by a Byzantine-lord player (everyone who looks at that Armory sees pikes), and in goods icons when the local player is a Byzantine lord. Unit sprites and the Poleturner's carry and workshop frames stay native in phase 1. No global sprite override, because that would change the item for every lord.
16. [Author decision] There is no javelin good and no axe good (`DESIGN.md` line 398). Vanguards get javelins only at the Imperial Arsenal, which hands them out without limit (lines 350-356).
17. [Author decision] Static 2D art comes from the shc-nanobanana-assets skill. Game sprites are templates only and never ship. Before a paid batch, state the image count and price and wait for a yes (shcde-byzantine-mod `art/2D_ASSETS.md` lines 3-41).

**AI, multiplayer, saves, packaging**

18. [Specified by Claude] AI lords follow the same rule. The Byzantine AI planner gets its Garrison quotes from the same bill provider as the human interface. If a native AI Barracks purchase cannot be given a temporary bill (see section 6.5), Byzantine AI lords keep the vanilla Barracks bills and the mod logs that once per mission.
19. [Specified by Claude] In real multiplayer the mod stays inactive and logs it: the Garrison uses its fixed bill and the Barracks stay vanilla for everyone. Reason: the lord choice is not synchronized between PCs (`LORD_APPEARANCE.md` lines 164-169), so any lord-dependent bill would desync. Skirmish and editor games do not count as multiplayer here. The test must not use the "networked environment" flag, which is true even in skirmish (`LORD_APPEARANCE.md` line 3).
20. [Specified by Claude] Removing the mod returns the Garrison to its fixed bill and the Barracks to vanilla. Saved lord records stay in the save for a later reinstall. Phase 2 goods must go through APIShared NativeStorage's "retire one saved good" path before the mod is removed (SHCDE-APIShared origin/develop `docs/NATIVE_STORAGE.md`, retirement section).
21. [Specified by Claude] Popularity, food, ale and housing are untouched. The mod only changes which goods and how much gold pay for troops.
22. [Specified by Claude] Packaging: a separate BepInEx plugin (a code add-on the game's mod loader runs) with its own GUID. It depends on APIShared, ByzantinePreview (for the lord status) and the Garrison (for the bill-provider hook). The Workshop title follows the SHCDE convention "[SE] Name". "Byzantine Production" is a working name until the author picks one.

**Phase 2 (optional, off by default)**

23. [Specified by Claude] Two config switches, both false by default and turned on only by the author. This is Claude's proposal, not the author's: their parked note says Javelineer and Varangian have no matching armoury item ("no javelins, no axes", `DESIGN.md` line 398), and each switch also overrides a later author decision:
    - Axes: a Blacksmith "Axes" recipe. Under a Byzantine lord every Varangian costs 1 axe plus a reduced gold fee (this overrides "gold only", 2026-10-02). Every Varangian costs one axe whatever his loadout. The loadout follows a random rotation (`DESIGN.md` line 271), and a fixed bill keeps the shown price from changing between clicks.
    - Javelins: a Poleturner "Javelins" recipe. Under a Byzantine lord, an Arsenal refill takes the missing javelins from that player's Armory and refills only what is in stock (this overrides "without limit", 2026-09-26). Other lords keep unlimited refills.
24. [Specified by Claude] Phase 2 goods follow the template workshop's mission and map-editor restrictions (SHCDE-APIShared origin/develop `docs/WEAPON_PRODUCTION.md`: "Map restrictions follow the work template"). Never inherit another good's restriction silently (`ADDING_GOODS.md` lines 23-25). They trade in lots of 5, or 25 with Shift, like Medium (`ADDING_GOODS.md` lines 15-22).

### 4. Numbers

**4a. Gold value of a waived good** (premium 1.0)

| Good | Default Market buy / sell (measured) | Gold value per item (Claude's reading) |
|---|---|---|
| Spears | 100 / 50 | 20 |
| Pikes | 180 / 90 | 36 |
| Bows | 155 / 75 | 31 |
| Crossbows | 290 / 150 | 58 |
| Maces | 290 / 150 | 58 |
| Swords | 290 / 150 | 58 |
| Leather armour | 125 / 60 | 25 |
| Metal armour | 290 / 150 | 58 |
| Medium armour | 30 / 15 per item [Current build] | 30 |
| For comparison: wood, iron | 20 / 5 and 225 / 115 | 4 per wood, 45 per iron |

The measured prices are the defaults CrusaderDETweaker captured from a live game (crusader-de-tweaker `Config/Toml/ConfigGenerator.cs` lines 404-425). The Medium price is in `ADDING_GOODS.md` lines 21-22. [unverified] Claude reads the measured column as the price of the Market's 5-item lot: Medium's 30-gold item price shows as 150 on its five-unit button, and Medium is meant to sit between leather and metal armour. The Tweaker's own comment calls them per-unit prices. **Confirming test:** in the installed game, read the Market's buy button for spears. If 5 spears cost 100, the right-hand column holds. If they cost 500, use the left column per item and work out 4b again. In code, always read the live price, never these constants.

**4b. Garrison bills**

| Unit | Bill today for every lord [Current build] | Byzantine lord [Current build bill, kept until the author rules; see the notes below] | Other lord, gold only [Claude, premium 1.0] |
|---|---|---|---|
| Hoplite | 50 gold + spear + leather | unchanged | 95 gold |
| Sentinel | 20 + bow + leather | unchanged | 76 |
| Vanguard | 80 + sword | unchanged | 138 |
| Border Rider | 140 + spear + bow | unchanged | 191 |
| Cataphract | 45 + mace + Medium + stable horse | unchanged | 133 + stable horse |
| Varangian | 250 | unchanged | 250 |
| Icon Bearer | 180 + sword + Medium | unchanged | 268 |
| Fire Siphoner | 350 + raw pitch | unchanged | 350 + raw pitch |

Notes on the Byzantine column. The goods follow the author's latest decisions where they made them (`DESIGN.md` lines 201-216). Two rows are not theirs: the Sentinel's installed bill is 20 gold + bow + leather (`GarrisonRecruitment.cs` lines 106-107), while their rule is "Bow + gold" (`DESIGN.md` line 212); the Border Rider's installed bill is spear + bow, while their latest example is spear + leather and the bow charge and the horse rule are open (`DESIGN.md` lines 203-205 and 213; Rouncy rule 3). Until they rule, the column keeps the installed bills.

**4c. Barracks units under a Byzantine lord** [Specified by Claude, premium 1.0]

- Archer: vanilla 12 gold + bow (crusader-de-tweaker `CONFIGURATION_GUIDE.md` line 417) becomes 43 gold.
- Knight: vanilla 40 gold + sword + metal armour + horse (lines 404-410) becomes 156 gold + horse.
- The other five units are worked out live from their native bill at the moment of purchase.

**4d. Production, capacity and phase 2**

| Value | Number | Tag and source |
|---|---|---|
| Wood and iron carried per trip | 1 | Documented: APIShared origin/main `docs/WEAPON_PRODUCTION.md` line 57 |
| Hides per cow | 3 | Documented: same file, line 57 |
| Recipe options per workshop | 4, shared by every APIShared recipe mod | Documented: same file, lines 5-6 and 62-71 |
| Medium yield | 2 suits per iron (the observed 3-suit trip is 2 plus the native bonus) | Current build: `ADDING_GOODS.md` lines 116-120 |
| Suits shown per Armory rack | 16 | Current build: `ADDING_GOODS.md` line 131 |
| Vanguard javelins | 3 | Author 2026-09-26: `DESIGN.md` line 297; `runtime/ordnance-depot/README.md` lines 21-23 |
| Horse value | 80 gold, comparison only | Author 2026-10-02: `DESIGN.md` lines 218-225 |
| Premium | 1.0, config range 0.5 to 3.0 | Claude starting value |
| Axe recipe | 1 iron makes 1 axe, mace template, template work time | Claude: same input as a mace or sword |
| Axe price | 58 buy / 30 sell per item (lot 290 / 150) | Claude: same as mace and sword |
| Varangian bill, Byzantine lord, phase 2 | 192 gold + 1 axe | Claude: 250 minus the axe's 58, so the total value is unchanged |
| Javelin recipe | 1 wood makes 3 javelins, spear template, template work time | Claude: 3 is one full Vanguard refill |
| Javelin price | 7 buy / 4 sell per item (lot 35 / 20) | Claude: a third of a spear (20 / 10), rounded up |

**Tests that should confirm Claude's starting values**

- Premium: play the same map against one AI for 30 minutes, once as a Byzantine lord and once as a Crusader lord. Log how many Garrison units each fielded and the gold each spent. Raise the premium if the gold-only lord fields more Garrison units than the Byzantine lord. Lower it if the gold-only lord, with 2,000 or more gold banked, cannot afford any. The author judges the feel.
- Axe and javelin prices: with phase 2 on, check that a Blacksmith on Axes produces one axe per iron delivered. The author then accepts or adjusts the 192 + axe Varangian. If players buy javelins at the Market instead of making them, raise the javelin price.

### 5. Art and animation needed

**What exists**
- Native art for every native good.
- Medium armour: an approved GUI icon (R3), rack art (R4) and a static carry look (R3) (shcde-byzantine-mod `art/medium_armor/README.md` lines 1-13). In Armory racks, Medium reuses native GM28 frames 161-176, but only inside a checked Armory animation (`ADDING_GOODS.md` lines 135-151).
- A 3D-on-2D carry precedent: the author's 3D lamellar chest is rendered and fitted onto the native Armourer's finished-armour carry frames in all eight directions. This is phase 0, a static fit; full walking masks and prop motion are still to do (`art/medium_armor/README.md` lines 136-141).

**Phase 1 needs no animated art**
- UI only: the Garrison panel must show the converted bill, and the Barracks must hide the weapon-stock icons when a unit is gold only (section 6.4). [unverified] How the Garrison panel draws its cost line today.
- True pike, 2D, made with Nano Banana: an inventory icon, a 70x73 trade crop and a 35x36 arrow-neighbour crop, the set Medium needed (`ADDING_GOODS.md` lines 220-226). Armory rack stages come after the Armory sprite group is measured; its group, first image and stage count are not measured yet (`art/2D_ASSETS.md` lines 43-48).
- [unverified] Whether the Poleturner's carried pike visibly reads as a halberd. Check the native frames before spending anything on carry art.

**Phase 2**
- Icons and rack art for axes and javelins: 2D, Nano Banana.
- Carry art: with APIShared `WithStoredOutput`, the template's native good stays "the recipe's native icon/carrier descriptor" (SHCDE-APIShared origin/develop `docs/WEAPON_PRODUCTION.md`, "Produce a registered custom good"). So a Blacksmith making axes visibly carries a mace or sword, and a Poleturner making javelins carries a spear. [Specified by Claude] Phase 2 accepts this mismatch until custom carry frames exist.
- Carry frames for a custom good need the 3D route, which xCara does not have. [Specified by Claude] The Byzantine mod's 3D pipeline produces them and hands over finished PNG frames, their team-colour mask frames and a manifest. xCara wires them into the mod.

**How a 2D worker carries a 3D-made item (for xCara).** This is Route A in "How our 2D units carry things (the 3D route)": extract the native worker's carry frames and masks with their pivots (for the Armourer, slots 128-255 plus 256 mask PNGs, `art/medium_armor/README.md` lines 60-78); render the 3D item once per facing with the fixed unit camera (llm-art-pipeline `docs/SPRITES.md` section 1; the whole process is in `docs/PROCESS.md` and `docs/SHCDE.md`); composite it with hand and forearm masks and make the matching mask frame (`art/medium_armor/README.md` lines 136-141); and draw the packed frames only for that good, as Medium's world art is scoped to a live Armory (`ADDING_GOODS.md` lines 135-151).

Licences: the Varangian axe models are CC BY 4.0 (`DESIGN.md` line 271). Renders containing CGTrader "No AI" models must not be sent to Nano Banana until that licence has been checked (`art/2D_ASSETS.md` lines 33-35).

### 6. Technical approach

Nothing has been built. This is the plan [Specified by Claude], with the facilities it uses.

**6.1 Lord status (a Byzantine-mod change plus this mod).** The game cannot report a Byzantine lord: native LordType stays 0-7 and Byzantine rides on 0 (`LORD_APPEARANCE.md` lines 5-12). `LordAppearanceRoute` is internal and has no public query (`runtime/preview/src/LordAppearanceRoute.cs`). Add a small read-only capability to ByzantinePreview, for example `TryIsByzantineLord(playerId, out isByzantine, out source)`. Model it on the optional reflection contract `MediumRecruitmentApi`, which returns "not ready" instead of throwing (`ADDING_GOODS.md`, "Recruitment must use the same ledger"). Do not use APIShared `LordSkins`: it knows only the eight vanilla appearances. [Specified by Claude] This is the one shared lord query for every resource that depends on the Byzantine lord: this mod, the Rouncy Stable button (Rouncy rule 17), the Byzantine pasture setting (Pasture rule 10) and the Medium AI (Medium rule 21). While it is not ready or cannot tell, each treats the owner as non-Byzantine: the Rouncy button stays hidden, the pasture uses its culture rule and setting, and the Medium AI does not act. Only this mod keeps the goods bill for an unknown lord (6.3).

**6.2 Bill provider hook in the Garrison (a Byzantine-mod change).** The Garrison builds fixed `RecruitmentOffer`s today. Change: for each (player, unit key) it first asks an optional provider. If the provider is absent, not ready or throws, it uses the fixed offer. The Garrison panel, the purchase and the AI planner's quote all use the same call. Payment keeps the audited pattern: temporary bills written to native scratch rows and restored in `finally` (stronghold-static-preview `RECRUITMENT.md` lines 52-57), under `GameSimulationAPI.SyncRoot`, with any custom-good check and debit inside the provider callback (`ADDING_GOODS.md` lines 170-185).

**6.3 Converter (this mod).** Input: the base offer, the buyer's lord status and the live prices. Output: the same offer (Byzantine lord, or unknown), or gold plus kept items (horse, pitch) with the Armory goods and Medium removed. Read Market prices live. CrusaderDETweaker's Trade Prices feature reads them back from the game (crusader-de-tweaker `CONFIGURATION_GUIDE.md` line 346); [unverified] the exact getter name. Read unit gold costs live as well, because the Tweaker's GoldCost writes the native cost table (crusader-de-tweaker `CHANGELOG.md`, GoldCost fix).

**6.4 Native Barracks for a Byzantine lord (this mod).** Intercept the recruit command with APIShared `GameActionEvents` (Pre plus final validation; SHCDE-APIShared origin/main `docs/API_CATALOG.md` line 267). Apply a temporary gold-only bill with the same scratch-row-and-restore pattern, restoring the Tweaker's current values rather than vanilla constants. Hide the weapon-stock display with `RecruitmentMaterialUi.TryRegister`, whose predicate bypasses "only Vanilla's fixed weapon-stock presentation" (`src/Units/Recruitment/RecruitmentMaterialUi.cs` line 19). Disable unaffordable buttons with `RecruitmentAvailability` (`API_CATALOG.md` line 276). [unverified] The hook for the gold price label and the exact native purchase path need a native audit before any code is written.

**6.5 AI.** The Byzantine AI planner already plans from quotes and stock that an adapter supplies (shcde-byzantine-mod `runtime/ai/README.md` lines 37-49); its adapter must ask the same provider. APIShared `AiMarketEvents` observes AI recruitment (`API_CATALOG.md` line 280). [unverified] Whether it can change the bill. If it cannot, rule 18 applies. In phase 2, AI workshops change recipes only through `WeaponProduction.TrySetAiNextOption`, called on every peer (origin/main `docs/WEAPON_PRODUCTION.md` lines 92-94). Default: a Byzantine AI Blacksmith picks Axes while its axe stock is below the planner's Varangian target.

**6.6 Saves.** Store one small record per mission with APIShared `VersionedSaveData` (`API_CATALOG.md` line 285): per player, unknown / Byzantine / other, plus where the status came from. If a save made before the mod was installed has no record, work it out once on load from ByzantinePreview's restored tags and log `source=derived-on-load`.

**6.7 Multiplayer.** Rule 19. Use the same "actual multiplayer" test ByzantinePreview uses. Native-good recipes can run in multiplayer when every peer has the same catalogue (origin/main `docs/WEAPON_PRODUCTION.md` lines 97-103), but stored custom output refuses real multiplayer (origin/develop, same file).

**6.8 True pike art.** Use a per-owner draw route like `MediumWorldArt`: `GameMap.addUpdateBuildingAnim`, limited to a live Armory owned by a Byzantine-lord player (`ADDING_GOODS.md` lines 135-151). Show the icon for the local player after `FatControler.NoesisGUIUpdateChecksInGame` (`ADDING_GOODS.md` lines 56-59). The Armory drawer sends images below 32 to GM104 and the rest to GM28, so frame numbers must be allocated and audited, never picked freely (`ADDING_GOODS.md` lines 153-160).

**6.9 Phase 2 goods.** Register with `ModApiClient.NativeStorage.TryRegisterGood("axes" or "javelins", Armory)` and produce with `WeaponProduction.TryRegister(...).WithStoredOutput(handle)`, on the mace and spear templates (SHCDE-APIShared origin/develop `docs/WEAPON_PRODUCTION.md` and `docs/NATIVE_STORAGE.md`). The Poleturner and the Blacksmith each use 2 of their 4 slots for native recipes, so there is room unless other mods fill them. Check `registration.Status` after mission preparation. This needs an APIShared release that includes develop 0.87.0; the released main is 0.84.1, and the game has 0.84.0 installed.

**6.10 Evidence log lines.** One line per decision so tests can read the log:
- `BZPROD lord player=2 status=byzantine source=human-tag`
- `BZPROD bill player=3 unit=byzantine:hoplite lord=other gold=95 waived=STORED_SPEARS:20,STORED_LEATHER_ARMOUR:25 kept=none premium=1.00`
- `BZPROD paid player=3 unit=byzantine:hoplite gold=95 goods=none`
- `BZPROD inactive reason=multiplayer`
- `BZPROD ai-barracks unsupported player=4` (at most once per mission)

### 7. Current state and the next three build steps

| Item | State | Evidence |
|---|---|---|
| The mod itself | Idea only | No repository, plugin or work item; `PROJECT_WORK_ITEMS.json` has none; `ISSUES.md` X-03 |
| Byzantine-lord half of the rule (Garrison goods bills) | Installed for every lord; live acceptance pending | `GarrisonRecruitment.cs`; `CURRENT_STATUS.md` line 17 |
| Lord-dependent switching, gold-only Barracks for a Byzantine lord | Not built | Garrison has no lord input; native Barracks unchanged (`RECRUITMENT.md` line 80) |
| Knowing the lord | Partial: private tags for the single-player human and AI lords, no public query, multiplayer stock | `LORD_APPEARANCE.md` lines 5-21, 69-92, 164-169 |
| True pike art | Idea | No art; Armory sprite group not measured (`art/2D_ASSETS.md` lines 43-48) |
| Custom Armory good precedent (Medium) | Installed on a private ledger; APIShared storage path behind a flag that is off | `CURRENT_STATUS.md` line 75 |
| Extra workshop recipes making native goods | Released in APIShared | origin/main `docs/WEAPON_PRODUCTION.md` |
| Recipes making custom Armory goods | APIShared develop only (0.87.0), single-player and editor | origin/develop `docs/WEAPON_PRODUCTION.md`, `docs/NATIVE_STORAGE.md` |

Provenance warning: the shared working copy of shcde-byzantine-mod `DESIGN.md` has about 3,000 uncommitted lines, including the 2026-10-02 cost decisions. The committed version still says "no new production chains in this mod". The production-mod section reads the same in both.

**Next three build steps**
1. **Byzantine mod (its owner, not xCara):** add the read-only lord-status capability to ByzantinePreview (6.1) and the optional bill-provider hook to the Garrison (6.2), with offline checks. Nothing changes in the game while no provider is installed.
2. **Production plugin, phase 1a (xCara):** lord record and save, Garrison gold-only conversion for non-Byzantine lords, `BZPROD` log lines, single-player only. Tests T1-T2, T5-T10.
3. **Production plugin, phase 1b (xCara):** a native audit of the Barracks purchase and price label first, then gold-only Barracks bills for a Byzantine lord with the UI bypass and button availability. Tests T3-T4, T11.

After that: true pike art (measure the Armory sprite group, then Nano Banana with an image count and price first). Phase 2 only if the author turns it on.

**For the author to override if they want (the defaults above apply until they do):** the gold premium; whether horses and pitch stay in gold-only bills; whether the Hoplite may pay a pike; turning on phase 2; the mod's name and whether it stays a separate Workshop item.

### 8. Acceptance tests

Each test is a single-player skirmish unless stated otherwise. Each is proven by gold and Armory counts before and after, plus the matching `BZPROD` line.

- **T1 Byzantine lord, Garrison:** recruit a Hoplite. Gold -50, Armory spears -1, leather -1. Log `lord=byzantine`, `goods=` lists both.
- **T2 Other lord, Garrison:** recruit a Hoplite as a Crusader lord with spears in the Armory. Gold -95 at default prices, Armory unchanged. The button is enabled with 0 spears and disabled at 94 gold.
- **T3 Byzantine lord, Barracks:** recruit an Archer. Gold -43, bows unchanged. The weapon-stock icon is hidden, and the button is disabled at 42 gold even with bows in stock.
- **T4 Other lord, Barracks:** the Archer costs vanilla 12 gold + 1 bow; no `BZPROD bill` line.
- **T5 Kept items:** a gold-only Cataphract with no free stable horse is refused. A gold-only Fire Siphoner takes 1 raw pitch.
- **T6 Missing goods:** a Byzantine lord with no spears cannot recruit a Hoplite, and no gold is taken.
- **T7 Bulk order:** a Byzantine lord orders 5 Hoplites with 3 spears. Exactly 3 are recruited and 3 spears taken; no partial charge for the 4th.
- **T8 Save and load:** save mid-mission as a Byzantine lord, change the Options lord preference, load. Status is still `byzantine` (`source=` unchanged) and the bills are the same.
- **T9 Tweaker overrides:** set the Tweaker spear buy price to 50 for a lot. A gold-only Hoplite costs 50 + 10 + 25 = 85. Set the Archer GoldCost to 1; the Byzantine-lord Archer costs 32.
- **T10 Inactive cases:** in a real multiplayer lobby, the log shows `BZPROD inactive reason=multiplayer` and the Garrison charges its fixed bill. With the plugin removed, the Garrison charges its fixed bill and older saves load.
- **T11 AI:** an AI slot registered as `Byzantine_Strategos` gets `status=byzantine source=ai-key`, and its Garrison purchases take Armory goods. A vanilla AI lord's Barracks purchases are unchanged. If AI bills are unsupported, exactly one `ai-barracks unsupported` line per mission.
- **T12 True pike (after the art exists):** a Byzantine-lord player's Armory holding pikes shows the true pike to every viewer. A Crusader-lord player's Armory on the same map shows the halberd. Leather, Medium and other goods racks are unchanged.
- **T13 Phase 2 axes (switch on):** a Blacksmith on Axes turns 1 iron into 1 axe in the Armory, and the carrier visibly carries the template good. A Varangian under a Byzantine lord costs 192 gold + 1 axe; with 0 axes the button is disabled.
- **T14 Phase 2 javelins (switch on):** a Vanguard with 0 of 3 javelins refills at the Arsenal and takes 3 javelins from the Armory. With 1 javelin in stock it refills 1. Under a Crusader lord, refills stay unlimited and take nothing from the Armory.

## Carried-goods worker sprites (showing a new good in a 2D worker's hands)

This part covers Medium armour (Armourer), Rawhide (Hunter, Tanner, Butcher), Fish (land fisherman) and any new good xCara adds. It is not a good. It is the picture of a worker carrying a good, and it never changes stock.

### 1. What it is and why it matters

In Stronghold Crusader every good is carried on foot from the workplace to its store, and players read their economy by watching those carriers. When a new good travels with a native worker, the game still draws the native good. Before ByzantineArmorerUI 0.2.1, the author saw an Armourer making Medium armour that was "still carrying the native Heavy shield" (shcde-byzantine-mod/runtime/economy/ARMORER_NATIVE_UI.md, section "Prior installed fix: 0.2.1"). A carry sprite fixes this. The worker shows the good he is actually carrying, and only while he carries it. The new chains then read at a glance:
- a Hunter walking a hide from the Granary to the Stockpile tells you the Tanner is being fed;
- a lamellar-carrying Armourer tells you that forge is on Medium;
- a fisherman with a tub tells you a catch is landing.

The pictures also show bottlenecks the player can fix, such as long walks or a full store that leaves goods in workers' hands. Without them, a new good either looks like a vanilla good or seems to teleport.

### 2. Production chain

This part produces pictures, not goods. It has two chains: who carries what, and how one carry set is made.

**2a. Carriers**

| Worker (native sprite file) | Trip | Carried good | Shown while (saved record) | Route | State |
|---|---|---|---|---|---|
| Armourer (GM 102 `body_armourer`) | Armourer workshop to Armoury | Medium armour: base 2, so 2 to 4 with the native yield bonuses (Medium rule 7); 3 per trip observed | Medium batch for this worker: slot, global ID, owner, phase Carrying, Carried > 0 | A | Installed; never proven to paint in game |
| Hunter (GM 89 `body_hunter`) | Granary to Stockpile, after the Meat drop | Rawhide from one carcass | Hunter hide entitlement (not built) | A on a native carry family, else B (Hunter Rawhide section 5, step 2) | Designed only |
| Tanner (GM 75 `body_tanner`) | Stockpile to Tanner | Rawhide | Tanner pickup reservation (not built; today the move is invisible bookkeeping) | A | Designed only |
| Butcher (new worker) | Butcher to Granary (Meat); Butcher to Stockpile (Rawhide) | Meat, Rawhide | Butcher job record (not built) | v1: native Hunter frames with an A hide composite (he is a tagged Hunter); later B | Designed only |
| Land fisherman (crew member 0 of a Fishing Wharf) | Wharf berth to Granary | Fish tub, 12 Fish per voyage | Wharf record: phase Delivery, Cargo > 0, unit = Crew[0] | B | 3D in review; no sprites |
| xCara's released workers (Honey & Candles and Sheep & Cloth 1.0.0): beekeeper (the Dairy Farm worker type on a marked Beehive), candle maker (a brewer), shepherd (a Hunter), Weaver (a Tanner) | Beekeeper: Beehive to Granary (honey) and to Stockpile (wax). Candle maker: wax from the Stockpile, candles to the Stockpile. Weaver: to the Sheepfold herd, then woollen goods to the Stockpile (route [unverified]) | Honey, wax, candles, woollen goods | Their own records; the beekeeper's arrivals are booked through NativeStorage `TryExchange` (CrynCara/CrusaderDE `xCara_HoneyAndCandles/src/Imker.cs` lines 6-21) | Native frames today: the beekeeper shows the native cheese loaf (0x4F1, `Imker.cs` line 18). A when a native carry family fits, B for new looks | Released by xCara; carry art beyond native frames not designed |

Sources:
- GM numbers: shcde-script-extender/src/SHCDESE.BepInEx/Interop/Enums.cs (GM_BODY_ARMOURER = 102, GM_BODY_HUNTER = 89, GM_BODY_TANNER = 75, GM_BODY_PEASANT = 17).
- Medium: ARMORER_NATIVE_UI.md, sections 0.2.0 and 0.2.1.
- Rawhide: shcde-byzantine-mod/docs/design/LIVESTOCK_ECONOMY.md and runtime/livestock/rawhide/README.md.
- Fish: shcde-naval-mod/runtime/src/FishingController.cs lines 246-274 and docs/FISHING_WHARF_SKIRMISH.md.

Where the goods are stored, and who uses them (the art stores nothing):
- **Medium armour:** stored in the Armoury; used by Garrison recruitment and the Market.
- **Rawhide:** stored in the Stockpile; used by the Tanner.
- **Fish:** kept in a placeholder Granary ledger; nobody eats it yet.

**2b. How one Route A carry set is made: the Medium armour recipe**

In Route A the game's own 2D worker frames are kept. The native good is cut out, a rendered 3D prop is pasted in, and the native hand and forearm are laid back on top. The only 3D work is one prop rendered 8 times; the rest is 2D compositing. The full recipe (prop model, prop renders, native frame extraction, per-facing edit data, walk composite) is written out once in "How our 2D units carry things (the 3D route)", section "Route A step by step" (scripts: `build_chest.py`, `build_carry_r2.py`, `build_carry_r3.py`, `extract_armorer.py`, `extract_carry_masks.py`, `preview_carry_r2.py`, `preview_carry_r3.py`, `build_carry_walk_r4.py`). Two steps are recorded only here:
- **Validation.** `validate_world_r4.py` checks every cell's hash, that colour and mask transparency agree, and that canvas margins are clear. Contact sheets and per-facing GIFs are the review surface.
- **Package and runtime.** shcde-byzantine-mod/runtime/economy/build_armorer_ui_package.py stages `carry.png` and `carry_m.png`. `MediumWorldArt.cs` then repaints that exact Armourer while he carries a Medium load.

The scripts are in shcde-byzantine-mod/art/medium_armor/ and are not yet committed (see section 7).

In Route B a new worker is rendered entirely from 3D in every state he uses, holding the good in the 3D scene, so nothing is composited. This is the public llm-art-pipeline process:
- docs/SPRITES.md;
- docs/SHCDE.md sections 4-8 (facings, scale, canvas, team mask, shadow);
- docs/ANIMATION.md 5.4 (props) and 5.9 (sprite export).

### 3. Rules

1. [Author decision] Medium armour gets its own carried Armourer sprite in every facing, and ordinary Heavy armour production stays unchanged. The carry is keyed to the exact producing building and mode, not to every Armourer (shcde-byzantine-mod/runtime/economy/LAMELLAR_ROUTE.md lines 9-15 and step 5).
2. [Author decision] The carried prop is the Varangian's Viking lamellar chest with the donor's shoulder caps, laid on its side. It is flatter and shinier while carried, and in facing 3 the arm wraps around it. The static 8-facing look (R3) is approved; the full walk is not (art/medium_armor/README.md, sections "Latest author direction", "R2", "R3 follow-up" and "Current approval"; approval_status.json keys `carry_look` and `carry_walking`).
3. [Author decision] The Armourer's workbench animation stays native (approval_status.json key `workbench`).
4. [Author decision] Nothing from Firefly's files ships, modified or not. Game art is only a reference for scale, style, frame counts and layout (shcde-byzantine-mod/DESIGN.md Scope; art/2D_ASSETS.md "Game art is a template only").
5. [Author decision] Static 2D art (icons, stockpile piles, Armoury displays, buttons) is made with the shc-nanobanana-assets skill. Animated units, and therefore carry frames, stay on the 3D pipeline (art/2D_ASSETS.md lines 1-6).
6. [Author decision] Rawhide trips (Chat 21:46Z, 22:44Z and 22:47Z, written up in LIVESTOCK_ECONOMY.md, "Author decisions, 2026-10-11"):
   - Hunters carry Rawhide to the Stockpile after delivering Meat to the Granary. "One hide award per actual carcass" is the Codex write-up's wording, adopted by Claude (LIVESTOCK_ECONOMY.md lines 29-30).
   - A Butcher turns one animal into Meat for the Granary and Rawhide for the Stockpile.
   - While a Butcher exists, the Tanner takes Rawhide from the Stockpile.
7. [Author decision] The land fisherman is a new 3D worker who can walk ashore. He carries a wide, shallow tub without handles, cupped from below in his arms and resting against his chest, big enough to fill his palms (shcde-naval-mod/art/fishing/LAND_FISHERMAN_R1.md, LAND_FISHERMAN_CARRY_R3.md to R6.md).
8. [Current build] The art is chosen by the carried load, not by the workshop's current Heavy/Medium setting, so flipping the setting cannot relabel goods already on the road. All of these must hold (MediumWorldArt.cs lines 104-113):
   - the sprite file is 102;
   - the game is singleplayer;
   - the unit is alive with a nonzero global ID;
   - a Medium batch is keyed by that global ID, with a matching worker slot and owner, phase Carrying and Carried > 0.
9. [Current build] Each renderer is bound to its unit slot through the Script Extender's visual spawn, interpolate and remove events. When a unit's carry status changes, its renderer is repainted at once, so a carrier who is standing still or a reused renderer updates too (MediumWorldArt.cs lines 58-78).
10. [Current build] The carry is singleplayer only. Carried Medium is lost if the carrier dies (ARMORER_NATIVE_UI.md, 0.2.0 section), so the art ends with him.
11. [Specified by Claude] Choose the route by worker:
    - **Route A** when a native worker carries a new good alongside native ones (Armourer, Hunter, Tanner). It matches the native look and walk timing exactly and is proven offline for Medium.
    - **Route B** when the worker is new (Butcher, fisherman, xCara's new trades). A new worker needs every state anyway, ships no Firefly pixels, and xCara already works this way.
12. [Specified by Claude] The prop goes where the native good was, in a native carry family whose arms already hold something. Never composite onto the empty-handed walk: the arms swing through the prop and would have to be redrawn, which is Route B work.
    - Medium works because it reuses the native worker movement and delivery (ARMORER_NATIVE_UI.md 0.2.0), so the game draws the finished-armour family on Medium trips.
    - Consequence for gameplay code: a new carry trip, such as the Hunter's hide walk, must leave the worker in a native state that draws a carry family. Find out which family by logging the native image numbers during the trip (rule 18).
13. [Specified by Claude] One prop per trip, whatever the quantity. The game does the same: three Medium suits per trip showed one native shield (ARMORER_NATIVE_UI.md 0.2.1). The quantity belongs in the store's counter and the log.
14. [Specified by Claude] A new carried good must be easy to tell apart at native size from every native good the same worker carries and from goods on the same route. Rawhide is a rolled, tied bundle, hair side out, so it cannot be mistaken for Meat (Hunter) or for a folded Leather Armour (Tanner). Its colours match the approved Rawhide icon. The check is a 100% contact sheet next to the native carry frames.
15. [Specified by Claude] The art follows the cargo record for any owner, human or AI, with no human-only filter. AI workers show custom carries as soon as AI production creates the same records (S-ARMOR-04 in shcde-byzantine-mod/PROJECT_WORK_ITEMS.json).
16. [Specified by Claude] The art is off wherever its economy is off: Medium (rule 10), the Rawhide plugin, the fishing controller and APIShared's cargo and stockpile goods all refuse multiplayer. Keep an explicit singleplayer check as a second guard.
17. [Specified by Claude] When the worker is not carrying, the art does nothing: no claim and no material change. Native art and other mods' art run untouched, and a reused renderer gets its native frame back as soon as the record ends.
18. [Specified by Claude] Log as the Byzantine conventions require (shcde-byzantine-mod/CONVENTIONS.md section 9, binding on "any per-unit art"):
    - a startup registry line naming the sprite file, frame family, selector and atlas hash;
    - one first-sight line per carrier, giving global ID, owner, good, quantity, native image, atlas cell, and whether the paint was claimed;
    - a counter line every 400 ticks: paints replaced, and paints skipped with the reason;
    - an offline log gate.
19. [Specified by Claude] Route A atlases contain native worker pixels, so they never go into git or any public package. They stay on the author's machine until a first-run generator builds them from the player's own install (section 6). Anything meant for public release uses the generator or Route B.
20. [Specified by Claude] Hook ownership:
    - For now, use a private SetBodySprite detour following shcde-byzantine-mod/runtime/preview/src/SpriteSwap.cs (lines 196-260).
    - Once an APIShared release containing `PaintEvents` is installed, register a BodySprite callback filtered to the worker's sprite file, at a low order, and claim before replacing. PAINT.md says single-unit art should take a lower order than file-wide art.
    - This follows the 2026-10-14 adopt-APIShared direction (shcde-framework-plan/PLAN.md decisions table) and removes one of the 7 separate SetBodySprite hooks (PLAN.md D3-08).
21. [Specified by Claude] Review order, the sequence that worked for Medium:
    1. static 8-facing look;
    2. full walk at native size (contact sheets plus GIFs);
    3. in game, with the author's verdict recorded.
22. [Specified by Claude] Walk defaults for version 1, both kept until the author's in-game look:
    - The prop moves only with the tracked torso (a few pixels each way); no separate rotation or bob.
    - The native carry shadow stays.
    - If the author flags either, rebuild the shadow under the prop as the pipeline's sheared silhouette (llm-art-pipeline/docs/SPRITES.md section 6) and add a per-phase bob.
23. [Specified by Claude] Fisherman scope:
    - The fisherman body replaces the native peasant body for the wharf's five crew while they are on land and in the saved roster.
    - The tub shows only on Crew[0] during Delivery with Cargo > 0.
    - Other peasants stay native. Death and any state without fisherman art fall back to native frames.

### 4. Numbers

| Number | Value | Kind | Source, or the test that confirms it |
|---|---|---|---|
| Atlas cell | 110 x 146 px, pivot (46, 112) from top-left, 64 px per unit | Current build | carry_walk_r4_receipt.json; MediumWorldArt.cs lines 42-43 |
| Frames per carry set | 256 = 16 phases x 8 facings x (primary + x) | Current build for the Armourer; [unverified] for Hunter and Tanner | art/medium_armor/README.md "Extracted files" |
| Atlas size | 1760 x 2336 colour, plus a mask of the same size | Current build | MediumWorldArt.cs line 39 |
| Memory per carry set | about 15.7 MiB colour + 15.7 MiB mask (RGBA32, no mipmaps) | Arithmetic from the current loader | MediumWorldArt.cs `Load` |
| Prop render | 64 x 64 px per facing; 57.37 px/m; 30-degree orthographic camera; Cycles 64 samples | Current build | build_carry_r2.py / build_carry_r3.py; llm-art-pipeline/docs/SHCDE.md section 5 |
| Lamellar carry shape | depth 70%; metal albedo x1.5; roughness 0.45 to 0.34 | Author-approved (R3) | carry_r3_receipt.json |
| Torso tracking | search ±5 px; measured shifts dx -2 to 3, dy -1 to 3 | Measured | carry_walk_r4_receipt.json |
| Foot-clipping materials | 7: cutoff 0, then (i + 4) / 20 for i = 1-6; material index = chopFeet / 4, clamped 0-6 | Current build | MediumWorldArt.cs lines 125-133; SHCDE.md section 7 |
| Green mask ramp | clamp(round(189.84 + 2.23457 x (row - pivot row)), 0, 255) | Measured from native masks | SHCDE.md section 7 |
| Team red on a prop | 0 (the prop takes no team colour) | Current build | carry_walk_r4_receipt.json `team_mask` |
| Walk loop | 1.6 s per 16 phases, x frame at the halfway point | Derived, not measured | art/medium_armor/README.md "Extracted files" |
| Medium per trip | 3 suits, shown as one chest | Measured (author test log) | ARMORER_NATIVE_UI.md 0.2.1 |
| Fish per carry | 12; Granary cap 100 (provisional) | Current build | FISHING_WHARF_SKIRMISH.md |
| Native frame totals | `body_armourer` 1,168; `body_hunter` 2,496; `body_tanner` 1,296; `body_peasant` 2,888 | Measured | shcde-byzantine-mod/runtime/preview/out/unit-size-comparison-20261007/native_inventory.json |
| Rawhide prop | rolled hide 0.55 m long, 0.22 m across (about 32 x 13 px) | Claude's starting value | 100% contact sheet beside the native meat and leather carry frames: it must sit within the native good's footprint ±4 px and be named correctly by the author without a caption |
| PaintEvents order for a single-worker carry | -200 | Claude's starting value | PAINT.md: single-unit art should claim before file-wide art; confirm no other registration claims first, using the counter line's "claimed by other" count |
| Counter interval | 400 ticks | Convention | CONVENTIONS.md section 9, item 7 |
| Generator build time | ≤ 2 s per carry set on first use, then cached | Claude's starting value | Measured with the timing line required by CONVENTIONS.md section 9, item 8 |

### 5. Art and animation needed

| Item | Exists | Missing | Route |
|---|---|---|---|
| Lamellar carry (Armourer) | Approved static R3 prop; 256-frame R4 walk, installed since 0.2.1 | Author's in-game walk verdict; proof that it paints; a publishable build (contains native pixels) | 3D prop + 2D composite (A) |
| Lamellar Armoury rack and GUI icons | Approved R4 rack (16 stock stages); approved icons | The rack keeps the native wooden rack and stone base, so it has the same publishing problem | Static 2D; new work goes through Nano Banana |
| Rawhide prop | Nothing | A rolled-hide 3D model from a licensed or self-made source, rendered in 8 facings, colours matched to the approved Rawhide icon | 3D prop |
| Hunter hide carry | Nothing | Extract GM 89; identify its carry family; per-facing edit data; 256-frame composite | A |
| Tanner hide pickup | Nothing | The same for GM 75 | A |
| Butcher worker | Nothing | Full worker if new; reuse the Hunter sets if built as a Hunter Hut variant | B (or A) |
| Land fisherman | 3D review: R12 look proposed; R6 tub with a palm-support diagnostic still failing (about 29% coverage) | Fixed tub support; walk and carry clips; 8-facing sprites for every land state; runtime routing | B |
| Rawhide icon and Stockpile pile | A text count, "Hide N", only (rawhide/README.md) | Icon and pile stages (owned by the Rawhide section) | Static 2D, Nano Banana |

What xCara already has, by their Discord posts: Blender renders of a full new unit in 8 directions with team-colour masks, shadows and animations, shown in game. Source: Crusader DE modding server, thread "xCara builds Stuff", messages 1579487193465098351 and 1579530473367928854. We report this as posted and have not verified it. They also contribute to APIShared, as CrynCara: merged PRs #142 (drawn-sprite probe), #194, #205, #209 (stockpile VanillaFill) and #211 (SHCDE-APIShared, `git log origin/develop`). What they likely lack [inference]:
- Route A, the native-frame composite;
- the runtime rule "show this art only while this worker carries this load".
This section supplies both.

### 6. Technical approach

**Selection and painting (as built, and the rule for new sets).**
- The current hook detours `SpriteMapping.SetBodySprite`. The original runs first; then, if the bound unit is carrying, the hook swaps in the atlas sprite and one of 7 foot-clipping materials whose `_TeamMask` is our mask (MediumWorldArt.cs lines 114-135).
- Frame mapping (MediumVisualPlan.cs `CarryIndex`): native slot = image - 1; only slots 128-255 qualify; atlas cell = ((slot - 128) / 8 x 2 + alternate) x 8 + (slot - 128) % 8.
- [Specified by Claude] New sets work out "is carrying" on the simulation side and keep it in a small table keyed by unit slot plus global ID. The paint callback only reads that table. Reason: APIShared paint callbacks run "outside any lock" (SHCDE-APIShared docs/PAINT.md), while `WeaponProduction.TryGetWorkerBatch` must be called "already holding the actual engine monitor" (docs/WEAPON_PRODUCTION.md).

**Where the "carrying" fact comes from.** [Specified by Claude] The art never keeps its own quantity. It reads one of these:
- **Byzantine ledgers:** the Medium batch, the Rawhide plugin's hide entitlement or pickup record, the wharf record (FishingController.cs: `d.Phase`, `d.Cargo`, `d.Crew[0]`).
- **APIShared production recipes:** `TryGetWorkerBatch` with phase `Cargo` (WEAPON_PRODUCTION.md, "Observe a worker's latched batch"). Without a paint override, a custom recipe's worker shows the native output good's art.
- **APIShared external cargo:** the consumer's saved carrier record plus `NativeCargoSnapshot.Remaining > 0`. External cargo means framework-owned undelivered lots: `TryCreateCargo` and `TryDepositCargo` (NATIVE_STORAGE.md "External production cargo", which says to transfer the same cargo key "from boat to carrier").

**Saves.** The art saves nothing. Phases and cargo are saved by their economies:
- Medium "forging/ready/carry phases and batch yields save with the map" (ARMORER_NATIVE_UI.md 0.2.0).
- The wharf saves in-flight cargo (FISHING_WHARF_SKIRMISH.md).

After a load, renderer bindings rebuild from the visual spawn and interpolate events.

**APIShared facilities.** The installed APIShared is 0.84.0 (read-only check on 2026-12-10, reported in this workflow's research). The latest tag, v0.84.1, contains no Paint, cargo, stockpile-goods or `TryGetWorkerBatch` sources (checked with `git grep`). All four are on develop only. The paint broker (FW-26) was merged into develop on 2026-11-27 and is not yet in a release (shcde-framework-plan/CHECKLIST.md line 145). Plan:
- Use `PaintEvents.TryRegisterBodySprite(guid, "carry-<good>", callback, out reason, order: -200, files: new[] { <GM> })`. Claim with `TryClaim` before replacing. Restore native frames with `CallOriginalBodySprite` (PAINT.md).
- For tests, use `TryGetDrawnUnitSprite` (xCara's PR #142). It reports `IsVanilla` false for our art, and gives the GM file and slot for native art (THIRD_PARTY_GUIDE.md).
- [Specified by Claude] After a second consumer exists (Medium plus Rawhide, or xCara's goods), propose a small shared carry helper upstream. APIShared would own: renderer binding, repaint on status change, the 7 foot-clipping materials, slot-to-cell mapping for a frame family, and first-paint and counter lines. The consumer supplies the GM file, family base, atlas, mask and a "carrying" table.
  - PLAN.md section 13 keeps art banks out of APIShared "unless a second author needs them". WEAPON_PRODUCTION.md currently states APIShared supplies no art policy or per-unit presentation service.
  - So this is a proposal: consult Serpens first, then proceed (PLAN.md 2026-10-14 rule).

**First-run generator, which makes Route A publishable.** [Specified by Claude] We ship only our own layers:
- the prop renders;
- per-facing JSON: forearm polygons, clean-plate regions, colour-key thresholds, prop centre, layer order;
- the per-frame shift table;
- checksums of the expected native frames.

On first use, the plugin builds the atlas from the player's install:
1. Fetch each native sprite with `spriteLoader.instance.GetGMSprite((GameGM)file, slot, alternate)`, as SpriteSwap.cs line 563 already does.
2. Copy its pixels through a RenderTexture readback. Game textures may not be readable directly by the CPU [unverified].
3. Run the R4 composite, ported to C#, and cache the result in the player's BepInEx folder.
4. If any checksum differs, for example after a game update, refuse, log the reason and show native art.

A one-frame feasibility probe (readback equals the extracted PNG) decides whether this route is possible. This is the "generator" route in ranger-sprite-prototype/FIREFLY_PERMISSION.md (lines 46-48).

**Route B integration.** Bind the renderer by unit identity, using a saved roster or record. Map native slot to (state, phase, facing) with a per-file state table, like the carrier tables in llm-art-pipeline/docs/SHCDE.md section 3, then paint our cell. This is SpriteSwap's hoplite and lord pattern.
- The fishing carrier walks by `MoveToTile` with `r_CarryOverGoodsAmount` set (FishingController.cs lines 250-252). Which native peasant family the game draws then is [unverified]: log it.
- APIShared `LordGraphicVariants` selects art per lord, not per unit, so it does not fit here.

**AI and multiplayer.** The art contains no AI. AI work only has to create the same records (rule 15). Multiplayer stays off (rule 16).

### 7. Current state and the next three build steps

Current state:
- **Medium carry:** INSTALLED since ByzantineArmorerUI 0.2.1. The live 0.2.7 folder holds the same atlas hashes as the R4 receipt (read-only check, 2026-12-10).
  - No live proof yet: "Medium carry rendered" is absent from the 2026-12-08 log, and self-test S3 stops before forging.
  - No BZSTAT lines.
  - shcde-byzantine-mod/art/medium_armor/ is untracked.
  - The install record runtime/economy/armorer_ui_installed.json still says 0.2.4.
- **Rawhide carries:** none. Rawhide plugin 0.1.2 moves hides as "immediate bookkeeping, not yet the intended visible worker pickup trip".
- **Fisherman:** 3D review only. Land workers still use native peasant art (shcde-naval-mod/ISSUES.md N-17).
- **Public method:** llm-art-pipeline covers Route B only.

Next steps:
1. **Prove and close the Medium carry** (author's side and Byzantine agents).
   - Commit art/medium_armor/.
   - Add the BZSTAT lines and a log gate to MediumWorldArt.
   - Get one live first-paint line and a drawn-sprite probe through a silent background run (CONVENTIONS.md section 10) or the author's session.
   - Ask the author for an in-game walk verdict that names the shadow and the prop motion.
   - Correct the install record.
2. **Make Route A a reusable, public method.**
   - Add a chapter "Carrying a prop on native worker frames" to llm-art-pipeline: generic, no native pixels, no personal paths, including the per-worker JSON contract.
   - Turn `build_carry_walk_r4.py` into a tool that takes per-worker settings.
   - Run the one-frame generator readback probe. It decides whether Route A can ever ship publicly.
3. **Rawhide Hunter carry** (xCara once step 2 has published Route A; the author's side until then).
   - Extract GM 89 and GM 75 locally.
   - Once the Hunter's hide trip exists, log its native image numbers to find the carry family.
   - Model and render the rolled hide after the Rawhide icon is approved.
   - Composite the Hunter set and key it to the hide entitlement record. Then repeat for the Tanner pickup.

### 8. Acceptance tests

Each test applies to every carry set, with that set's own record. The log gate fails if any required line is missing.

1. **Offline atlas check.** Every cell's hash, colour and mask transparency matching, clear margins and the pivot are checked, as `validate_world_r4.py` does. It must pass before install.
2. **Startup.** The registry line names the file, family, selector and atlas hash, followed by the "world art ready" line.
3. **Live carry.** The first-sight line shows the worker's global ID, owner, good, quantity (Medium: 2 to 4, Medium rule 7), a native image in that family's range, and the atlas cell. During the trip, `TryGetDrawnUnitSprite` on that unit returns `IsVanilla` false with our sprite name.
4. **Control.** In the same session, a second Armourer on Heavy reports `IsVanilla` true, file 102, slot 128-255: the native shield.
5. **Toggle in transit.** Switch the workshop to Heavy mid-trip. The worker keeps the lamellar until delivery, and the next trip shows the shield.
6. **Standing carrier.** With a full or unreachable store, the carrier waits and the art stays.
7. **Save and load mid-carry.** The art is present right after loading, before the worker takes a step.
8. **Death and renderer reuse.** After a carrier dies, no unit without a live record shows the prop. The counter line shows zero replaced paints for workers who are not carrying.
9. **Foot clipping.** Walking behind a wall or terrain, the feet are clipped like those of a native worker beside him (screenshot).
10. **Team colour.** A worker of another player colour has a tinted tunic and an untinted prop.
11. **Multiplayer.** No carry lines and no errors.
12. **Conservation (Rawhide and Fish).** The number of carry first-sight lines for a good never exceeds the number of awards that economy logs, for example one per carcass for Hunter hides.
13. **Author verdict.** The author watches all 8 facings at native zoom, and their words are recorded with the log hash (CONVENTIONS.md section 9, item 10).

## How a custom good works

This section explains the technical rules that every custom resource in this project follows: Rawhide, Medium armor (the lamellar), Fish, and any good added later. Everything was checked against the repositories and the author's game install on 2026-12-10. Tags follow the conventions at the top of this document.

Citations use `repo/path:lines`. `SHCDE-APIShared@develop` means the `develop` branch at commit 5cca5236 (2026-12-08), and `@v0.84.1` means the release tag `APIShared/v0.84.1`.

**Terms used below**
- **ledger**: a mod's own table of counts, recording who owns how many of a good and where.
- **hook / detour**: code that intercepts a game function.
- **engine lock (engine monitor)**: the lock held by the game's simulation. Stock and gold must change while it is held, so the game cannot change state halfway through a transaction.
- **sequence number**: an increasing operation number. A retry that reuses the same number is recognized and is not applied twice.
- **SP / MP**: single player / multiplayer.

### Versions in play (current build, 2026-12-10)

| Component | Version | Evidence |
| --- | --- | --- |
| Script Extender (SE), installed | 2.15.2 | game `BepInEx/plugins/000shcdese/info.json`; installed 2026-12-09 14:03 (`shcde-byzantine-mod/WORK_LOG.md:4578`) |
| APIShared, installed | 0.84.0 | game `BepInEx/plugins/APIShared_Serp/info.json`; same WORK_LOG line |
| APIShared, latest release | 0.84.1 (tag `APIShared/v0.84.1`, branch `main`) | `SHCDE-APIShared@v0.84.1 info.json` |
| APIShared, development | `develop` reads 0.87.0, unreleased | `SHCDE-APIShared@develop info.json:6` |
| ByzantineArmorerUI (Medium armor economy) | 0.2.7 | installed 2026-12-03 17:45, receipt `runtime/abi/receipts/20261203-174550.json` (`shcde-byzantine-mod/WORK_LOG.md:4442`) |
| Byzantine Medium goods integration | 0.1.4 | same receipt |
| ByzantineRawhide | 0.1.2 | `shcde-byzantine-mod/runtime/livestock/rawhide/README.md:3` |
| ByzantineNaval (Fish) | 0.2.9.1 | game `BepInEx/plugins/ByzantineNaval/info.json` |

**None of APIShared's custom-goods services has been released yet.** CustomGoodsInventory, GoodsWallet, NativeStorage, stockpile sectors with VanillaFill/STK1, external cargo, custom workshop output and MarketSelections exist only on `develop`. The develop changelog lists them under 0.75.0 (`SHCDE-APIShared@develop info.json:134-139`). The released line, however, went 0.74.0, then 0.84.0, then 0.84.1, and 0.84.x consisted of backported fixes for SE 2.15 (`SHCDE-APIShared@v0.84.1 info.json:13-40`). No release tag contains the commit that added `docs/CUSTOM_GOODS.md` (1aed0b99, 2026-11-11). xCara's PR #209 (VanillaFill) was merged into develop on 2026-12-08 as 15baa70. Because it keeps the STK1 record at version 4/4, it "must ship no later than 0.87.0" (`shcde-byzantine-mod/CURRENT_STATUS.md:3`). The author's game therefore cannot yet run any good built on those services.

### 1. The hard limit: 25 native goods

- [Current build] The game has exactly 25 goods, indices 0 to 24. They run from `STORED_NULL` to `STORED_METAL_ARMOUR`, with gold at 15 and cow hides at 5, followed by `Count` (`shcde-script-extender@v2.12.0 src/SHCDESE.BepInEx/Interop/Enums.cs:5-37`). Stockpile, trade, AI and production arrays are indexed by these numbers. Adding an enum member does not enlarge those arrays, the UI slots, the save data or the network protocol (`shcde-byzantine-mod/runtime/economy/LAMELLAR_ROUTE.md:17-22`).
- The market's previous/next arrows walk a fixed ordered list of 20 tradable goods: apples to heavy armour, with no cow hides, logs or gold (`shcde-byzantine-mod/runtime/economy/ADDING_GOODS.md:69-75`). The scenario editor's trade switches are a fixed 25-slot array (`runtime/economy/goods-integration/README.md:28-33`).
- **Rule.** Never add a 26th index, never pass a made-up ID into a native function, and never relabel a native good globally (`ADDING_GOODS.md:3-7`, `LAMELLAR_ROUTE.md:20-22`). The author's livestock contract says the same for Rawhide: "Do not append an enum past the game's fixed native goods arrays or borrow an undocumented field" (`shcde-byzantine-mod/docs/design/LIVESTOCK_ECONOMY.md:98-102`). The Medium UI uses a UI-only ID, -100, which "never reaches `GameAction`, `goodsSpriteEnumFromGoodsEnum` or an engine array" (`ADDING_GOODS.md:86-88`).

### 2. The three patterns in use today

| Pattern | Used by | How it works |
| --- | --- | --- |
| **A. Reuse a native good that already has that meaning** | Rawhide | The game already defines and saves cow hides as good 5 in Stockpile category 10. The plugin moves hides between the Tanner and the Stockpile (`runtime/livestock/rawhide/README.md:5-7`) |
| **B. Private mod ledger** | Medium armor, Fish | The mod keeps its own counts in its own save record and hooks the native capacity, UI and production paths itself |
| **C. APIShared shared storage** | Medium's optional shared mode (off by default); future goods | APIShared owns one ledger that counts against native Armory, Granary or Stockpile space, with atomic trades and saving (develop only, see section 3) |

The three goods side by side [Current build]:

| Surface | Rawhide (0.1.2) | Medium armor / lamellar (Armorer 0.2.7 + Goods 0.1.4) | Fish (Naval 0.2.9.1) |
| --- | --- | --- | --- |
| Identity | native good 5 `STORED_COW_HIDES` (`rawhide/Plugin.cs:24`) | private ledger; UI-only ID -100 | separate ledger keyed by Granary global ID (`shcde-naval-mod/docs/FISHING_PROTOTYPE.md:27-28`) and owner (`shcde-naval-mod/docs/COASTAL_STRUCTURES_AND_FISH.md:22-24`) |
| Where it is stored | Stockpile | Armory racks, sharing the 50 slots with native goods (`armorer-ui/MediumState.cs:50`) | Granary, provisional capacity 100 (`FISHING_PROTOTYPE.md:40-41`) |
| Count shown | temporary `Hide N` text on the native Stockpile panel (`rawhide/README.md:9`) | icon and count in the Armory stock row (`ADDING_GOODS.md:40`) | selected Granary, Granary food report and Trading Food overview (`COASTAL_STRUCTURES_AND_FISH.md:24-26`) |
| World pile art | none claimed; what vanilla draws for good 5 in a Stockpile is untested (`rawhide/README.md:18`) | separate lamellar piles in the Armory (`ADDING_GOODS.md:128-140`) | R16 to R18 pile art proposed, no runtime drawing yet (Fish rule 22) |
| Save | the game's own save, because it is a native good (`rawhide/CHANGELOG.md:14`) | raw SE `ModSaveDataAPI` record `ByzantineMediumEconomy`, format MED2 (`armorer-ui/MediumArchive.cs:9-17`) | separate Fish save record (`COASTAL_STRUCTURES_AND_FISH.md:22`) |
| Market | none: good 5 is not in the native trade list | full native trade-screen integration (`ADDING_GOODS.md:27-105`) | a Fish Market extension attaches at startup, but no use was logged (`shcde-byzantine-mod/ISSUES.md:594`, FWP-D1-02) |
| Producer | Tanner bookkeeping on SE callbacks; "not yet the intended visible worker pickup trip" (`rawhide/README.md:7`) | the native Armorer cycle with a private worker detour (`ADDING_GOODS.md:116-120`) | fishing boat, 12 Fish per trip (test values) (`FISHING_PROTOTYPE.md:32-37`) |
| Consumers | native Tanner leather cycle | Icon Bearer and Cataphract recruitment (`ADDING_GOODS.md:160-162`) | none: "Fish is not consumed and does not affect popularity" (`COASTAL_STRUCTURES_AND_FISH.md:28-29`) |
| Score screen | none | Medium produced/bought/sold/equipped entries (`goods-integration/README.md:59-63`) | none |
| AI | the same code for every owner 1-8, AI included (`rawhide/Plugin.cs:96-97`); no AI-specific rules ("AI are later work", `rawhide/CHANGELOG.md:18`) | OPEN (`goods-integration/README.md:124`) | not integrated (`FISHING_PROTOTYPE.md:41-43`) |
| Multiplayer | excluded (`rawhide/Plugin.cs:81`) | singleplayer only (`ADDING_GOODS.md:103-105`) | refused: fishing is skipped in multiplayer (shcde-naval-mod `runtime/src/FishingController.cs` line 135 on `main`, line 122 at the installed tag) |
| Acceptance | author QA pending (`rawhide/README.md:3`); one known session-wide failure mode, RAWHIDE-01 (`ISSUES.md:628`) | author acceptance pending (`ISSUES.md:226`, S-ARMOR-05) | author visual review pending (`COASTAL_STRUCTURES_AND_FISH.md:29-30`) |

`runtime/economy/LamellarLedger.cs` is an older pure prototype of the same lamellar good. It "is not compiled into, installed in, or called by the current game plugins" (`runtime/economy/LEDGER_PROTOTYPE.md:3-7`). The working implementation is the Medium economy in `runtime/economy/armorer-ui/`. Its ideas carried over: per-player counts, retry-safe deposit IDs, reservations and versioned saves (`LEDGER_PROTOTYPE.md:9-92`).

### 3. What APIShared provides, and since which version

| Facility | What it does for a custom good | Availability |
| --- | --- | --- |
| SE `ModSaveDataAPI` | Raw per-mod bytes stored with gameplay saves and, by choice, editor maps (`shcde-script-extender@v2.12.0 src/SHCDESE.BepInEx/API/ModSaveDataAPI.cs:12-26, 110-114`) | in the Script Extender, not APIShared |
| `VersionedSaveData` | One versioned record per mod on top of `ModSaveDataAPI`, with migrations, newer-version entries preserved and one load notification (`SHCDE-APIShared@v0.84.1 docs/SAVE_DATA.md:1-7`) | released (changelog 0.12.5) |
| `WeaponProduction` | Extra recipes for Fletcher, Poleturner, Blacksmith, Armourer and Tanner whose outputs are native goods, with a HUD selector (`@v0.84.1 docs/WEAPON_PRODUCTION.md`) | released |
| `ProductionGoodsReceived` | Confirmed production-delivery receipts (`@v0.84.1 docs/THIRD_PARTY_GUIDE.md:2432-2436`) | released (0.52.0) |
| `CustomGoodsInventory` | A game-independent virtual ledger: owner GUID plus local ID, per-player capacity, atomic multi-good changes, retry-safe sequences, reservations (hold, then commit or release), canonical save bytes (`@develop docs/CUSTOM_GOODS.md:5-124`) | develop only |
| `GoodsWallet` | Exchanges native gold with virtual stock in one step (`@develop docs/GOODS_WALLET.md:1-20`) | develop only |
| `NativeStorage` (Armory, Granary) | Virtual goods that occupy real storage space: Armory **50** pooled slots and Granary **250**, shared with native goods; atomic stock plus gold exchanges; multi-store batches; losses when a building is destroyed, reused or captured; its own save record (`@develop docs/NATIVE_STORAGE.md:24-27, 38-56, 76-110, 215-230`) | develop only |
| Stockpile sectors | A good that fills whole 2x2 goods-yard sectors, with `StackSize` 1 to 1000 and a look of `EmptyPad`, `VanillaPile` or **`VanillaFill`**, stored in the **STK1** section (`@develop docs/NATIVE_STORAGE.md:669-743`) | develop only (VanillaFill is xCara's #209) |
| External cargo | Framework-owned undelivered lots for producers that carry goods (boats, carriers) and deposit them on verified arrival (`@develop docs/NATIVE_STORAGE.md:244-299`) | develop only |
| Custom workshop output | `WeaponProductionOptionDefinition.WithStoredOutput(good)`: a workshop recipe whose delivery creates a registered **Armory** custom good (`@develop docs/WEAPON_PRODUCTION.md:79-142`) | develop only |
| `MarketSelections` | A custom good selected over the native Market trade panel, with scoped buy/sell commands. The mod owns prices and the transaction (`@develop docs/THIRD_PARTY_GUIDE.md:1755-1802`) | develop only |
| `PaintEvents` | After-paint callbacks for tile images and sprites (`@develop docs/API_CATALOG.md:397`) | develop only |
| Custom food and Granary capacity | "Count custom foods toward Granary capacity when the game processes worker deliveries" (`@develop info.json:17`) | develop 0.87.0 |

Things APIShared does **not** provide today: Armory rack art, custom Stockpile pile art, food consumption or rations, recruitment payment holds, a scenario traded-goods switch, score-screen entries, AI use of custom goods and auto-trade. Sources: `@develop docs/NATIVE_STORAGE.md:742-751` ("adds no rack art, food consumption, workshop recipes, hauling policy, native unit recruitment, sound or market statistics"), `:293` ("Granary storage does not make a good edible"), `docs/CUSTOM_GOODS.md:128-138`, and `docs/AI_MARKET_SELL.md:28` (AI sale policies take a native `eGoods` index only). A search of the develop docs found no scenario-goods API [checked by search for `ScenarioViewTradedGoods` / `Scenario_Set_Trading`]. Some of these exist outside APIShared: xCara Core 1.0.0 draws own stack art on claimed Stockpile sectors, adds a Stockpile panel line and a Market resources tab, lets AI players with a market sell surplus own goods, puts extra build buttons on one grid and marks vanilla buildings as variants (CrynCara/CrusaderDE `xCara_Core/README.md` lines 20-22; `src/StackArt.cs`, `src/BuildMenuLayout.cs`, `src/BuildingVariant.cs`), and their Honey & Candles makes a custom good edible (`xCara_HoneyAndCandles/README.md` line 15). See "xCara's existing chains and how this spec fits them".

### 4. Surface by surface

**4.1 Definition.** [Current build] Rule: first write down the good's stable mod identity, display name, storage building, unit price, trade lot, production inputs, timing and yield, mission availability and consumers (`ADDING_GOODS.md:9-13`). Keep four rules separate (`ADDING_GOODS.md:15-20`):
- available in this mission
- market owned
- enough gold, space or stock
- trade lot

An unbuilt market must never fade an otherwise available stock icon. For APIShared, identities are an owner GUID plus a local ID of 1 to 64 printable ASCII characters. Case matters, and translated labels stay outside saved state (`@develop docs/CUSTOM_GOODS.md:16-23`).

**4.2 Where the count lives and capacity.** In pattern B the mod keys its ledger by storage slot, the building's global ID and the owner, because "a reused slot is not the same building" (`ADDING_GOODS.md:107-114`). Hook shared capacity and free space as well as deposits, or native goods will overfill a rack that holds custom stock. "A count in a UI label alone is not inventory integration" (`ADDING_GOODS.md:122-126`). In pattern C, APIShared owns the counts and the per-building allocations together, so a consumer cannot change one without the other (`@develop docs/NATIVE_STORAGE.md:5-9`).

There can be only one capacity owner per game process. Medium's private capacity detours and APIShared's storage hooks "fail closed on that conflict", so a consumer must migrate rather than layer a second detour (`@develop docs/NATIVE_STORAGE.md:782-786`; `runtime/economy/armorer-ui/SHARED_STORAGE_DUAL_PATH.md:25-28`). A useful side fact: on the new Granary, `r_MaxGoodStackAmount` was 0 (`COASTAL_STRUCTURES_AND_FISH.md:33-34`). APIShared's pools therefore use "audited aggregate rules, not `r_MaxGoodStackAmount`" (`NATIVE_STORAGE.md:24-27`).

**4.3 Saving.** Three layers, lowest first:
1. SE `ModSaveDataAPI`: raw bytes per mod identifier, with a save callback, a load callback and an optional unload callback. The context tells a gameplay save from a map save (`ModSaveDataAPI.cs:17-26, 110-114`). Medium economy (`MediumArchive.cs:9-17`) and the Medium map trade rule (`goods-integration/src/Plugin.cs:111-114`) use it directly.
2. APIShared `VersionedSaveData`: a record version, migrations, and a result for missing, damaged or too-new data (`@v0.84.1 docs/SAVE_DATA.md:1-7`).
3. NativeStorage's own record: ledger plus store entries with `SaveGamesAndMaps` and `SimulationRelevant`. Unreadable data blocks the feature instead of being overwritten with an empty save (`@develop docs/NATIVE_STORAGE.md:223-230`).

Whatever the layer, the ledger, the production phase, the output identity and the carried quantity must all be saved. Test old saves, destroyed or captured storage, carrier death and partly delivered loads (`ADDING_GOODS.md:110-114`). Armorer 0.2.7 shows the safe way to handle a record from a newer version: keep the world passive and write the original bytes back unchanged (`runtime/economy/armorer-ui/CHANGELOG.md`, 0.2.7 entry).

**4.4 Stockpile look.**
- **APIShared sectors (develop).** A claimed sector keeps all 25 native counters at zero and carries a marker in its building record. The marker sets the aggregate to 1, the native type to 0 and a visual code from 2 to 258, so every native intake path sees the sector as full (`@develop docs/NATIVE_STORAGE.md:701-706`). `VanillaFill(good)` shows that vanilla good's pile at the height the custom quantity reaches. Only eight goods have pile art, with these level counts: planks 48, hops 16, stone 48, iron 48, pitch 16, wheat 32, ale 16, flour 32 (`@develop src/Economy/Storage/NativeStorageStockpile.cs:146-152`). Any other good falls back to `EmptyPad`, and that includes cow hides.
- **Saving the look.** The look is stored in the STK1 catalog. A world without the mod therefore shows a pile of matching height (`NATIVE_STORAGE.md:681-683`). Such a record becomes record version 4 with minimum reader 4 (`:715-725`).
- **Vanilla re-save risk.** If a session is played and saved in vanilla (without APIShared), the next load with APIShared "releases the orphan markers and the custom quantities are lost" (`:727-733`).
- **Not supported for sectors:** multiplayer, cargo, typed import, retirement, protected saves, HUD, AI, ally transfers and custom art (`:735-743`).
- **Art in images.** Stockpile image number = (code - 1) x 4 + 1, four images per fill level, fullest level first (`shcde-byzantine-mod/art/2D_ASSETS.md:20-21`; `shc-nanobanana-assets` skill, `references/formats.md`, "Stockpile goods"). An SE `Override/Atlas` replacement changes that vanilla good for everyone and drops the floor under the pile. A plugin that draws its own sprites is the alternative (same file, "Two ways into the game").

**4.5 Armory look.** [Current build, Medium]
- Custom and native stock stay in separate piles. In 0.2.3 the native four-rack allocator gained a ninth, separate Medium pile. Native ordering is kept, along with the limit of 16 suits per rack, and the visual budget must never change inventory (`ADDING_GOODS.md:128-133`).
- Leather keeps GM28 frames 129-144. Medium borrows GM28 frames 161-176 only inside a validated Armory animation, because those frames belong to other goods elsewhere (`:135-142`).
- The native drawer sends image numbers below 32 to GM104 and the rest to GM28.
- Rack object IDs are `building slot + sub-animation * 4000`. Any further good "needs its own audited identity allocation or a different explicit renderer route" (`:144-151`, checked by `research/verify_rack_identity.py`).
- World art must follow the batch actually carried (`:124-126`).
- No Armory art measurements exist yet for the 2D skill (`art/2D_ASSETS.md:43-48`).

**4.6 Granary.** [Current build]
- Fish is a separate ledger with a read-only display. It is not native meat and not eaten (`FISHING_PROTOTYPE.md:40-43`).
- [Author decision, as recorded in the naval docs] "Fish is a distinct food, with its own stock, consumption and presentation. Do not implement the old proposal to disguise native meat as fish" (`COASTAL_STRUCTURES_AND_FISH.md:43-44`).
- What a complete fifth food needs (consumption at every ration level, variety and popularity) is listed at `COASTAL_STRUCTURES_AND_FISH.md:177-190`. APIShared does not supply that yet; xCara's Honey & Candles does it for Honey ("xCara's existing chains and how this spec fits them", item 2).

**4.7 Market and trade screen.** [Current build, Medium]
- The custom good is projected into the native trade screen, app submode 57, without a duplicate grid, duplicate buttons or a duplicate gold label (`ADDING_GOODS.md:35-54`). Values are written after `FatControler.NoesisGUIUpdateChecksInGame`, because the native refresh overwrites them each update (`:56-59`).
- The arrow order is one list, with Medium inserted between Leather and Heavy (`:69-83`).
- Every trade command while the custom good is selected goes to the custom handler, so it can "never fall through and purchase Heavy" (`:85-91`).
- Trading is manual only. The native auto-trade switch is hidden (`:100-105`).
- Prices are 30 buy / 15 sell per suit, in lots of 5, or 25 with Shift (`:20-22`).
- A successful trade plays native legacy sound 26 once (`:203-209`).
- Price rule from the prototype: buy must stay above sell, or players can loop buy and sell for profit (`LEDGER_PROTOTYPE.md:66-68`).
- **Going forward:** APIShared `MarketSelections` generalizes this pattern (develop). Your mod still owns the item, the prices, the storage and the transaction (`@develop docs/THIRD_PARTY_GUIDE.md:1757-1761, 1788-1801`).

**4.8 Scenario and mission switches.** [Author decision] The author asked on 2026-10-08 for goods enable/disable options in custom scenarios and skirmish, and for score entries (`goods-integration/README.md:3-5`). [Current build, Goods 0.1.x]
- Medium uses the unused fifth cell of the armor row in the native traded-goods matrix, styled as the native Heavy button. All/None includes it (`:35-38`).
- The rule is saved separately through `ModSaveDataAPI` in maps and saves (`:38-40`). It has three values: Legacy, Allowed and Disabled.
- A legacy map allows Medium only if all 20 native tradable goods are allowed, so an old restricted mission is not bypassed (`:42-46`).
- Disabling trade leaves production and use of stored equipment intact, as in the native menu (`:46-48`).
- Still OPEN: frontend skirmish overrides, starting goods and presets, objectives and resource pickers (`:113-123`).

**4.9 Production.**
- **Medium:** keeps the native Armorer cycle and iron cost, cancels only the Heavy output write, and applies two suits once through native productivity. The observed three-suit trip is two plus the native bonus (`ADDING_GOODS.md:116-120`). A production choice affects the next batch and must not relabel work already in progress (`:116-117`).
- **SE callbacks:** the Armourer callbacks are pre-instruction observations. On their own they cannot safely replace a native deposit (`LAMELLAR_ROUTE.md:24-45`).
- **APIShared develop:** `WithStoredOutput` handles Armory outputs. Each arrival publishes one custom item and subtracts one native cargo unit, or refuses and keeps the cargo (`@develop docs/WEAPON_PRODUCTION.md:99, 111-117`). Custom acceptance skips native weapons-produced counters and achievements (`:127-131`). Producers outside workshops (boats, Hunters, a Butcher) use external cargo, where the framework's remaining quantity is authoritative. Do not keep a second integer count of the cargo (`NATIVE_STORAGE.md:281-284`).

**4.10 Recruitment consumption.** [Current build]
- Until 0.2.4, Medium could be bought and sold but never spent (`ADDING_GOODS.md:157-160`).
- Consumers read and debit the same ledger through an optional reflection contract, `Stock(owner)` / `ConsumeReserved(owner, key, unitGlobalId)` (`:164-168`; `armorer-ui/MediumRecruitmentApi.cs:11-16`).
- The Garrison holds the engine lock across the final check, the native purchase and the debit, and debits before it publishes the receipt. "Do not move debit to a UI update, event observer after publication, or another thread" (`:170-179`).
- Approved consumers are Icon Bearer and Cataphract. Vanguard stays sword + gold (`:160-162`). This supersedes the earlier route note that named a Vanguard Lamellar cost (`LAMELLAR_ROUTE.md:13-14`).
- APIShared does not provide this boundary: native recruitment "still require[s] [its] own qualified native-success and payment boundary" (`@develop docs/NATIVE_STORAGE.md:151-153`). The hold Medium would need is APIShared issue #135 (`SHARED_STORAGE_DUAL_PATH.md:75`).

**4.11 Score screens.** [Current build]
- Goods 0.1.x adds local-player Medium entries for produced, bought, sold and equipped inside the existing result control.
- It does not change the native aggregate, rankings, awards or leaderboards (`goods-integration/README.md:59-66`).
- Saved counters are not rebuilt from older saves (`:63-64`).

**4.12 AI.** [Current build]
- OPEN for every custom good (`goods-integration/README.md:124`).
- APIShared AI market policies cover native goods only (`@develop docs/AI_MARKET_SELL.md:28`).
- For recipe choice there is `TrySetAiNextOption` on AI workshops (`@develop docs/WEAPON_PRODUCTION.md:243-245`).

**4.13 Multiplayer.** [Current build] All three goods are singleplayer only.
- Goods 0.1.1 declares `NetworkMode` 0 (Clientside) because every simulation path is gated to singleplayer (`goods-integration/CHANGELOG.md`, 0.1.1 entry). A plugin without a valid `GUID` in its `info.json` is listed to lobbies as a gameplay mod (`ISSUES.md:441`, FWP-U-36).
- APIShared pooled storage can run in real multiplayer, but only from a native tick or an authenticated Chore callback, with identical catalogs on every peer. It transports no commands (`@develop docs/NATIVE_STORAGE.md:69-72`; `docs/API_CATALOG.md:34-35`).
- Stockpile sectors, external cargo and custom workshop output refuse multiplayer (`NATIVE_STORAGE.md:254-256, 735-740`; `WEAPON_PRODUCTION.md:139-142`).
- The plain `CustomGoodsInventory` checks save bytes before a multiplayer load but "does not synchronize later changes" (`CUSTOM_GOODS.md:140-144`).

**4.14 Icons, buttons, wording.** [Current build]
- Production buttons reuse the native radio-button framing with separate normal, hover and checked images. Counts are not clickable (`ADDING_GOODS.md:211-218`).
- Trade art is a separate crop that fits the native 75x73 logical slot. A padded inventory image is not reused (`:220-226`).
- Custom names and error strings are English only for now (`:228-230`).
- [Author decision, 2026-12-10] Static 2D art is made with the `shc-nanobanana-assets` skill. Game sprites are templates only and never ship. Each paid batch needs the author's yes on count and price (`art/2D_ASSETS.md:3-6, 25-31`).

### 5. Design completions (Specified by Claude)

1. **Build new goods on APIShared NativeStorage, not on another private ledger.** Reasoning:
   - Only one capacity owner can exist per process (4.2), and every private ledger has had to solve retries, capacity, losses and saving again from scratch.
   - The shared service already does all of that atomically, and xCara already contributes to it (#209).
   - Until a release includes NativeStorage and the author installs it, develop against `develop` and ship nothing to players. To support both cases, copy Medium's approach (`SHARED_STORAGE_DUAL_PATH.md:12-21, 36-38`): a startup reflection probe, a default-off flag, and APIShared types kept out of code that loads on older versions.
2. **Pick the storage kind from the building the good belongs in.**
   - Armory goods: `TryRegisterGood(..., Armory)`, plus `WithStoredOutput` when a workshop makes them.
   - Granary foods: `TryRegisterGood(..., Granary)`. Granary storage alone does not make a good edible, so food consumption is a separate feature that needs an APIShared extension and the author's balance approval.
   - Raw materials: stockpile sectors.
   - Do not reuse a native good unless the game already gives it the same meaning. Cow hides is the only case in this project.
3. **Rawhide stays on native good 5 for now.** Reasoning:
   - It is a real, saved Stockpile good that the native Tanner already consumes.
   - A virtual stockpile sector would duplicate it, would be singleplayer only, and still has no hide pile under VanillaFill.
   - The author's choice is tentative: "We'll try to use stored cow hides I guess" (Chat 23:06Z). Ask them to confirm it (open decision 6). Who owns the Rawhide plugin is a separate ruling (`OWNERS.md:67`, "NEEDS AUTHOR RULING").
   - Gaps to close: pile art (5 below), a market entry through `MarketSelections`, and a check of what vanilla UI and AI do with good 5 in a Stockpile [unverified].
4. **Market defaults.**
   - Native-style lots of 5, or 25 with Shift.
   - A per-unit buy price above the sell price.
   - A place in the one ordered arrow list next to the nearest native relative.
   - Manual trading only until auto-trade has its own saved thresholds.
5. **Custom Stockpile art.** APIShared has no custom look for claimed sectors, but xCara Core 1.0.0 already draws one: a `VanillaFill` placeholder, then their own stack graphics through `LordVariantPackage.CreateForTiles` on claimed sectors only, as presentation only (CrynCara/CrusaderDE `xCara_Core/src/StackArt.cs` lines 3-11 and 65). Use or generalize that route, with the 2D skill supplying the atlas, before proposing a new APIShared one. Never use a global `Override/Atlas`, because it would also change the vanilla good.
6. **Scenario switch for every tradable good.** Reuse the Legacy/Allowed/Disabled rule and the conservative legacy default from 4.8. The better route is to propose a generic version to APIShared, since it has none.
7. **Recruitment.**
   - Debit only inside the recruit payment callback, under the engine lock, before the receipt is published.
   - With NativeStorage, debit through an exchange with gold delta 0 at that boundary.
   - Do not ship custom-good unit costs on APIShared stock until the #135 hold exists.
8. **AI.**
   - In the first release, AI neither makes nor buys custom goods, unless a resource section says otherwise (Medium rule 21 plans a Byzantine AI adapter; Rawhide 0.1.2 already acts for every owner, AI included).
   - Any unit that AI lords should field needs a native-goods fallback bill, or must be excluded for AI. Which AI lords recruit such units is [unverified].
   - Reasoning: APIShared has no AI path for custom goods. xCara Core's AI players with a market sell surplus own goods over their AIC limit (CrynCara/CrusaderDE `xCara_Core/README.md` line 21), which covers selling, not making goods or paying recruits with them.
9. **Multiplayer.** Ship singleplayer only, with a per-call gate and an honest `NetworkMode`. Claim multiplayer only after a native-tick/Chore route and identical catalogs are tested on two machines.

### 6. Checklist: adding a new good

1. **Pick the identity.**
   - Reuse a native good only if the game already gives it the same meaning (cow hides).
   - Otherwise register an owner GUID plus a local ID.
   - Never add index 25 or higher, never send a made-up ID into native code, and never relabel a native good (`ADDING_GOODS.md:3-7, 86-91`).
2. **Write the good's rule card:** name, storage building or pool, buy/sell per unit, lot size, inputs, timing and yield, mission availability, consumers. Keep availability, market ownership, gold/space/stock and lot as separate checks (`ADDING_GOODS.md:9-20`).
3. **Register at Unity startup.**
   - Use `NativeStorage.TryRegisterGood` or `TryRegisterStockpileGood` (StackSize, Look), before the first mission.
   - Declare the minimum APIShared release that exports those calls (`@develop docs/NATIVE_STORAGE.md:11-16, 258-262`).
   - Probe by reflection if the mod must also load on older APIShared.
4. **Save everything that matters:** counts, production phase, carried quantity and selections, through `VersionedSaveData` or NativeStorage's own record.
   - Refuse damaged or too-new data without writing an empty record over it.
   - Test old saves, map switches, destroyed, captured and reused buildings, and carrier death (`ADDING_GOODS.md:107-114`; `CUSTOM_GOODS.md:109-116`).
5. **Credit production only from a verified trigger:** a workshop `WithStoredOutput` delivery, or an external-cargo deposit after proven arrival. Never from a stock difference. A recipe switch affects the next batch only (`ADDING_GOODS.md:116-120`; `NATIVE_STORAGE.md:281-299`).
6. **Share capacity with native goods.** Use one capacity owner per process. A UI label is not inventory (`ADDING_GOODS.md:122-126`; `NATIVE_STORAGE.md:782-786`).
7. **Give the good its own world look, separate from native goods.**
   - Stockpile: `VanillaFill`, `VanillaPile` or `EmptyPad`. Warn players about the vanilla re-save loss.
   - Armory: audited frame IDs scoped to the Armory animation, rechecked with `verify_rack_identity.py`.
   - The visual budget never changes inventory (`ADDING_GOODS.md:128-151`; `NATIVE_STORAGE.md:675-683, 727-733`).
8. **Make the art with the `shc-nanobanana-assets` skill.**
   - Separate inventory, hover, checked and trade crops, each sized to its native slot.
   - Counts are not clickable.
   - Record source, size and hash, and add a CREDITS line (`ADDING_GOODS.md:211-226`; `art/2D_ASSETS.md:25-39`).
9. **Market.**
   - Enter through `MarketSelections` or the native panel, with no overlay or duplicate controls.
   - Insert the good in the single arrow order and test both directions across every boundary.
   - Consume every command while the good is selected.
   - Trade the whole lot or nothing in one exchange that includes the gold change.
   - Play native sound 26 once after a commit. Keep trading manual only (`ADDING_GOODS.md:27-105, 203-209`; `NATIVE_STORAGE.md:76-110`).
10. **Scenario switch.**
    - Store a separate map rule (Legacy/Allowed/Disabled) with a conservative legacy default.
    - Never send the custom ID to `Scenario_Set_Trading` (`goods-integration/README.md:28-48`).
11. **Recruitment.**
    - Check and debit inside the payment callback, under the engine lock, before the receipt.
    - Recheck every unit in a bulk order.
    - Test buy 5, recruit 5, refused sale of spent stock, buy 5, recruit again (`ADDING_GOODS.md:155-201`).
12. **Score.** Add your own result entries from real events only. Leave the native totals and awards alone (`goods-integration/README.md:59-66`).
13. **AI.** Write down explicitly what AI does with the good; the default is nothing. Give AI-fielded units a native fallback (section 5, item 8).
14. **Multiplayer.** Gate singleplayer per call. Set `GUID` and `NetworkMode` in `info.json` (`goods-integration/CHANGELOG.md` 0.1.1; `ISSUES.md:441`).
15. **Localization.** Keep labels out of saved state and plan localization keys (`ADDING_GOODS.md:228-230`; `CUSTOM_GOODS.md:21`).
16. **Verify in this order:**
    - offline behavior checks for ordering, restrictions, ownership, life cycle, prices, capacity and failures
    - a warnings-as-errors build
    - a guarded install from a commit, with receipt and rollback
    - whole-install AbiCheck
    - a silent background launch
    - the author's in-game matrix (`ADDING_GOODS.md:232-271`)

    "Offline passing checks are evidence for the logic and pinned interface, not proof that the game displayed the screen" (`ADDING_GOODS.md:269-271`).

## How our 2D units carry things (the 3D route)

**Short version.** Stronghold Crusader DE has no 3D units. Every worker is a set of pre-drawn 2D frames, and "carrying something" is just a different block of frames in that worker's sprite file. We have used two ways to make a worker visibly carry a new good:

- **Route A, hybrid (in the game today):** keep the game's own worker frames, render only the carried object from a 3D model, paste it into every frame, and swap those frames in at draw time for the one worker who is really carrying our good. This is how the Armorer carries Lamellar.
- **Route B, fully 3D (still in 3D review):** build the whole worker in 3D (body, clothes, animation, prop) and render every frame. This is the land fisherman with his fish tub, and the route xCara already uses for their own units (their Dervish skin, CrynCara/CrusaderDE `xCara_DervishSkinDE/README.md` lines 5-8 and 26-33).

Both routes end the same way: an atlas (one big image holding many frames), a matching team-colour mask image, and a small BepInEx plugin hook that draws our frame instead of the native one.

Naming note: the design calls the good **Lamellar**; the art folders and code call it **Medium armour**, one good covering scale mail and lamellar (`shcde-byzantine-mod/art/medium_armor/README.md` line 19).

### Where each carry stands (current build)

| Carry | Route | State | Evidence |
|---|---|---|---|
| Armorer carrying Lamellar to the Armoury | A | 256 walking frames built and installed inside the ByzantineArmorerUI plugin since 0.2.1. The agent has reviewed every frame on contact sheets. **The author's in-game walk review is still pending.** Local install only, because the frames contain Firefly pixels (see "Distribution limit"). | `shcde-byzantine-mod/art/medium_armor/approval_status.json` (`carry_walking`), `art/medium_armor/carry_walk_r4_receipt.json` |
| Land fisherman carrying the fish tub to the Granary | B | Round 6 3D candidate. The author rejected rounds 1 to 5. No sprites rendered, nothing installed. In the game today the catch is walked by a native Hunter-type worker (chimp type 6) with native art. | `shcde-naval-mod/art/fishing/LAND_FISHERMAN_CARRY_R6.md` lines 38-40; `shcde-naval-mod/runtime/src/FishingController.cs` lines 180-189 and 250-257; `shcde-script-extender/src/SHCDESE.BepInEx/Interop/Enums.cs` lines 72-80 |
| Hunter carrying Rawhide to the Stockpile | none yet | [Author decision] 2026-10-11 (Chat 22:47Z), design only. No art and no trip. | `shcde-byzantine-mod/docs/design/LIVESTOCK_ECONOMY.md` lines 27-31 and 74-78 |
| Tanner fetching Rawhide from the Stockpile | none yet | Installed Rawhide 0.1.2 moves hides by bookkeeping only, "not yet the intended visible worker pickup trip". | `shcde-byzantine-mod/runtime/livestock/rawhide/README.md` lines 3 and 7 |
| Butcher carrying Meat and Rawhide | none yet | No Butcher worker or building art yet. Pig and sheep exist only as Quaternius CC0 donor models. | `shcde-byzantine-mod/art/livestock/README.md` lines 1-22 |

### Game facts every carry has to match

- **Workers run on native frame blocks.** A walking block has 16 phases x 8 facings, plus an in-between "x" frame for each one: **256 images per carry block**. Slot = base + 8 x phase + facing. The Armorer's blocks are: empty/tool walk 0-127, finished armour 128-255, iron 256-383 (`shcde-byzantine-mod/art/medium_armor/README.md` lines 76-79). The game asks for "image" numbers equal to slot + 1 (`runtime/economy/MEDIUM_ARMOR_RESEARCH_2026-10-02.md` line 60; `llm-art-pipeline/docs/SHCDE.md` section 4).
- **Facing order:** 0 right-back, 1 right, 2 right-front, 3 front, 4 left-front, 5 left, 6 left-back, 7 back (`llm-art-pipeline/docs/SHCDE.md` section 4).
- **The x frame** is shown after the halfway point of a movement phase (`MEDIUM_ARMOR_RESEARCH_2026-10-02.md` lines 160-162). The Armorer's stride works out to about 1.6 seconds at default speed. That figure is derived from the speed table, not measured live (`art/medium_armor/README.md` lines 83-88).
- **Scale and pivot:** 64 pixels per Unity unit, and the project renders at 57.37 pixels per metre (`llm-art-pipeline/docs/SHCDE.md` section 5), so one Unity unit is about 1.116 m. Every frame has a pivot (the pixel that sits on the unit's ground point), and it must land on a whole pixel and never move from pose to pose (`llm-art-pipeline/docs/SHCDE.md` sections 5-6; `docs/SPRITES.md` section 3).
- **Mask:** the game's `Unlit/TeamColour` shader reads a `_TeamMask` image. Red marks the team-coloured area. Green is a row ramp used to clip the feet when a unit stands behind terrain: `green = clamp(round(189.84 + 2.23457 x (row - pivot_row)), 0, 255)`. `_SpriteCutoff` is 0, or (level + 4) / 20 for each of six clipped levels (`llm-art-pipeline/docs/SHCDE.md` section 7).

### Route A step by step: the Armorer's Lamellar

[Author decision, 2026-10-02] "use only the Viking lamellar chest used by the Varangian. Keep it simple. Extract the game's Armorer and carry animations" and replace the carried armour (`art/medium_armor/README.md` lines 15-19). Keep the workbench animation as it is. Change the carried shield to the lamellar chest with shoulder pieces, carried on its side, in all eight directions (lines 126-129).

**Why hybrid instead of a new 3D Armorer.** The native worker already walks and handles his load correctly, so no new body animation is needed (`MEDIUM_ARMOR_RESEARCH_2026-10-02.md` line 30). Compositing over the original frames also avoids guessing, facing by facing, whether the prop belongs in front of or behind the native arm (line 134).

1. **Source model and licence.** "Viking lamellar armor" by nordwar on Sketchfab, CC BY 4.0, credited in `CREDITS.md`. `build_chest.py` keeps the torso shell, trims the lower flaps, and keeps the original UVs and steel textures (`art/medium_armor/README.md` lines 38-51). `build_carry_r2.py` adds the donor's two shoulder caps and leaves the chest mesh unchanged (lines 131-135).
2. **Pose the prop for carrying.** The prop is a static mesh with no rig. One fixed carry rotation puts the neck forward, the front panel outward at the left hip, and the shoulder width vertical (`art/medium_armor/build_carry_r2.py` lines 123 and 144). After the author's notes, round 3 flattened it to 70% depth with a parent transform and made the steel shinier (README lines 162-176). [Author decision] The R3 static look is approved: "Excellent! Now let's do the in-armory appearance on the rack." (README line 180).
3. **Extract the native worker.** `extract_armorer.py` (UnityPy 1.25.3) exported all 1,184 Armorer colour frames with their exact rects, pivots, pixels-per-unit and hashes. `extract_carry_masks.py` exported the 256 matching native masks (README lines 58-74 and 147-155). Native pixels stay in a git-ignored folder (`art/medium_armor/.gitignore` line 1).
4. **Render the prop once per facing, at native size.** This uses headless Blender 4.4 with Cycles: 64 samples, no denoising, 0.75 px filter, Standard view transform, transparent background. The camera is orthographic (no perspective), 30 degrees above the ground, and never moves; the prop turns instead, to azimuths -135, -90, -45, 0, 45, 90, 135 and 180 for facings 0-7. Each view is a 64 x 64 image at the project's 57.37 px per metre, lit by the shared "native-v7" light preset in `art/hoplite/sprites/sprite_config.json` (`build_carry_r2.py` lines 76-130).
5. **Composite into all 256 frames** (`art/medium_armor/build_carry_walk_r4.py`):
   - Find and erase the old carried shield. Its blue paint is colour-keyed, and a per-facing outline is drawn by hand on phase 0 (`preview_carry_r2.py` lines 99-116).
   - Follow the upper body's small sway between phases by trying shifts of up to 5 px, and move the masks with it (`track()`, line 29).
   - Fill holes the shield leaves over the legs with pixels from the same-phase empty-handed walk frame (line 71).
   - Paste the prop at a per-facing centre (`preview_carry_r3.py` line 11). It goes **behind** the body for facings 0, 1, 2 and 7, and **in front of** the torso for 3-6 (line 76).
   - Paste the native hand and forearm back on top with a hand-drawn per-facing mask, so the fingers hold the prop (line 78).
6. **Team colour.** Outside the replaced area the worker keeps its original mask. The steel prop gets zero team colour. The green foot-clipping ramp is refitted from the native mask so terrain clipping still works (lines 79-90; receipt `team_mask`).
7. **Shadow.** The native carry shadow is kept, and no second shadow is pasted (receipt `shadow`). If a new prop's outline differs a lot from the old one, clean the old shadow as well, or "a shield-shaped mark" remains (`MEDIUM_ARMOR_RESEARCH_2026-10-02.md` lines 150-153).
8. **Pack.** The result is a 1760 x 2336 colour atlas plus a same-size mask: a 16 x 16 grid of 110 x 146 cells, pivot at pixel (46, 112) counted from the top, 64 px per unit. Cell = (phase x 2 + x-flag) x 8 + facing (`build_carry_walk_r4.py` lines 93-98; `runtime/economy/armorer-ui/MediumVisualPlan.cs` lines 37-43). Every cell was checked for clear margins (receipt `coverage`).
9. **Review.** The scripts produce eight looping GIFs and four contact sheets covering all 256 frames (`build_carry_walk_r4.py` lines 99-113). The agent has inspected them. The author's in-game review is pending (`approval_status.json`, `carry_walking`).

### How the game shows it: the runtime swap

All of this is in `shcde-byzantine-mod/runtime/economy/armorer-ui/MediumWorldArt.cs`:

- **Loading.** At startup it loads `carry.png` and `carry_m.png`, refuses them if their size has changed, and cuts them into 256 sprites (lines 37-43).
- **The hook.** It places a **post-hook** (our code runs right after the game's own function) on the game's managed `SpriteMapping.SetBodySprite`, the call that puts a unit's frame on screen (lines 50-55 and 114-116). Because the game draws normally first, colour, transparency and draw order stay native.
- **Renderer binding.** Script Extender events `UnitR3EventHooks.OnUnitUnityVisualSpawn`, `Interpolate` and `Remove` tie each on-screen sprite renderer to a live unit slot (lines 58-78).
- **The per-worker test.** The sprite is replaced only when it belongs to the Armorer's file (GM 102) **and** this exact worker is carrying a Medium batch right now. The plugin checks this by looking up the worker's global ID in its own saved economy ledger: same owner, phase Carrying, quantity above zero (lines 104-112 and 121-123). An Armorer making Heavy armour keeps native art. Changing a workshop's mode cannot relabel a load already in transit (`MEDIUM_ARMOR_RESEARCH_2026-10-02.md` line 310).
- **Materials.** It builds seven materials so the native shader still tints team colour from our mask and still clips the feet at all six terrain levels (lines 125-133).
- **Repaint.** If a worker starts or stops carrying while standing still (frame number unchanged), it forces a repaint (lines 68-71).
- **Limits.** Singleplayer only (line 106).
- **Proof.** It writes one log line the first time a carry frame is actually drawn (line 134). That line is the in-game evidence.

The same post-hook pattern draws our custom soldiers (`llm-art-pipeline/runtime/src/UnitSprites.cs`, public) and our ships (`shcde-naval-mod/runtime/src/ShipSprites.cs` line 15). The public version adds a guard: if another mod has already changed that sprite, it leaves it alone (`UnitSprites.cs` lines 226-229).

### Route B: the land fisherman (fully 3D)

[Author decision] The author asked for a Quaternius fisherman who returns from fishing and carries Fish to a granary (`shcde-naval-mod/docs/FISHING_PROTOTYPE.md` lines 11-13).

1. **Sources and licence.** Quaternius Male Peasant outfit, Universal Animation Libraries 1 and 2, and hair, all CC0 (`shcde-naval-mod/art/fishing/SOURCES.md` lines 16-28). Mackerel model by Randibu, CC BY 4.0 (lines 29-35).
2. **Rig and animation.** Quaternius' `Walk_Carry_Loop` (61 samples at 30 fps, 2 seconds) is retargeted (copied from one skeleton to another) onto the fisherman's 65-bone rig. Neither the outfit mesh nor the source clip is edited (`LAND_FISHERMAN_CARRY_R1.md` lines 3-9). Round 2 fixed boots sinking into the ground by adjusting only the rig's height each frame (`LAND_FISHERMAN_CARRY_R2.md` lines 8-15).
3. **Attaching the prop.** The tub is parented to the rig, and its position in each frame is computed from the two hands. A 4% width change absorbs the small change in hand spread. The fish are children of the tub, so they move with it (`LAND_FISHERMAN_CARRY_R3.md` lines 10-14). Round 6 changed only the hand and thumb pose (`R6` lines 8-14).
4. **Checks.** A triangle-collision test over 121 half-frames finds zero body/tub overlaps. A separate palm-support check still fails its gate (`R6` lines 29-36).
5. **What the author's reviews taught us.**
   - R1: the basket clipped the hands.
   - R3: "In his arms, not resting on his fingertips."
   - R4: "No handles on the basket, he's cupping with his hands and arms from the bottom. Make it bigger to fit to the palms and rest against the chest."
   - R5: the tub was still too small, with the hands cupping empty space.

   (R2 line 3, R4 lines 5-9, R5 lines 3-5, R6 lines 3-4.) Passing the collision test did not mean the tub looked carried; the rendered side view was the real test (R3 lines 32-34).
6. **Not done yet.** There are no eight-facing sprites, no atlas and no install. The donor walk's toe-first steps and backward lean are still open (`R6` lines 38-40). The 3D-APPROVED gate needs the author's approval from several angles in the game's renderer (`shcde-naval-mod/art/fishing/APPROVALS.md` line 3).

### Export chain for a fully 3D worker (public repo `llm-art-pipeline`)

Once a 3D worker is approved, the public repo has the whole chain from render to game (`llm-art-pipeline/README.md` lines 25-34 and 208-222):

| Step | Value or tool | Where |
|---|---|---|
| Camera | Orthographic, 30 degrees elevation, fixed. Turn the model, not the camera. | `docs/SPRITES.md` sections 1 and 8 |
| Scale | One px-per-metre value per rig, calibrated so the head top matches native art (the native Pikeman's helmet top is 84-85 px above the pivot). Ours is 57.37. | `docs/SHCDE.md` section 5 |
| Canvas, pivot | Fixed 384 x 384 canvas, fixed whole-pixel pivot, 2 px clear margin. Enlarge the canvas; never shrink the model. | `docs/SPRITES.md` section 3 |
| Render | Cycles, 64 samples, no denoising, 0.75 px filter. Standard view transform for colour, Raw for the mask. | `docs/SPRITES.md` section 4 |
| Team colour | Team areas render as neutral grey in the colour pass and flat red in the mask pass. | `docs/SPRITES.md` section 7 |
| Shadow | The posed mesh flattened onto the ground with a shear of (0.035, -0.09), drawn black at 149/255 opacity, rendered at 3x and scaled down. | `docs/SPRITES.md` section 6 |
| Finish, pack, check | `render_sprites.py`, `finish_sprites.py`, `pack_atlas.py --slot-map`, `validate_sprites.py` | `tools/` |
| In game | BepInEx plugin with the `SetBodySprite` post-hook | `docs/RUNTIME.md`, `runtime/` |

The public plugin decides whether to draw custom art from a tag set when a unit is placed with an editor button (`docs/RUNTIME.md` section 2). For workers, that test has to become "this worker is carrying my good right now", as `MediumWorldArt.cs` does.

### Distribution limit (read before choosing a route)

[Current build] Firefly refused permission to use its assets on 2026-09-24. Our rule is that extracted game art is a template only, and "Only newly generated pixels ship" (`shcde-byzantine-mod/art/2D_ASSETS.md` lines 29-31).

- **Route A** frames contain the native Armorer's pixels. Our package therefore labels them "Firefly Studios game assets; local installation only" (`runtime/economy/build_armorer_ui_package.py` line 47).
- **Route B** frames come entirely from CC0 and CC BY sources, so they can be distributed with credits.

### Practical path for xCara (Specified by Claude unless marked)

**What to reuse from the public repo** (`github.com/Ensrick/llm-art-pipeline`, MIT licence, text only, no assets):

- `docs/SHCDE.md`: slot maths, facings, scale, mask channels.
- `docs/SPRITES.md` with `tools/render_sprites.py`, `finish_sprites.py`, `pack_atlas.py` and `validate_sprites.py`: renders either a full worker or just a prop.
- `runtime/src/UnitSprites.cs`: the template for the draw hook. Replace its identity test with a carry test.
- `tools/anim_cookbook.py`, `attachment_sockets.py`, `gear_kit.py` and `grip_quality.py`: only needed if you go fully 3D.
- **Not public, and needed to rebuild Route A:** the compositing scripts (`shcde-byzantine-mod/art/medium_armor/build_carry_*.py` and `preview_carry_*.py`, untracked), the runtime selector `runtime/economy/armorer-ui/MediumWorldArt.cs`, the "native-v7" light preset (`art/hoplite/sprites/sprite_config.json` lines 24-29), the per-facing prop centres (`CENTERS`, `preview_carry_r3.py` line 11) and the hand-drawn per-facing hand and shield masks. The steps above describe them, but these inputs must be published, generic and with no native pixels, before anyone else can rebuild Route A ("Carried-goods worker sprites", section 7 step 2). A general-purpose, asset-free compositing tool could be ported to the public repo; that is a proposal and has not been done.

**What to install:**

- **Route A:** Python 3 with Pillow and numpy, and a sprite extractor: UnityPy in a virtual environment (used by our scripts and by the Nano Banana skill's `extract_sprites.py`), or the Script Extender's Sprite Previewer (`shcde-script-extender/docs/guides/asset-api.md`, "Finding Sprite Names"). Blender 4.4 only to render the prop.
- **Route B:** everything above, plus Blender 4.4 and a CC0 rig and animation library (Quaternius UAL).
- **Runtime:** a .NET SDK that can target net481, BepInEx 5 and the Script Extender (`llm-art-pipeline/README.md` lines 92-110).

**What 2D-only tools can do and what needs 3D:**

| Asset | Tool | Why |
|---|---|---|
| Stockpile piles, granary food, armoury rack displays, goods icons, build buttons, building tiles | Nano Banana skill | One view, static (`shcde-byzantine-mod/art/2D_ASSETS.md` lines 3-6) |
| A carried prop seen in 8 facings | A 3D render of a static prop is preferred | One lit model gives 8 consistent views for free; an image model is not guaranteed to draw the same object 8 times. Mirroring 3 drawn views would flip the lighting, which comes from one side (`llm-art-pipeline/docs/SPRITES.md` section 5). |
| A new-looking worker or a new action (for example net casting) | Full 3D | Every frame of every block has to be drawn |

**Fallbacks, cheapest first:**

| Option | Work | Trade-off |
|---|---|---|
| F0. No new carry art: the worker shows an existing native carry block (for example the Hunter's own meat carry on his Rawhide trip) | None | Players cannot see what is being carried. Good enough to prove the economy works. |
| F1. Script Extender atlas override of one carry block: `Override/Atlas/<gm file>/` with a partial atlas. Frames are named `body_<file>-<slot>`, and in-between frames end in `x` (`asset-api.md`, "Partial Overrides"; `GameAtlasManagerAPI.cs` lines 374 and 383; read from the local 2.12.0 checkout) | No code | Applies to every worker of that type in every match, and the last-loaded mod wins. Only usable if that block is always our good. To be shareable it must be redrawn from scratch. |
| F2. Route A composite plus a per-worker hook | One prop render, 8 hand masks and a few review rounds. Lamellar R2 to R4 took 2026-10-02 to 2026-10-03. | Closest to the native look. Local only, unless the frames are redrawn or built on the player's PC from their own game files. That "generator" idea (`ranger-sprite-prototype/FIREFLY_PERMISSION.md` lines 46-47) has not been built for carries. |
| F3. Route B, a fully 3D worker | Heaviest. The fisherman has taken 6 rounds and is not approved yet. | Fully distributable. If only the carry block is redrawn, the worker changes style when he puts the load down, so a native worker would need every block redrawn. |

**Recommended order:**

1. Build each economy route with F0 so it plays and saves correctly.
2. Make the static art with Nano Banana.
3. Have the economy layer keep a saved per-worker record (worker global ID, good, quantity, phase). The art layer only reads it, as `MediumWorldArt.IsCarrying` does. For Rawhide, `OnHunterDropOffMeat` alone identifies a delivery, not a carcass (`LIVESTOCK_ECONOMY.md` lines 74-78), so the ledger has to supply this record.
4. Add carry art one worker block at a time with F2 for local testing. Then choose a distribution route: a generator, or a full redraw.
5. Go fully 3D only for workers that should look new, such as the fisherman.

**Who makes which set** [Specified by Claude; the author confirms, open decision 33]:

- Route A Armourer (Medium): the author's side.
- Hunter and Tanner hide sets: xCara, once "Carried-goods worker sprites" section 7 step 2 has published Route A; the author's side until then.
- Butcher worker and the pig and sheep sprite banks: xCara by default, on Route B, which they already use (their Dervish skin), with the author's verdict. The v1 Butcher uses native Hunter frames plus the hide composite (Butcher section 5).
- Land fisherman, tub and fishing boat: the author's side (the 3D rounds in shcde-naval-mod).

### Gaps found (proposals, Specified by Claude)

- **No shared carry-art service.** I searched APIShared's docs and source (origin/main, 2026-12-10) for "carry" and `SetBodySprite` and found nothing. Several mods hooking `SetBodySprite` separately can overwrite each other, and `MediumWorldArt.cs` has no "another mod changed it" guard, unlike the public `UnitSprites.cs`. Proposal: one shared hook in APIShared where a mod registers its sprite file, native slot block, a test ("is this worker carrying good G"), and its atlas. The service would keep the back-off guard and log one line on the first draw.
- **Multiplayer.** The Medium carry art is singleplayer only (`MediumWorldArt.cs` line 106). A shared service would need the carry record synchronised between players.
- **Unmeasured native blocks.** The carry slot blocks for the Hunter, the Tanner and any Butcher stand-in have not been extracted [unverified]. Extract them with the same tools before planning frames.
- **Unreviewed quality.** The Lamellar carry walk still awaits the author's in-game review, so Route A's visual quality is proven only at contact-sheet level. "Carried-goods worker sprites" (section 7) reports that the live ArmorerUI 0.2.7 folder holds the same carry atlas hashes as the R4 receipt (read-only check, 2026-12-10), although `shcde-byzantine-mod/CURRENT_STATUS.md` line 75 still names 0.2.6.

## xCara's existing chains and how this spec fits them

**Status, 2026-12-10.** xCara published three mods in their public repository on 2026-12-10: xCara Core, Honey & Candles and Sheep & Cloth, all 1.0.0 (GitHub `CrynCara/CrusaderDE`, commit 23c0af33be, "Add xCara Core, Honey & Candles and Sheep & Cloth 1.0.0 (needs APIShared 0.87.0 or newer)"). Paths in this section are in that repository unless another is named. All three are "Single player and editor only" (`xCara_Core/README.md` line 11) and need APIShared 0.87.0 or newer with `NativeStockpileGood` (line 29). The newest APIShared release is 0.84.1 and the author's game has 0.84.0, so they cannot run in the author's game yet. Several of them already do things this spec plans, and a few conflict with it. The facts below are [Current build] for xCara's release; everything under "Where they meet this spec" is [Specified by Claude] and needs the author's and xCara's agreement (open decision 36).

**What their mods already do**

| Mod | What it adds | How, in the source |
|---|---|---|
| xCara Core | Own Stockpile goods with their own stack graphics, a Stockpile panel line and a Market resources tab (`xCara_Core/README.md` line 20); AI players with a market sell surplus own goods over their AIC limit (line 21); every extra build button on one grid per page (line 22); own-goods lines placed at PanelX / PanelY 190 / 20 (line 44) | Stack art starts as a `VanillaFill` placeholder, then draws through `LordVariantPackage.CreateForTiles` on claimed sectors only, as presentation only (`src/StackArt.cs` lines 3-11 and 65). Button step = min(78, (474 - 72 - start) / (n - 1)) (`src/BuildMenuLayout.cs` lines 7-8 and 22). `BuildingVariant` turns a vanilla building into a variant through a `BuildingStates` table (value 0 is the request, value 1 the state: 0 open, 1 variant, 2 refused), maps it for the AI through an AIV entry and is deterministic (`src/BuildingVariant.cs` lines 1-8); `VariantUi` adds its button (README lines 56-57). Native sites go through the APIShared `NativeSiteRegistry` (README line 62). Its images "contain game pixels but no original game asset files" (README line 66) |
| Honey & Candles | A Beehive on fertile ground; a visible beekeeper carries honey to the Granary and wax to the Stockpile; Honey "is the fifth food: eaten in turn with bread, cheese, meat and apples, counts for variety (five sorts +1 popularity)"; a Candle maker, "a brewery whose brewer fetches wax and brings candles to the stockpile" (`xCara_HoneyAndCandles/README.md` lines 12-17); AI value 102 and mapper 172 (line 23) | The beekeeper is remapped to worker type 14 (the Dairy Farm's cattle farmer) and walks the native cheese route, showing the native cheese loaf (0x4F1); arrivals are booked through NativeStorage `TryExchange` (`src/Imker.cs` lines 6-21). The food group "Beehive.HoneyFood" patches the total food stock at 0xCE1AD, replaces the whole "sorts in stock" function at 0xCB9D0 and patches the variety, rotation and eating code at 0xCEE38 (`src/HonigEssen.cs` lines 6-10 and 75-77); it adds 25 at five sorts in the popularity calculation (line 21) |
| Sheep & Cloth | A Sheepfold, "a hunter's hut on grass whose hunter becomes a shepherd", with a herd of 2 at start and up to 12 that turns wild if the shepherd falls; "Foreign hunters never hunt a kept herd; your own hunters only animals above the breeding stock (6)". A Weaver, "a tanner who fetches no cows but goes to the herd of your sheepfold, shears an animal and weaves 2 woollen goods. The wool grows back in 180 s" (`xCara_SheepAndCloth/README.md` lines 12-16). AI value 7, mappers 174 and 188 (lines 20-21) | The Sheepfold is a marked `STRUCT_HUNTERS_HUT` (mapper 78, 3x3) whose herd is vanilla goats (`src/Schaeferei.cs` lines 1-2 and 30), with a `HunterTargetPolicies` rule "shepherd-hunt" (line 69). The Weaver is a marked Tanner's workshop (mapper 85, 4x4); the group "Weaver.CowSearch" stubs two native calls (at 0x13E452 and 0x13E726) so a marked workshop finds no cow, and the worker is walked with the Script Extender's `MoveToTile` (`src/Weber.cs` lines 1-10, 31, 35 and 37) |

**Art.** xCara renders full units in Blender. Their Dervish skin re-renders all 1592 images of `body_eunuch` in 8 directions with team-colour masks and shadows, from a CC0 MakeHuman/MPFB body, Mixamo animations and their own modelling, and ships "No images from the game" (`xCara_DervishSkinDE/README.md` lines 5-8 and 26-33; Crusader DE modding Discord, thread "xCara builds Stuff", 2026-12-07). That is Route B in "How our 2D units carry things". They do not have the private Route A compositing scripts or a per-worker carry selector.

**Where they meet this spec**

1. **Sheep.** Their Sheepfold already is a sheep pasture, but it differs from the Pasture section in four places: its herd is vanilla goats (Pasture rule 2: goats are not a substitute), it is a 3x3 Hunter's Hut (rule 3: about the Dairy Farm's size), it gives wool through the Weaver (rule 15: no byproduct), and own Hunters may take animals above 6 (rule 21: no Hunter takes pasture animals). Default: one sheep herd, not two. Where Sheep & Cloth is installed, the Arab lord's pasture is their Sheepfold, drawn with the new sheep art; its breeding stock of 6 is the Butcher's floor F there; the Weaver's shearing and the Butcher coexist, because the Butcher never takes an animal at or below the breeding stock and a shorn sheep can still be butchered. Their own-Hunter rule stays as they built it unless the author prefers Pasture rule 21, and the size difference is the author's call. Without Sheep & Cloth, the Pasture section applies unchanged.
2. **Food.** Honey is already a fifth food and patches the native food routines at 0xCB9D0 and 0xCEE38. The Fish eating adapter (Fish section 6.3) needs the same routines, and two mods replacing one routine cannot both work. Default: one shared custom-food service. Generalize their "Beehive.HoneyFood" group into a service, in xCara Core or in APIShared, where each mod registers its food; Honey and Fish both use it. Variety tiers: 2 to 4 sorts pay the native bonus, 5 sorts pay +1 popularity as Honey already does, and 6 sorts pay the same as 5 until the author sets a value (Fish rule 17).
3. **Tanner's workshops and Hunter's Huts used by other mods.** The Weaver is a marked Tanner's workshop and the Sheepfold a marked Hunter's Hut, like the Fishing Wharf and the planned Butcher's Shop. Rule for every hook in this spec on those building types: act only on buildings with this spec's own mark or no mark, never on another mod's variant (Rawhide rule 24, Hunter Rawhide rule 17). Rawhide 0.1.2 does not check this yet (shcde-byzantine-mod `runtime/livestock/rawhide/Plugin.cs:83-97`). Serpens66's BugfixesAndQoL also has an optional patch in the same native Tanner update at 0x13E0B0 (Serpens66/Stronghold-Crusader-DE-Mods `BugfixesAndQoL/UpdateToNewDLL.md` lines 38-46), so Tanner changes are tested with it on and off.
4. **Stockpile panel.** Their Core places own-goods lines at 190 / 20. The author wants resource lists to shrink to fit as an APIShared feature (DM 2026-12-08 11:36-11:37). Default: Rawhide's icon and their goods share that one layout (Rawhide rule 25). The author's one-pile-per-resource idea is "a separate mod idea" (DM 2026-12-08 11:44), which xCara disagreed with; nothing here depends on it.
5. **Building variants and buttons.** `BuildingVariant`, `VariantUi` and `BuildMenuLayout` already do what the Butcher's Shop (a marked Hunter's Post), the pastures (a marked Dairy Farm), the Rouncy Stable (a marked Stables) and the Arsenal icon (FW-25) need: a saved mark, an AI mapping and a button on a shared grid. Default: build those on xCara Core once APIShared 0.87.0 or newer is installed, each with its own variant table, instead of new private placement code.
6. **Moving native workers.** They already take native workers off their routine in three ways: a worker-type remap onto a native route (beekeeper), stubbing the native search and walking the worker with `MoveToTile` (Weaver), and a target-policy refusal (shepherd). Review these before specifying the APIShared worker hold/errand service (Hunter Rawhide section 6, "Holding the Hunter"; Build order step 3).
7. **Versions and multiplayer.** Their mods need an APIShared release of 0.87.0 or newer, the same kind of release this spec waits for ("Build order", "APIShared releases this plan waits for"). Like every resource here, they are single player and editor only.

## Build order

[Specified by Claude] This order starts from what is installed today and follows the dependencies the sections name. "Author's side" means the Byzantine project's own sessions: 3D art, changes to the Byzantine mod's own plugins, and the install gates. Everything else is open to xCara once the hand-over decisions are made.

Nothing here is an install or a release. Every build that goes into the author's game is installed from a commit, under the install lock, with a receipt and a whole-game AbiCheck (shcde-byzantine-mod `AGENTS.md`), and needs the author's go naming the version (shcde-byzantine-mod `CURRENT_STATUS.md` line 3).

| Step | Work | Depends on | Who | Details |
|---|---|---|---|---|
| 0 | Hand-over: ownership rows in `OWNERS.md`, repository access, and work items (S-LIVESTOCK is missing from `PROJECT_WORK_ITEMS.json`) | nothing | Author | "Open decisions for the author", items 1 to 3 (item 4 is a task) and 33 to 36 |
| 1 | Prove what is installed. Medium armour live acceptance. Rawhide 0.1.2 QA: measure the Stockpile capacity for good 5, fix RAWHIDE-01, declare the network mode, rename the label to "Rawhide". The author's Fish Market trade check (N-19) | step 0 for xCara's Rawhide fixes | Author's side runs the checks; xCara fixes Rawhide | Medium armour, section 7 step 1; Rawhide, section 7 step 1; Fish, section 7 |
| 2 | Read-only native audits, in parallel: the Tanner's source decision point; the Hunter's state after a meat delivery; the Dairy Farm herd (Pastures Phase 0); the food-consumption cycle; the Barracks purchase path | nothing | xCara or the author's side | Rawhide section 6; Hunter Rawhide section 6; Pastures section 6; Fish section 7 step 1; Later production mod section 7 step 3 |
| 3 | Shared groundwork: review xCara's worker routes (beekeeper, Weaver, shepherd), then an APIShared worker hold/errand service plus Hunter and corpse IDs on `HunterMeatYield` (tell Serpens). Publish the Route A carry method and run the one-frame generator probe in llm-art-pipeline | step 2 (Hunter audit) for the hold service | APIShared work; the author's side for the art method | Hunter Rawhide section 7 step 2; Medium armour section 7 step 2; Carried-goods worker sprites section 7 step 2 |
| 4 | Show Rawhide: icon and count in the Stockpile panel, the r19 pile drawn in game, the Tanner status line | step 1 | xCara (static art with the Nano Banana skill) | Rawhide, section 7 step 2 |
| 5 | Hunter hide: log-only shadow mode first, then the Stockpile errand and deposit. In the same release Tanners take stored Rawhide first | steps 1 and 3 | xCara | Hunter Rawhide section 7 steps 1 and 3; Rawhide section 7 step 3 |
| 6 | Butcher: gate test, then a cows-only first shop, then the visible Rawhide trip on the shared errand service | steps 1 (RAWHIDE-01), 3 and 5 | xCara; the v1 worker on native Hunter frames with the hide composite, a full 3D Butcher later by xCara | Butcher building, section 7 |
| 7 | Tanner source policy and visible pickup trip, so Tanners can wait for Rawhide while a Butcher exists | steps 2 (Tanner audit) and 3 | xCara, as an APIShared policy | Rawhide, sections 6 and 7 |
| 8 | Pastures: settle the sheep herd with xCara's Sheepfold first, then policy and greybox, then art | steps 2 (Dairy audit), 6 and 7 (the Tanner gate); an APIShared release with PaintEvents and LordCulture for the visuals | xCara, including the animal sprite banks (Route B), after the author's 3D verdict on the donors | Pig and sheep pastures, section 7 |
| 9 | Fishing loop: loss rules, boat cost and spot reservation on naval `main` 0.2.11, a maintained test scenario, then Wharf art, panel and placement preview | an APIShared release of 0.85.0 or newer with #202 before install | xCara, if the author assigns ByzantineNaval | Fishing Wharf, section 7 steps 1 and 2 |
| 10 | Edible Fish through one shared food service with xCara's Honey, then Granary piles; later shared Granary capacity and the AI fishery | steps 2 (food audit) and 9; APIShared 0.85.0; a NativeStorage release for shared capacity | xCara | Fish, section 7 |
| 11 | Visible voyage: boat actions, land fisherman, tub carry | step 9; renders from the author's 3D side | Author's side renders; xCara binds | Fishing Wharf, section 7 step 3 |
| 12 | Imperial Arsenal: javelin limiter, then the building proper, then automatic trips and AI arming; Greek-fire fuel after the Fire stream QA | a Units-side identity, count and kit service from the author's side | xCara; the author's side for Units and the 3D javelin kits | Imperial Arsenal, section 7 |
| 13 | Medium armour onto APIShared (closes P-11), then the Byzantine AI rules | an APIShared release with NativeStorage and `WithStoredOutput`; the AI adapter | Owner of ArmorerUI | Medium armour, section 7 step 3 |
| 14 | Rouncy Stable | the author's yes | xCara; static art | Cheaper horse supply, section 7 |
| 15 | Later production mod: phase 1a, phase 1b, true pike art; phase 2 only if the author switches it on | a lord-status query and a Garrison bill hook added by the Byzantine mod's owner | xCara; the Byzantine owner for the hooks | Later production mod, section 7 |
| Throughout | Carry sprites per worker, once the gameplay works on native frames (fallback F0) | the worker's trip exists | Armourer: the author's side. Hunter and Tanner sets: xCara once Route A is published, the author's side before. Butcher and animals: xCara (Route B). Fisherman, tub and boat: the author's side | Carried-goods worker sprites; "How our 2D units carry things" |

**Why this order** [Specified by Claude]. Rawhide is installed, and every livestock producer deposits into it, so it is hardened first. The Hunter hide is the cheapest real producer (no new building, no new art) and builds the errand service that the Butcher and the Tanner trip reuse. The Butcher starts with cows because cows exist in the game today; pastures need a native audit and new animals first. Fishing and Medium armour wait on APIShared releases, and the Arsenal and the production mod wait on hooks owned by the Byzantine mod, so those can run in parallel as their dependencies arrive.

**APIShared releases this plan waits for**

| Needed | Used by | Status on 2026-12-10 |
|---|---|---|
| A release of 0.85.0 or newer carrying #202 (the versioned save envelope) | Naval `main` 0.2.11 install; edible Fish | Not released (newest tag v0.84.1) |
| A release with NativeStorage and `WithStoredOutput` | Medium armour migration; shared Fish capacity; production mod phase 2 | `develop` only (0.87.0) |
| A release with PaintEvents and LordCulture | Pasture visuals; moving carry hooks onto the paint broker | `develop` only |
| STK1 and VanillaFill (xCara's #209) | Stockpile-sector goods | Merged to `develop`; must ship no later than 0.87.0 |
| A worker hold/errand service; Hunter and corpse IDs on `HunterMeatYield` | Hunter errand; Butcher and Tanner trips | Does not exist yet |
| A recruitment payment hold (issue #135) | Medium recruitment on APIShared stock | Open |

## Open decisions for the author

Each has a default in the sections above, which applies until the author answers.

**Hand-over**

1. Ownership: which plugins and designs move to xCara (`OWNERS.md` lists ArmorerUI and Medium goods under Claude, the Rawhide plugin under Astra, the livestock design and ByzantineNaval under Sol).
2. Access: which private repositories xCara may read (shcde-byzantine-mod, shcde-naval-mod, shcde-landscape-themes), since most cited evidence lives there. The author told xCara "my repo is public" (DM 2026-12-10 13:41), but both hosts of shcde-byzantine-mod reported it private on 2026-12-10; reconcile this (see "Where things are").
3. Rawhide as a standalone economy plugin for every faction, replacing ByzantineRawhide in one install (Rawhide, section 7)?
4. Task, not a decision: propose to Serpens the APIShared worker hold/errand service, Hunter and corpse IDs on `HunterMeatYield`, and later a shared carry-art helper. The author has us act as APIShared maintainer while Serpens is away, with Claude merging our PRs into develop (shcde-byzantine-mod `CURRENT_STATUS.md` line 3); tell Serpens about each change.

**Medium armour**

5. Confirm or override the Medium defaults as a set: native forging time, the whole batch delivered together, 30/15 prices, no other Medium units, carried and stored Medium lost with the carrier or the Armory, AI makes and buys Medium, elite unrecruitable in multiplayer, Medium kept out of native weapons totals, starting stock and objectives deferred (Medium armour rules 8, 9, 16, 18, 20 to 22, 24, 25).

**Livestock and leather**

6. Confirm your tentative choice of native good 5 (cow hides) for Rawhide, "We'll try to use stored cow hides I guess" (Chat 23:06Z), rather than a new APIShared Stockpile good?
7. Remove Rawhide 0.1.2's move of 2 of a cow's 3 hides to the Stockpile when the Hunter hide ships, so direct-slaughter hides stay in the workshop (Rawhide rule 12)?
8. Hunter with no Stockpile room: keep hunting with a backlog of 3 hides per hut, then forfeit (default, Hunter Rawhide rule 15), or pause before the next animal like the Butcher (Rawhide rule 11)?
9. Yields: Butcher cow 6, pig and sheep 2 Rawhide; Hunter deer, goat and camel 1, rabbit and chicken 0, as fixed counts not scaled by bonuses; Butcher Meat 6 per pig or sheep and 12 per cow.
10. Hunter hides for every lord and for AI lords, not only the Byzantine player?
11. One generic rolled-hide carry sprite for every species?
12. Butcher: kill in the pasture, Hunter style (a bow-shot placeholder until his own sprites exist), or lead the animal home?
13. "Use dairy cattle": one switch per shop with Shift for all, and cows only from full dairy farms?
14. May the Butcher ship before Tanners can wait for Rawhide (Butcher rule 15)?
15. Every lord may build the Butcher's Shop; which pasture does a Byzantine lord get (default Pig)?
16. One shared Meat good, or a separate Pork good?

**Fishing and Fish**

17. Fishing work: xCara extending ByzantineNaval (owner of record Sol), or a separate plugin?
18. Boat cost of 15 wood per launch?
19. Fishing boat hull at the approved 15 m scale (about 19 tiles, larger than the warships), or one compressed scale for all ships?
20. Boat rig: lateen (the Yenikapi 14 reference) or a simplified source rig?
21. The carried tub as a load marker, one full tub whatever the quantity?
22. Once Fish is edible: share the Granary's 250 places (reversing the 2026-11-27 lead decision) or keep a separate 100 per Granary?
23. Food variety tiers: 5 sorts +1 popularity, as xCara's Honey already pays, and 6 sorts the same as 5 (default), or other values?
24. Fish price parity at 8 buy / 4 sell per Fish, or keep Fish cheaper?
25. Fish-only diets count as fed?
26. Granary pile art (R18 by default) with 4 trays per pile position (at most 64 Fish drawn), or 1 tray for 4 Fish?
27. May CC BY mackerel renders go to Gemini as Nano Banana references?

**Military supply and horses**

28. The name "Imperial Arsenal" for the Munitions Depot?
29. The Arsenal as a pure service building, or a working Oil Smelter if native production cannot be switched off safely; and approve its measured build cost and footprint.
30. Fire Siphoner fuel: 6 bursts per tank, 1 raw pitch per refill, a full tank at recruitment?
31. Rouncy Stable: yes (cap 4, 1 horse per 60 s, Border Rider 100 gold + spear + leather + 1 light horse), or the fallback of 140 gold + spear + leather with no horse? Is a bow also charged (Rouncy rules 3 and 16)?

**Later production mod**

32. The gold premium, whether horses and pitch stay in gold-only bills, whether the Hoplite may pay a pike, whether phase 2 (axes and javelins) is switched on, and the mod's name and Workshop item.

**Art, xCara's chains and other open points**

33. Who makes which art: the Armourer set by the author's side; the Hunter and Tanner hide sets by xCara once Route A is published; the Butcher worker and the pig and sheep sprite banks by xCara (Route B); the fisherman, tub and boat by the author's side (default, "How our 2D units carry things", "Who makes which set")?
34. Your 3D verdict on the CC0 Quaternius pig and sheep donors (Pig and sheep pastures, section 5).
35. The Arsenal work split: xCara the plugin and 2D art, the author's side the Units identity service, the 3D javelin kits and the install gates (Imperial Arsenal, section 6)?
36. Reconciling with xCara's released chains ("xCara's existing chains and how this spec fits them"): one sheep herd, with their Sheepfold as the Arab pasture where Sheep & Cloth is installed; one shared custom-food service for Honey and Fish; one shared Stockpile panel layout; this spec's buildings on their `BuildingVariant` engine?
37. Medium's one-suit-per-half-cycle variant: keep it deferred (default) or schedule it (Medium rule 9)?
38. The Codex write-up's Tanner points adopted as defaults: a paused (or unstaffed) Butcher still counts as present, and without a Butcher the Tanner takes stored Rawhide first (Rawhide rules 4 and 5)?
39. Scenario and score: Fish trade on the per-map switch, with Fish score rows only once Fish is edible (Wharf rule 31); Rawhide with no score row, and a trade switch only if it becomes tradable (Rawhide rule 22)?

## Where things are

**Access.** Checked on 2026-12-10: the Byzantine source repository is private on both hosts. GitLab `ensrick7/shcde-byzantine-mod` shows no activity since 2026-10-08, and GitHub `Ensrick/shcde-byzantine-mod` has `main` from 2026-10-08 without the livestock files or `ADDING_GOODS.md`. The author told xCara "my repo is public" (DM 2026-12-10 13:41); reconcile that before xCara relies on it (decision 2). xCara has no GitLab account (DM 2026-12-10), so GitHub is the practical route. Files this spec cites that are on neither host yet, and must be committed and pushed first: `docs/design/LIVESTOCK_ECONOMY.md`, `runtime/livestock/` (including `rawhide/`), `runtime/economy/ADDING_GOODS.md` and `LAMELLAR_ROUTE.md` (committed locally, not pushed), `DESIGN.md` (uncommitted changes), `runtime/BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md` (untracked), `art/medium_armor/` (untracked) and this document (untracked). `llm-art-pipeline` is public (GitHub `Ensrick/llm-art-pipeline`, mirror GitLab `ensrick7/llm-art-pipeline`).

**shcde-byzantine-mod** (private): the main mod. This document is `docs/design/CUSTOM_RESOURCES_SPEC.md` (not committed).

- Livestock: `docs/design/LIVESTOCK_ECONOMY.md` (a Codex write-up of the author's 2026-10-11 decisions, and the draft contract); `runtime/livestock/LivestockPolicy.cs` and `runtime/livestock/checks/` (offline policy prototype); `runtime/livestock/rawhide/` (Rawhide 0.1.2: `Plugin.cs`, `README.md`, `native_audit.json`, `review/` art rounds); `art/livestock/` (pig and sheep donors).
- Medium armour: `runtime/economy/ADDING_GOODS.md` (the custom-good recipe), `LAMELLAR_ROUTE.md`, `ARMORER_NATIVE_UI.md`, `MEDIUM_ARMOR_SCOPE.md`, `MEDIUM_ARMOR_RESEARCH_2026-10-02.md`, `DEPOSIT_HOOK_AUDIT.md`; `runtime/economy/armorer-ui/` (`MediumEconomy.cs`, `MediumWorldArt.cs`, `MediumVisualPlan.cs`, `MediumState.cs`, `MediumRecruitmentApi.cs`, `CHANGELOG.md`, `SHARED_STORAGE_DUAL_PATH.md`); `runtime/economy/goods-integration/` (per-map trade switch, score rows); `art/medium_armor/` (carry scripts, untracked).
- Garrison and supply: `runtime/garrison/src/` (`GarrisonRecruitment.cs`, `MediumArmorBridge.cs`, `GarrisonPlacementAction.cs`, `GarrisonBuildButton.cs`); `runtime/ordnance-depot/` (Imperial Arsenal prototype); `runtime/ai/` (Byzantine AI planner, source only).
- Design and balance: `DESIGN.md` (roster and costs; much of it uncommitted in the shared working copy); `runtime/BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md` (untracked); `runtime/BYZANTINE_BALANCE_CANDIDATE.md`.
- Static art rules: `art/2D_ASSETS.md`.
- Project records: `ISSUES.md`, `CURRENT_STATUS.md`, `OWNERS.md`, `PROJECT_WORK_ITEMS.json`, `WORK_LOG.md`, `AGENTS.md`, `CONVENTIONS.md`, `runtime/abi/receipts/` (install receipts).

**shcde-naval-mod** (private: GitLab `ensrick7/shcde-naval-mod`; its configured GitHub remote did not resolve on 2026-12-10): ships, the Fishing Wharf and Fish.

- Design: `docs/COASTAL_STRUCTURES_AND_FISH.md`, `docs/FISHING_PROTOTYPE.md`, `docs/FISHING_VOYAGE_CYCLE_2026-10-15.md`, `docs/FISHING_WHARF_SKIRMISH.md`, `BRIEF.md`, `ISSUES.md`.
- Code: `runtime/src/FishingController.cs`, `FishingModel.cs`, `FishingPlacementAction.cs`, `FishingMarketPanel.cs`, `FishingGranaryPanel.cs`, `ShipSprites.cs`; `runtime/CHANGELOG.md`.
- Art: `art/fishing/` (`APPROVALS.md`, the land fisherman and carry rounds, Granary pile rounds).

**SHCDE-APIShared** (public: GitHub `SHCDE-APIShared/APIShared`; `main` holds releases, `develop` the unreleased work): `docs/NATIVE_STORAGE.md`, `CUSTOM_GOODS.md`, `WEAPON_PRODUCTION.md`, `HUNTING.md`, `BUILDING_STATE.md`, `BUILDING_PANELS.md`, `BUILD_MENU.md`, `PAINT.md`, `SAVE_DATA.md`, `API_CATALOG.md`, `THIRD_PARTY_GUIDE.md`.

**llm-art-pipeline** (public, MIT, text only): `docs/PROCESS.md`, `ANIMATION.md`, `GEAR.md`, `SPRITES.md`, `RUNTIME.md`, `SHCDE.md`, `TUTORIAL.md`; `tools/` (render, finish, pack and validate scripts); `runtime/src/UnitSprites.cs` (the draw-hook template).

**shcde-landscape-themes** (private: GitLab `ensrick7/shcde-landscape-themes`): `DESIGN.md`; `docs/research/animal_native_logic_r1/` and `animal_native_logic_r2/` (native animal and Hunter carry research); `runtime/releases/animals_r6/`.

**crusader-de-tweaker** (public on GitHub `Ensrick/crusader-de-tweaker`; canonical GitLab `ensrick7/crusader-de-tweaker`): `CONFIGURATION_GUIDE.md`, `Config/Core/GoodYield.cs`, `Config/Core/StableTracking.cs`, `Config/Toml/ConfigGenerator.cs` (default Market prices).

**shcde-framework-plan** (local only, no remote): `PLAN.md`, `CHECKLIST.md`, `evidence/INTEGRATION_MATRIX_07089d1.md`, `handoffs/BYZANTINE.md`. Ask the author for excerpts.

**CrynCara/CrusaderDE** (xCara's public GitHub repository): `xCara_Core/`, `xCara_HoneyAndCandles/` and `xCara_SheepAndCloth/` (1.0.0, commit 23c0af33be, 2026-12-10), and `xCara_DervishSkinDE/`. See "xCara's existing chains and how this spec fits them".

**Also cited:** the author's local fork of the Script Extender, `shcde-script-extender` (`src/SHCDESE.BepInEx/Interop/Enums.cs`, `Detours/BulkUnitDetours.cs`, `docs/guides/asset-api.md`; upstream is GitLab `rawra-stronghold-crusader/shcde-script-extender`); Serpens66's Stronghold-Crusader-DE-Mods repository (the `HUNTER_PREY_RULES.md` native audit on its `develop` branch, ImprovedHunters' `README.md` and `TODO.md`, and BugfixesAndQoL's `UpdateToNewDLL.md`); and the author's game install (`BepInEx/LogOutput.log` and the plugins' `info.json` files), which xCara can compare with their own install.

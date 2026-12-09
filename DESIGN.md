# Byzantine mod for Stronghold Crusader: Definitive Edition - design

Only decisions the author has confirmed go in this file. Suggestions stay in conversation until the
author picks them.

## Lord built on the Varangian model - author direction, 2026-10-06

After the rebuilt Lord's armour flickered and his mace grip was wrong, the author asked: "I don't
understand why this model requires 10x the effort of all the other models. Should we start
completely from scratch? [...] starting with a more complete model like the Varangian?" Claude
proposed the Varangian, dressed with the Lord pieces that already behave (helmet, cuirass, belt,
boots and mace), with new cloth built the way the other units' cloth is built. The author:

> Yes, take the Varangian model and animations using the two-handed axe. Replace the axe with
> this mace. No need to scale up the model, we'll just have to make sure the mace fits the hands.

> In-game to make the model bigger, we'll simply render it's sprites at a larger size

- The Lord is the Varangian model with the Varangian's approved Danish greataxe animations; the
  Lord's mace replaces the axe and must fit his hands.
- No 3D scale-up: his larger size comes from rendering his sprites larger.
- Dress him with the Lord pieces that already behave; build his cloth like the other units'.
- The rebuilt Lord of 2026-10-05 and its rigged mantle stay only as an archive.

## Lord rebuilt from scratch on a fresh Quaternius base — author direction, 2026-10-05

After reviewing the R23 strike ("It's jarringly not smooth and continuous. It's very unnatural"),
the author decided:

> Keep all the assets from this. Scrap all animation, and rebuild on a brand new quaternions
> model. Research what is working for all my other models and rebuild from scratch. [...]
> Ideally, all the models should be using the quarternions base and any animation that works on
> one can be used with the others. I also have the Varangian with good greataxe attacks.

The author also said: "This one is lagging so far behind, all the others will be done by the time
we get one animation complete."

- Keep every Lord visual asset: armour, helmet, cape and clasp, mace, jacket, purple trousers,
  colours.
- Scrap all Lord animation: R1-R23, the native control bones and the R16 trial guard. They stay
  only as an archive, never as a base.
- Rebuild the Lord on a fresh Quaternius humanoid, built the same way as the working units.
- Goal for every unit: one shared Quaternius base, so an animation that works on one unit can be
  reused on the others. The Varangian's greataxe attacks are a candidate for the Lord's strike.
- Priority: catch the Lord up with the other units quickly.

## Scope

- **8 new combat units** (raised from 7 on 2026-09-24), costed as a **hybrid of the mercenary
  (gold) and Crusader-style (armoury) economies**; recruited at the Imperial Garrison.
- **Caltrops** (defensive building).
- **Unique seaside landscape objects** (author, 2026-09-24).
- A custom Lord model.
- **4 Byzantine-themed AI lords**, loosely based on history, **ranging from easy to difficult**
  (author, 2026-09-24).
- **No Firefly assets** (author, 2026-09-24): nothing from Firefly's files (art, sound or UI
  graphics, modified or not) is shipped. Firefly's assets may be used as reference for scale,
  style, frame counts and layout. The author approved a **CC0 shared body, outfit and animation
  starter** (2026-09-25); its Quaternius sources and licenses are documented with the files.
  Byzantine unit-specific equipment, sprites, icons, portraits, UI images and audio are developed
  separately for this mod.
- Voice acting: ElevenLabs, with **every line delivered fairly loud and intense** (author, 2026-09-29: "All voicelines should be fairly loud and intense"). Textures: the author (ChatGPT, other image tools, Photoshop).
- **Units must look and feel historically accurate** (author, 2026-09-24).
- **One shared base "man" model** (author, 2026-09-24 and clarified 2026-09-25): complete the
  neutral tunic body, rig and common actions first; every Byzantine unit derives from it with
  modular gear and unit-specific actions. This base is **not yet a Hoplite model**.
  **Outfits and weapons must be easy to swap** on the base model, with proper ways to attach
  weapons, armour and other gear (author, 2026-09-25).
- **Art order (author, 2026-09-26):** placeholder outfits and all animations for every unit first,
  reviewed in-game with rough preview sprites; final sprites, better armour and team colour come
  later. Each animation is finished one at a time and sent to the author for review.

## Costs (current version)

**Mixed costs (author, 2026-09-24):** some Byzantine units are money-only, like mercenaries; some
cost armoury items. Kept simple: no new production chains in this mod.

Rules (author, 2026-09-24):
- **No metal (heavy) armour requirement for any unit in the Imperial Garrison** (the Byzantine barracks). The armoury's
  metal armour item looks like a Crusader item (a shield with a cross). **Exception:** the Cataphract
  costs heavy armour (author, 2026-09-26).
- **No crossbows or swords** for Byzantine units: as drawn in this game they look too Western.
  **Exceptions:** the Icon Bearer costs a sword (author, 2026-09-24); the Vanguard requires a sword
  (author, 2026-09-26).

**Firm so far (author, 2026-09-26):** only the Hoplite's, the Cataphract's and the Border Rider's
weapon and armour costs. The other units' costs below are provisional until the author decides them.

| Unit | Cost |
|---|---|
| Hoplite | **Spear + leather armour** (confirmed firm by author, 2026-09-26) |
| Vanguard | **Gold + sword** from the armoury (author, 2026-09-26; replaces the earlier "no weapon requirements, gold"). |
| Cataphract | **Mace + heavy armour** (author, 2026-09-26; replaces "no armour") **+ horse**. The horse comes from the stables, like Knights. No bow (removed by author, 2026-09-25). |
| Sentinel | **Bow + gold** (author, 2026-09-24) |
| Border Rider | **Spear + bow** from the armoury, no armour (author, 2026-09-26; replaces "gold only") |
| Icon Bearer | **Sword** from the armoury (author, 2026-09-24; replaces the tentative gold-only cost) |
| Varangian | Gold only |
| Fire Siphoner | Gold + pitch (pitch from the stockpile) |

## Naming

- Simple English names that players recognise.
- Must not already be used in game.

## Units

**Official lineup (author, 2026-09-24):** Hoplite, Vanguard, Sentinel, Cataphract, Varangian,
Fire Siphoner, Icon Bearer, Border Rider. Eight units, matching Crusader DE's eight Bedouin units.

| Tier | Unit | Confirmed |
|---|---|---|
| Tier 1 (cheapest) | **Hoplite** | The Byzantine army's main infantry (historical *skoutatos*; the manuals call them *hoplitai*). A durable line-holder with strong arrow resistance and modest but useful melee damage. **Medium speed, not slow** (author, 2026-09-26, replacing "about crossbowman speed"): he **jogs**, carrying the spear picked up and pointed out a little more, and **walks when grouped with slower units**. Current look (author, 2026-09-24): **brown padded/leather-style torso armour over chainmail, a large oval shield, a helmet with a subtle point and mail at the sides, bare hands, and a spear**. This latest armour and shield brief supersedes the earlier round-shield/lamellar concept. **Relaxed idle (author, 2026-09-29):** heels closer together in a relaxed stance; the shield held close, the left hand resting on the shield's rim with the wrist unbent and the elbow not raised ("He needs his heels closer together and a relaxed stance"; "The fist should rest on the rim of the shield"). **Clarified by reference (author, 2026-09-29, a Late Roman figurine photo, not in the repo):** the shield stands on the ground in front of his left leg, leaning against it with its face forward; the open left hand rests palm down over the top of the rim at about belt height, the arm hanging nearly straight; the feet close together, weight even ("shield on the ground hand resting on the top of the rim"). **Stance reversed (author, 2026-09-30):** the rest keeps the existing stance and no step ("The right foot is moving up in such a way he wouldn't have any balance, on second thought, let's leave the stance the same"); the shield angle must be right and the hand must rest on the rim, not hover over it. **APPROVED in 3D (author, 2026-09-30, "That's excellent, I like it"):** candidate D3, commit 229513c: the shield upright on the ground in front of the left leg, the palm on the rim with the fingers over the front edge, the stance unchanged. |
| Heavy | **Vanguard** | Heavy infantry, good anti-cavalry, but not only for fighting cavalry (historical *menavlatoi*, who stood in front of the line). Equipment (author, 2026-09-24): **long spear, light shield and javelins** (the author found many depictions with javelins). The javelins are its **ranged attack: 4 javelins** (the Crusader DE Skirmisher throws one). The javelins are **good against cavalry**. Must feel unique compared to the Hoplite. **Revised (author, 2026-09-26), replacing the long spear:** an **elite, wealthy-looking soldier**, heavier than the Hoplite; "a bit less historical, but very Byzantine". Equipment: **3 javelins**, **a sword and shield** for melee, and a **lamellar coat**. The javelins have **big bonuses against cavalry**; shorter range than other ranged units, but devastating to cavalry when they hit. **Javelins (author, 2026-09-26):** he holds **one javelin in his throwing hand whenever one is ready**; sprites are rendered for **3, 2, 1 and 0 javelins**; with **none left he holds the sword**. **Supply (author, 2026-09-26, replaces timed resupply):** Vanguards **start without javelins**, **get them at a Munitions Depot**, and **cannot reload** any other way. **A trip to the depot fills all three.** When **stationed on walls or towers** and out of javelins, they **automatically walk to the depot, refill, and return to their post**, like the boiling oil engineer. **In melee he always uses the sword**, even while he still has javelins (author, 2026-09-26). **Shield: teardrop kite shield** (author, 2026-09-26). **Javelins (author, 2026-09-27):** the **sulitsa** model, the CGTrader "Javelin Medieval" by diolator (Royalty Free License, No AI), credited in `CREDITS.md`. **Sword (author, 2026-09-27):** the Sketchfab "Magpie" arming sword by Tom McGrath (Sketchfab Free Standard licence), credited in `CREDITS.md`. **Shield model (author, 2026-09-27):** the Sketchfab "Kite Shield" by mypPi (CC BY 4.0), replacing the earlier sheffrator pick. Its **non-metal surface is team-coloured**; the rim and boss stay metal. **Look (author, 2026-09-26):** **shiny steel lamellar and a steel helmet**, the typical kite shield of the time, **3 javelins gripped in the shield hand**. Animations: a **javelin throw**, and a **sword thrust and swing**. The author is not yet 100% settled on the javelin mechanics, but a javelin unit with heavier melee is certain. **Helmet (author, 2026-09-27):** the CGTrader "War helmet" by PolyNex (Royalty Free License, No AI), with its face plate and pointed V kept, the barbed flange below the point and the thin wire removed, and the crown drawn up to a point with a small teat-like tip ("The front should be pointed, but there's some extra thats sticking out" / "Remove the thin wire too" / "could we make the Vanguard helmet come to a bit of a point on top?" / "With that almost nipple-like point that I see on some pictures" / "The vanguard helmet looks good"). **Coat (author, 2026-09-27):** the lamellar ends at the belt, and the **padded coat under it is team-coloured at the shoulders and in the skirt, not the sleeves**; his **trousers match the sleeves** ("make his lamellar vest actually not extend below the belt, and make his undercoat that's padded have the color of the team, from teh skrit and area around the shoulders and arms" / "Maybe just he padded coat under the lamellar, so not the sleeves, just the shoulders and skirt, make the pants on the Vanguard match the sleeves"). **Browns (author, 2026-09-27):** darker brown boots; trousers and sleeves a slightly lighter brown ("To give the Vanguard a slightly different look, let's have the boots be a darker brown, the pants and sleeves be a slightly lighter brown"). **Spare javelins (author, 2026-09-27):** held in the shield hand's grip behind the shield, at an angle, the shafts poking out above and below the shield ("they should be at an angle with the shield so that we see the shafts poking out from behind the should on the lower side at an angle and the upper side"). **Relaxed idles (author, 2026-09-27):** without javelins he rests with the **sword pointed down at his side**, **occasionally looking at it**, and takes a **practice swing**; with javelins he does **a little spin of the javelin** in a relaxed stance ("For the relaxed idles when he has no javelins have him resting with the sword pointed down at his side occasionally looking at it, and taking a practice swing. When he has his javelins have him do a little spin of the javelins in relaxed stance."). **Scabbard (author, 2026-09-27):** a sheath on his belt, with **the sword in it whenever he holds a javelin** ("He also needs a sheath for his sword on his belt, with his sword in the sheath when he is holding a javelin."). **Moats and pitch (author, 2026-09-29, replacing the no-moats rule of 2026-09-27):** Vanguards **dig moats** as his Skirmisher carrier does ("I've changed my mind, they will dig"), and they **automatically scoop up pitch, as the Demolisher does**. His moat voice lines agree to dig. **Javelins shown (author, 2026-09-27, replacing three in the shield hand):** in melee the sword is out of the sheath; **at most 2 spares in the left hand**, so a full load of 3 is one ready in the throwing hand plus two spares; with none, he is plainly out of ammo ("When in melee the sword is out of the sheath, we don't need to track the 3rd javelin by having him hold it in his shield hand, he simply will have at most, 2 javelins in his left hand. When he has none, the player can plainly see he's out of ammo."). |
| Ranged | **Sentinel** | Armoured foot archer: the game has no heavy foot archers, all bow archers are very light. Melee weapon: **hand axe**. **(Author, 2026-09-26):** uses the Hoplite's appearance for now (a more unique look later). **Small round shield** for melee, **strapped to his back in ranged combat**; **quiver at the hip**. Needs ranged animations and melee animations: **a stab and a swing**, not unlike the Vanguard's. **Bow (author, 2026-09-27):** the author's chosen recurve bow and arrow, the CGTrader "Recurve Bow" by formidabelt (Royalty Free License, No AI), credited in `CREDITS.md`. The **Border Rider** carries the same bow as a cavalry bow, **a little shorter** and **a little wider** (author, 2026-09-27). **Hand axe (author, 2026-09-27):** the Sketchfab "Basic Medieval Axe" by iedalton (CC BY 4.0), credited in `CREDITS.md`. **Shield (author, 2026-09-27):** a different shield from the Border Rider's Chi-Rho shield, still to be chosen ("we'll give the sentinels a different shield"). **Quiver (author, 2026-09-27, confirming the hip):** "I was hoping to have the Sentinel's quiver on the hip instead of the back if that's more historically accurate"; the manuals have foot archers' quivers slung on a shoulder strap at the side (`art/GEAR_AND_OUTFITS.md`). **Helmet (author, 2026-09-27):** the Sketchfab "Helmet test" by Faolan (CC BY 4.0), a conical nasal helmet, with a **leather skirt around the sides** ("I found a helmet, all it needs is a leather like skirt around the side, and it'll work perfectly"). |
| Light cavalry | **Border Rider** | Frontier cavalry (historical *akritai*). A **horse archer with some melee capability** (author, 2026-09-24). Equipment: **bow, lance, small shield**. **Mid-strength** troops. **Stealth mechanic similar to the Ranger's** in CrusaderDE-Expansion-mod, reflecting their ambush role; a stealthy mounted unit is unique. Kept despite the akritai mostly predating the Crusades. **(Author, 2026-09-26, replacing the small shield and armour):** **no armour**, just looks lightly equipped; a **bow and a spear (lance)**, **no shield**. While using the bow he has the **spear strapped over his shoulder**; the spear has a **strap**, with **basic physics as they ride**. Like a cross between the game's Arabian horse archer and camel lancer; **faster than normal cavalry**, not very durable, with **decent melee and decent ranged damage**. **Shield (author, 2026-09-27, replacing "no shield"):** a **small round shield** bearing the **Chi-Rho in gold on a team-coloured field** ("Let's put the Chi-Rho symbol on small round shields, for the Sentinels and the Border Riders" / "Make it gold with team colored behind it" / "Actually, probably just put it on the riders, we'll give the sentinels a different shield"). The Sentinel's shield will be a different one. The Chi-Rho is **a placeholder** until the author's own emblem designs ("the shield with the P and X is a good placeholder for now"). **Outfit (author, 2026-09-27, replacing "no armour"):** the CGTrader "Warrior medieval knight holding shield and sword" by den4ikk669 (Royalty Free License, No AI), without its spear and shield ("I downloaded a Warrior OBJ file I was wondering if we could use (minus the spear and shield) for the Border Rider, we'll need to adjust some elements, but I think it could be good"), with his **tunic and sleeves team-coloured** ("Yes to the tunic and sleeves having team color"), a **black beard**, and a **parting down the middle of his armour with a gap in the skirt** ("Also, can we make his beard black instead of blonde, and add a parting down the middle of his armor? and a gap in the skirt"). Sol finishes the Border Rider ("I'll tell Sol to finish the border rider"); the handoff is `art/border_rider_warrior/HANDOFF_TO_SOL.md`. |
| Support | **Icon Bearer** | Carries a standard into battle (author, 2026-09-24: "the icon/standard"): a cloth banner with **the cross and four discs** (author, 2026-09-27: "should it not be the cross with the disks?"), hung **facing forward** (author, 2026-09-28: "The icon Bearer holds the banner backwards"). Support unit giving **bonuses similar to the Sergeant-at-arms in Stronghold Crusader 2** (author, 2026-09-24). Equipment: **a sword and the icon** carried as a standard (author, 2026-09-24). The sword is modelled Byzantine-style (*spathion*). **Look (author, 2026-09-26): gold armour like the Fire Siphoner's.** Reference: in SC2 the Sergeant's "Buff Units" ability doubles the armour of allied units near him, but not his own ([Stronghold Wiki](https://stronghold.fandom.com/wiki/Sergeant-at-arms), [gamepressure](https://guides.gamepressure.com/strongholdcrusader2/guide.asp?ID=28044)). Cost open. |
| Highest | **Varangian** | Elite axeman (shortened from "Varangian Guard"). **(Author, 2026-09-26):** **medium speed, better melee**. **Helmet with a mail skirt.** **Three loadouts:** (1) a **Danish axe used two-handed**, with a **large round shield on his back**: slightly more vulnerable to arrows, more devastating in melee; (2) **sword and shield**: more durable, damage comparable to the Swordsman; (3) **one-handed axe and round shield**. **Recruitment order:** the first recruit gets a random loadout, the second a random one of the other two, the third the remaining one; then a new random order repeats. **Voice (author, 2026-09-26): every line spoken with a Norse accent.** **Cannot dig or fill moats** (author, 2026-09-26), like the native Swordsman he runs on, whose AI never issues a dig or fill order (`art/hoplite/CARRIER_SWORDSMAN.md`, "Ladders, moats, run, sit"). His moat voice lines are refusals. **Gear models (author, 2026-09-27):** the one-handed axe is the Sketchfab model "axe" by Cyril43 (CC BY 4.0). The round shield is the CGTrader "Viking Shield" by IChikiBrikiI (Royalty Free License). The Danish axe is the Sketchfab "Axe" by Taylor (CC BY 4.0). The sword is the author's chosen CGTrader "High Quality Viking Sword" (licence and designer to be confirmed). All are credited in `CREDITS.md`. **Armour (author, 2026-09-27):** nordwar's Sketchfab "Viking lamellar armor" (CC BY 4.0), head to toe on all three loadouts, in place of the coat, the mail and the helmet: "Well, I just downloaded something else actually that might work for the full body" / "I have a Viking lamellar armor" / "If we could use that, none if it's animated but it has all the equipment we'd need from head to tow". **Without its helmet** (author, 2026-09-27): "I only like the Nordwar Armor, not the helmet part anyway"; his own head and face show ("The Varangian Guard has not face or head"). **Helmet (author, 2026-09-27):** the CGTrader "Medieval Helmet" by mayconcorreia67 (Royalty Free License, No AI): "I am downloading the blend file for the helmet, and I would like that helmet I downlaoded". **Norse flavour (author, 2026-09-27, a creative decision):** "Just for flavor, as a creative decision, I'm keeping them Norse-themed to some extent with the form and shape of their helmet and the shield being round". The round shield and the helmet's shape stay Norse, **but the iconography is historically accurate, with a little wiggle room**: "However, I want the iconography to be historically accurate" / "With a little wiggle room". The current raven (attested only 878-1066, as a war banner, never on shields or in Byzantine service) is weighed against period designs on the emblem sheet. **Danish axe grip (author, 2026-09-27):** hands higher up the haft, and in the default pose held like a polearm, "One hand close to the upper haft of the axe, and one lower". |
| Top | **Cataphract** | The author's heavy melee cavalry of choice. Uses a mace; a lance variant remains under consideration. **No bow** (author, 2026-09-25); mounted archery is reserved for a future Arabian Mamluk. **Horse barding (author, 2026-09-27):** lamellar, **hanging long over the flanks and the front**, with a **parting at the back for the tail and hindquarters**; it needs **basic, semi-rigid physics**. **Helmet (author, 2026-09-27):** pointed, with a **team-coloured horse-hair plume** that has physics; the helmet's **mail skirt covers his face**. The model is the author's chosen face-mask helmet from the Sketchfab "Medieval mace, shield and helmet." by sheffrator (CC BY 4.0). **Lance pennant (author, 2026-09-27):** **triangular**, **100% team-coloured** and **a little smaller**. **Mace (author, 2026-09-27):** the mace riders carry the author's chosen ornate mace, made a little shiny: the CGTrader "Ornate Fantasy Mace" by neofigurelab (Royalty Free License), credited in `CREDITS.md`. **Shield (author, 2026-09-27):** the **long teardrop shield** from the same sheffrator set ("it also had a long shield which I wanted for the Ctaphract" / "We may want a teardrop style shield if that's more accurate"). The long teardrop fits 12th-century cavalry, whose shields under Manuel I were "reaching to their feet" (Kinnamos III.16, `art/GEAR_AND_OUTFITS.md`). **Cloak (author, 2026-09-27):** a **team-coloured cloak** ("Can we give the cataphract a team colored cloak?"), made as a chlamys pinned at the right shoulder so the weapon arm stays free, with semi-rigid cloth physics like the barding. |
| Most expensive | **Fire Siphoner** | One man, not a crew (crews only for siege equipment). The most expensive and risky unit. **(Author, 2026-09-26):** **slow, semi-heavy**, deals a lot of damage, **needs a clear line of sight**. Look: **gold/brass-looking lamellar and helmet**, **big deep-brown gloves**. |

**Hoplite sleeve colour (author, 2026-09-30):** His sleeves match his trousers, rather than the coat that covers his shoulders ("His sleeve color should match his pants (not the coat that covers the shoulders)"). The shoulder coat retains its existing team colour.

**All troops (author, 2026-09-27): every troop's helmet looks metallic, with a steel sheen** (brass helmets keep their brass colour).

Out: **Dart Bowman** (author, 2026-09-24: too niche). Out for now: **Javelineer** (author, 2026-09-24; it also overlapped the Crusader DE Skirmisher).

Dropped: **Conscript** (2026-09-24; the term fits Late Rome better than middle Byzantium).

### Behaviour bases

Each unit runs on the closest stock unit's game logic; all art is our own. Chosen by Claude on the
author's delegation (2026-09-24: "just pick the closest relative"). Stats and extras are ours.

| Unit | Runs on | Why |
|---|---|---|
| Hoplite | Pikeman | Slow, durable, arrow-resistant spear infantry |
| Vanguard | Skirmisher | Throws javelins, then fights in melee with a sword (ammo raised from 1 to 3; author 2026-09-26) |
| Sentinel | Archer | Bow behaviour; armour, speed and hand-axe melee tuned by us |
| Cataphract | Knight | Closest mounted melee base; horse payment from the stables added by our code (as the Expansion mod's Hobilar does) |
| Border Rider | Horse Archer | Mounted archer with melee; stealth added by our code |
| Varangian | Swordsman | Slow, heavy, high-damage elite infantry |
| Fire Siphoner | Fire Thrower | Short-range fire attack; spray behaviour and pitch cost ours |
| Icon Bearer | Healer | Support unit that accompanies the army. His aura (our code) makes nearby troops more resistant to fire and arrows over a fairly large radius. While he is selected, a subtle ground circle shows its area in game (author, 2026-09-28) |

## Buildings

### Imperial Garrison

The Byzantine barracks, where Byzantine units are recruited (author, 2026-09-24). Joins the game's
Arabian Camp and Bedouin Outpost as a faction recruitment building.

Recruitment GUI (author, 2026-09-26): use the game's **native Bedouin recruitment panel unchanged**
as the placeholder. The custom Imperial Garrison strip and runtime overlay were discarded. The
building/recruitment implementation must show the Bedouin panel only for an exact Imperial Garrison
identity and route its eight commands to Byzantine units; native Bedouin commands by themselves do
not recruit the new units. Bespoke GUI art is deferred.

### Caltrops

A defensive building about one tile in size that deals light damage to units passing over it and
slows them.

### Munitions Depot

Where Vanguards get their javelins; they start without any and have no other way to reload
(author, 2026-09-26). Inspired by the boiling oil pot. **Hands out javelins without limit** (no stock to keep up; author,
2026-09-26). **Can only be built inside the area where
castle walls and other castle buildings can be built** (author, 2026-09-26).

## Naval ideas (kept by the author for later)

- Harbour or fishing wharf.
- Moored dromons as map scenery (seaside landscape objects are now in scope; see Scope).
- Coastal Greek fire emplacement.

## Later: Arabian units

- **Mamluk**: future Arabian lineup addition with mounted archery (author, 2026-09-25). Its equipment, costs and stats are undecided. It is not one of the eight Byzantine units.

## AI lords

Four Byzantine-themed lords, easy to difficult; two are historic figures, caricatured the way the
base game treats Richard, Saladin and Frederick (author, 2026-09-24).

| Difficulty | Lord |
|---|---|
| Easy | **Isaac II Angelos** (emperor 1185-1195; Third Crusade era, clashed with Frederick Barbarossa) |
| Medium | **The Logothete** (generic personality): a scheming court bureaucrat, polite and oily, forever counting coins. Economy-first: builds a rich, well-defended castle, attacks late and cautiously; favours Hoplites, Sentinels and Icon Bearers. |
| Hard | **The Strategos** (generic personality): a scarred frontier general, blunt and contemptuous of the capital's courtiers. Aggressive from early on, cavalry-heavy (Cataphracts and Border Riders), raids the enemy economy constantly. |

The two generic lords play off each other: the pen-pusher versus the soldier, in the style of the
base game's Rat, Snake, Pig and Wolf.
| Very Hard | **Alexios I Komnenos** (emperor 1081-1118; his appeal for Western help started the First Crusade, and he then managed the crusader armies passing through Constantinople). Chosen as the best-known crusade-era Byzantine (author, 2026-09-24). Basil II was considered and dropped: he died in 1025, before the Crusades. |

## Later: production mod (author idea, 2026-09-24)

A possible future mod adding custom production for ALL unit types, with new economic buildings. The
weapon-based cost decisions made for this mod are parked here until then:

- Units should, between them, make use of the Crusader armoury weapons; some can cost gold only.
- Byzantine lord selected: Byzantine troops require armoury weapons, and Crusader troops cost gold.
  Otherwise Byzantine troops cost gold. (Needs the game to expose which lord a player chose.)
- Byzantine lord selected: the armoury's halberd-style pike item is shown as a true pike (same item,
  new art).
- Javelineer and Varangian have no matching armoury item (no javelins, no axes).

## Open

- Gold prices and exact stats for every unit.
- Armoury costs for every unit except the Hoplite and the Cataphract (see Costs).
- The Lord model.
- Cataphract: keep the lance variant? (The Border Rider now also carries a lance.)
- Team colour: which part of each unit shows the player's colour.
- Visual style guide: period, palette, shield and armour styles.
- Which seaside landscape objects.
- Voice line scripts (units and lords).

### Hoplite guard armor fitting correction — 2026-10-01

The author likes the guard torso direction but requests more shoulder clearance,
a slightly roomier armor fit and a torso that stays rigid and aligned while running.
Retain the guard torso, shoulder armor and belt; restore the original skirt.
Shorten the helmet's hanging lower mail while preserving the accepted crown and
head. Existing motion approvals remain intact. Round 2 is a fitting review;
no full sprite atlas or installation is requested.


### Hoplite torso seating and shield wrist correction — 2026-10-01

The author rejects guard fitting round 2 for front/back arm clipping, detached
moving torso and an inward-folded shield fist. Broaden the shoulder/chest area
while tapering toward the belt; fit and attach the armor to the actual moving
body. Correct the shield carry wrist. Preserve approved gait timing/channels,
local fingers, shield mount, original skirt, shortened lower helmet mail and
approved head/beard. Revised fitting and wrist need a new visual verdict.


### Hoplite equipped shield-clearance review — 2026-10-01

The author calls the revised torso fitting better, conditional on shield
clearance, and requests a preview with the shield equipped. Show the current
assembly with all equipment visible and check the shield against the new armor
before treating the fit as approved. Prior gait approvals remain in effect.


### Hoplite shoulder armor and attached strap removal — 2026-10-01

The author rejects the donor shoulder pieces and requests their removal together
with the belts attached to them. Remove the shoulder armor and crossed straps;
retain the lamellar torso armor and waist belt. Restore the original cloth under
removed armor where earlier fitting cuts would expose open seams. Keep existing
head, skirt, wrist and gait decisions; the resulting look needs a fresh verdict.


### Hoplite donor torso fitting rejected — 2026-10-01

The author rejects the overall donor torso and parts after the R4 shoulder-removal
preview: "it's not really working at all". Preserve the rejected candidate as history;
it is not an accepted outfit. Earlier head, skirt and animation approvals remain
in force. No replacement design or rollback has been approved by this verdict.


### Hoplite original torso restoration — 2026-10-01

The author directs a return to the torso used before the medieval-guard donor
experiment: "Yeah, go back to the previous torso we were using". Restore the
original quilted cuirass, tunic and belt; keep rejected donor checkpoints as history.
Retain earlier appearance and motion decisions, including the fitted convex crown,
optional black beard, shortened lower helmet mail, original skirt and current wrist
correction. This direction does not reopen accepted animation timing or motion.


### Hoplite shoulder straps held for source armor inspection — 2026-10-01

The author approves the restored original torso with "Great" and requests leather
shoulder straps. The author then says "Hold off on that" to check suitable chest
armor from the Quaternius character packs. Hold the strap addition; keep the
restored torso as the current assembly until a replacement is chosen.


### Hoplite simple shoulder coverage and rounded buckle — 2026-10-01

The author declines the Quaternius Knight armor option and keeps the current
restored torso. Round the buckle a bit and add basic shoulder parts so the torso
armor covers the shoulders and wraps around as a full torso garment. Preserve
the accepted torso, head, skirt, sleeve colors and animations. The earlier narrow
strap proposal is superseded; the new shoulder/buckle appearance awaits review.

### Hoplite waist correction direction - 2026-10-01

Author: "Remove the fake armor strip under the skirt and make the buckle less
wide, and don't have it be parted by the break in the skirt". Keep the current
original torso and shoulder-cover candidate; remove the separate mail slit liner
and narrow the rounded buckle. The new waist preview is pending appearance
approval; prior accepted motions remain approved.

### Hoplite waist approval and metal finish - 2026-10-01

Author: "Perfect, make sure the material on the belt buckle matches the helmet".
The delivered waist correction (`efb1599`: separate mail strip removed, buckle
25% narrower and continuous above the skirt split) is approved. Preserve that
geometry and the current assembled look; give the buckle the helmet's existing
brushed-steel material finish. The material preview awaits a new visual verdict;
prior motion greenlights remain approved.

### Hoplite current-work approval and ladder priority - 2026-10-01

Author: "Ok, I think we're good, I like all the animations, let's move back to
doing a ladder climbing animation". Accept the current finished look, including
helmet-matched buckle steel (`3b2dada`), and current animation work. Preserve
earlier motion greenlights. Resume ladder climbing as the active animation review
ahead of the previous death-review queue. Rejected experiments, missing clips
and gameplay integration remain separate; the new climb preview awaits verdict.

## Hoplite climbing spear trial — 2026-10-01

Author requests lowering the climbing left elbow and proposes holding the spear
in the right hand while climbing with the other three limbs. Ladder is allowed in
the preview for situational awareness; the game supplies the actual ladder.
R2 splits the left-hand reach and right-foot step, retains the grip-centre path,
and carries the spear upright. Back shield moves 40mm outward for sleeve clearance.
`art/hoplite/actions/ladder_candidate/round2/` and its matching review package are
pending author review; all prior appearance/motion approvals remain recorded.
No ladder atlas/runtime/install changes.

## Hoplite animation acceptance and shield iconography — 2026-10-01

Author accepts the three-limb spear climb with "Good" (R2 review `73e0111`), describes
an approximately 30 degree game ladder, and says all current animations are present.
Current motion reviews are accepted; angled ladder fit/trial in game is deferred,
with exact ladder projection/reference axis unmeasured. Preserve approved motions.
Author requests the Chi-Rho Christian symbol on the shield and will gather other
patterns for variety. Current paint-only candidate is
`art/hoplite/shield_icon_candidate/hoplite_chi_rho.blend`; no verdict on its paint
appearance yet. Additional designs and stable per-unit selection remain separate.

### Border Rider R29 - team torso / saddle blanket (2026-10-01)
Author accepts R28 resting idle and requests team color on the padded torso and
the green field of the patterned saddle blanket. Preserve cream/gold motifs,
cloth texture, geometry, grip, motion and synchronized seat. Review red/blue
3D renders before export; game integration is not part of this material round.


## Hoplite downloaded gold shield sign - 2026-10-01

Author: "I just downloaded a sign you can use and put on the sheild don't try
to stretch it." Then: "It will need to be a gold sign with the rest of the shield
maintaining it's team color."
Use the supplied Red_Chi_Rho_sign.png directly, preserving its proportions and
gold design while the surrounding shield field follows team tint. Round 2
candidate: art/hoplite/shield_icon_candidate/round2/hoplite_chi_rho.blend;
review: art/hoplite/review/shield_chi_rho_round2_2026-10-01/.
Original PNG packed unchanged at uniform physical scale; only shield paint
material changes. Existing model and animation approvals remain in force.
Appearance verdict, other supplied patterns and stable random selection remain
open. This supersedes the ivory round 1 preview; no atlas/runtime deployment.

### Border Rider R30 - simple horse harness (2026-10-01)
Author requests a simple harness and reins based on the cleaner Downloads/images3.jpg
reference and expects iterative careful fitting. Preserve R28 rest motion, original
hands, horse/rider geometry and R29 team-cloth materials. Add fitted bridle, chest,
rear and girth straps with small brass fittings and separate reins into the free
right palm. First-pass 3D review only; no sprite export or deployment. Reference
hash and current evidence/limits: art/border_rider/candidates/shared_mount/HORSE_HARNESS_R30.md.


## Hoplite Chi-Rho approval and supplied shield references - 2026-10-01

Author: "Good work, this will do." Gold Chi-Rho round 2 (`a67a16e`) approved;
retain its gold sign, original proportions and team-colored field.
Author supplies tear-drop shield photos "slightly obscured by a spatha" showing
"a flower pattern and a border and one with a crescent and star" for shield variety.
Additional material-only candidates use these references on the current shield;
obscured parts reconstructed from symmetry. New appearances remain pending,
including pale flower/border and ivory crescent/eight-point star with navy border.
Review: art/hoplite/review/shield_reference_patterns_2026-10-01/.
Current geometry, rig and motion approvals retained. Stable per-unit random
selection and final atlas/runtime integration remain separate.

### Border Rider R31 - connect rear harness to saddle (2026-10-01)
Author likes the first harness fitting and requests hindquarter straps connected
to the saddle. Add only two extensions to the actual rear leather flap corners;
preserve R30 bridle/harness/reins, R29 materials, horse/rider/saddle/blanket and
accepted R28 rest motion. Four-angle close review and idle-phase checks before
further work; no atlas export/install. See art/border_rider/candidates/shared_mount/REAR_SADDLE_R31.md.


## Hoplite flower/crescent approval and two cross designs - 2026-10-01

Author: "excellent" accepts the flower/border and crescent/star appearances
from review/source `e173da6`; earlier gold Chi-Rho remains approved.
Author requests JPG 4's "tetragrammatic cross" and "the cross with the 4 disks
we have on the icon bearer's standard" as additional shield patterns.
Retain all three accepted scenes. New paint-only candidates use images4.jpg's
outward-facing B forms and the exact existing Icon Bearer four-disc emblem
proportions, gold over the team-colored shield field.
Review: art/hoplite/review/shield_cross_patterns_2026-10-01/.
Two new appearances await author verdict; existing geometry, rig and motion
approvals retained. Stable random selection and final atlas/runtime integration
remain separate. Icon Bearer sources are read-only for this work.

### Border Rider R32 - thicker reins without neck clipping (2026-10-01)
Author requests thicker reins and no neck clipping. Rein-only correction on R31:
double width to 32 mm, thicken to 6 mm, orient the leather faces visibly and route
the complete strap section outside the actual posed neck. Preserve bit/palm
endpoints, original hand/pose, horse, bridle, rear saddle connections and materials.
32 sampled idle poses: zero actual neck/full-horse triangle crossings; local neck
normal clearance at least 8.09 mm. Four close views and idle loop for author review;
no game export/install. See art/border_rider/candidates/shared_mount/REINS_CLEAR_R32.md.

### Border Rider rein review - 2026-10-01
Author accepts the displayed R32 thicker reins and clarifies that reins do not
have to be in the rider's hand. Hand contact is optional; future rein fittings
may hang naturally while remaining clear of the horse. Preserve current R32 as
the reviewed rest-idle checkpoint; no new geometry or game installation here.
Other actions still require separate review and clearance checks.


### Hoplite star shield reference - 2026-10-01

Author: "This looks good, it's tilted in this snip I took, can you try to make
a version of it where it's team colored?" Supplied Downloads/Screenshot
2026-10-01 174839.png (SHA256
b9fff301e7e01b4a9bf637e2e4b5c19f0732cb4f777b44b3ece346fc26f50a27).
Reconstructed upright symmetric eight-point dark star with fixed gold scallops
and outer stripe. Candidate field and darker border band follow team color;
this division is an interpretation pending author appearance review.
Material-only additional scene: art/hoplite/shield_icon_candidate/star_pattern_round1/.
Review: art/hoplite/review/shield_star_team_2026-10-01/; red/blue, four body angles,
eight native facings and preservation audit recorded. Original screenshot and
all previous scenes retained. Prior look/motion and three emblem approvals kept.
No approval inferred for the preceding crosses from the ambiguous opening phrase.
No production atlas, runtime, random-selection or installation work in this change.


### Hoplite lighter star correction - 2026-10-01

Author: "Excellent, can you make the star pattern a bit lighter and clearer
against the team color?" Accept the preceding upright pattern (1e261e3) subject
to this requested tone correction. Lighten only its star paint while preserving
the gold border, team field/band, physical pattern, shield geometry and motions.
Candidate: art/hoplite/shield_icon_candidate/star_pattern_round2/.
Review: art/hoplite/review/shield_star_lighter_r2_2026-10-01/.
Chosen lighter blue-gray shades await verdict; red/blue matched comparison,
four body angles, eight native facings and preservation receipts recorded.
Frozen round one retained; no production atlas/runtime/install work.


### Final art acceptance / game-ready export - 2026-10-01

Author: "excellent, I think that's all the patterned variants and that covers
every animation, the next step is to get it all game-ready". All six patterned
shields are APPROVED, including both crosses and lighter star round 2 (203a225).
Current walk, run, alert/rest, dig/fill, melee heights, celebrate/deaths and ladder
climb are accepted; preserve their existing source motions and completed look.
Author now authorizes final export and game integration. Both beard choices and
stable per-soldier shield variety are included. Plain shield remains an option.
Export work is isolated in shcde-byzantine-mod-hoplite-game-ready, under
art/hoplite/game_ready_r1/. Native ladder fit/descent/destruction behavior still
needs game validation; a missing dedicated fall action is not claimed to exist.
Existing spear audio remains. The earlier shovel/dirt brightness correction is
included as a bounded material export change, with dig/fill motion untouched.

### Border Rider R33 - selected/alert stance distinct from relaxed idle (2026-10-01)
Author requests distinct relaxed and selected/alert stances. Retain reviewed R28
relaxed fidget and R32 thicker reins; prepare a static attentive selected stance
first, since ranged enemies should trigger shooting. Native Horse Archer has one
idle, so selection-aware exact-tag visual routing is required separately; no AI
or attack behavior changes. R33 raises the bow through 26 degrees of elbow flexion
with original wrist/fist/grip preserved. Four close matched views and eight static
facings per pose ready; author review pending, no atlas/runtime installation.
See art/border_rider/candidates/shared_mount/SELECTED_STANCE_R33.md.

### Border Rider R34 - upright attentive stance (2026-10-01)

Author: "Can we have him sitting up straight for the attentive stance?"
Correct the static selected torso/neck/head, preserving the approved relaxed
R28 idle, seated pelvis/legs, original wrists/fingers and weapon sockets.
R34 uses connected sagittal spine/neck rotations and carries dependent gear;
matched four-angle close views and eight whole-figure views are ready.
Supersedes R33's claim that its torso was already upright. Review pending;
no sprite/runtime installation. See
art/border_rider/candidates/shared_mount/UPRIGHT_SELECTED_R34.md.

### Border Rider R35 - full horse movement review (2026-10-01)

Author requests the movement animation with the entire horse visible. Prepare
the existing gallop/seat recipe with the current rest arm/grip profile and
equipment, keeping attentive R34 and approved relaxed R28 separate. Render
full-horse side and game-angle Cycles loops; 32 samples, .8-second inferred
carrier cadence. Movement review pending; no source-model, sprite/runtime or
game-installation change. See
art/border_rider/candidates/shared_mount/MOVEMENT_R35.md.

### Border Rider R36 - eight standing-shot directions (2026-10-01)

Author requests the eight shooting directions. Adapt the older whole-body keyed
shot to the current kit/quiver and original baked fists; prepare all 32 phases
in eight aligned horse/aim facings. Use actual Cycles sprite lighting and the
native 1.95-second shooting table. Preview review only; arrow/string/outfit
contacts remain recorded failures, not a game-ready result. Keep approved R28
rest, R34 attentive and R35 movement files unchanged. Independent target/horse
directions, riding shots and shield fitting still require separate review.
See art/border_rider/candidates/shared_mount/SHOOT_DIRECTIONS_R36.md.

### Border Rider independent shooting — 2026-10-01, R37

Author clarifies that shooting needs eight independent aim directions for every
horse heading, not eight aligned whole-actor views. Use the native Horse Archer
two-layer convention: 64 combinations standing and 64 moving. Author accepts
keeping the native single elevation rather than adding high/low pose extensions
now. R37 prepares offline current-kit layer previews with independent horse and
shot clocks, preserving original hands, model/materials and approved rest.
Review waist alignment, rear shots and equipment before export or installation.
See art/border_rider/candidates/shared_mount/SHOOT_SPLIT_R37.md.

### Border Rider detached shooting torso — 2026-10-01, R38

Author rejects the independent-layer preview: the upper body drifts off the
lower body, especially in the lower row of aiming views. Correct attachment
before more animation changes. R38 measures the actual 71-vertex waist seam,
fixes rotation/translation order, and attaches the upper anchor to each lower
gait sample without changing the source model, hands or shot poses. The preview
requires equivalent exact-tag runtime offset routing before game deployment;
that routing is not implemented in this art correction. Author review pending.
See art/border_rider/candidates/shared_mount/SHOOT_ANCHOR_R38.md.


### Border Rider attachment approval and lance review — 2026-10-01, R39

Author approved the shown R38 torso/seat attachment ("That looks good!").
That approval does not cover unresolved bow contacts or game routing.
Next request: "Can I see melee lance fighting animations?" R39 provides a
three-camera review of the existing standing two-thrust action with the current
horse and textured rider, original fist-local poses, stowed bow and forearm shield.
18 phases at the static carrier's 1.8-second cadence. Author review pending;
no sprite export, runtime change or deployment. Checks/limits and reproduction:
art/border_rider/review/melee_lance_r39/README.md.

## Hoplite ladder motion correction - 2026-10-02

The author confirms climbing works in game and requests a pose fitting a ladder
leaning about 30 degrees, no brief standing/climbing flicker between cycles, and
visible upward progress during every climb animation. Author: "he has to ascend
with each climb animation". Preserve the existing appearance, spear in the right
hand and shield on the back. Other animation and shield approvals remain valid.
The new angled motion is to be shown in 3D before its revised sprite export.


### Hoplite angled climb approved and installed — 2026-10-02

Author: "That looks right, get it in-game". Approved Round 3 leaning climb
(30 degrees from vertical, ascent within every cycle) is installed across all
fourteen shield/beard appearances plus the default copy. Original local poses
and prior approvals remain preserved. Native projection-matched pivots continue
the rise through each rung boundary. Native ascent/descent checks, the complete
29,540-frame package check and PreviewChecks passed. LadderMode remains Enabled;
the current runtime continuity correction, audio, other units and animation
tracks were preserved. Live ladder alignment and playback await the author's
game test. Receipt: `art/hoplite/game_ready_ladder_r3/installation.json`.


### Hoplite live climb accepted; sideways alignment correction — 2026-10-02

Author: "Much better!" The remaining issue is sideways displacement "about the
width of the ladder", reversing with ladder direction. Preserve the approved
30-degree climb and all prior look/motion decisions. R4 restores the original
horizontal body anchor displaced by the R3 tilt, using constant facing-specific
pivot changes (approximately 22 px diagonal and 31 px side). Images, vertical
pivots, phase/rung displacement and runtime remain unchanged. Full package and
runtime checks passed; metadata-only correction is installed across all
appearances. Exact live centering remains pending the author's game test.
Receipt: `art/hoplite/ladder_alignment_r4/installation.json`.


### Hoplite climbing has no ground shadow — 2026-10-02

Author: "The ladder animation is good, the problem is the shadow, they don't
need a shadow while climbing". Preserve the accepted animation and alignment;
omit the ground-shadow finishing layer for climbing only. R5 is installed across
all fourteen appearances plus default. Original Cycles body colors, team regions,
all frame tables/pivots, timing and native rung motion are preserved. All other
actions retain their existing shadows. Complete package and runtime checks pass;
no game launch was performed. Receipt:
`art/hoplite/ladder_no_shadow_r5/installation.json`.


### Hoplite death physics direction — 2026-10-02

Author: "We only need the arrow and the forward melee fall. I want more natural
ragdolling" and "Do ragdoll physics if you can". Replace only those two death
performances with actual Blender/Bullet ragdoll collapses baked to the current
Hoplite rig. Keep the approved outfit, finger poses and all unrelated animations.
The clean backward performance is outside this review; future native slot reuse
can follow the two approved deaths without creating a third performance.

R1 has twenty connected body proxies plus independently released spear/shield
hulls, calibrated handoff joints, native 24-phase review timing and a one-second
corpse hold. Both saved candidates pass 449 sampled floor/preservation checks plus
all 24 native review poses. Proxy joint bounds do not certify anatomy; body/prop
contact response is disabled and triangle-level clearance is not certified.
Cycles clips and matched corpse comparisons are in
`art/hoplite/review/death_physics_r1_2026-10-02/`. Both candidates await author
review; no death sprites exported or installed. Existing climbing approval and
shadow removal remain protected.


### Hoplite flat death landings — 2026-10-02

Author: "Try again and stiffen the midsection, make sure he is flat on the back
or stomach without limbs rolling underneath his body". R1 death physics is
rejected for this correction. R2 keeps physics but fixes the three spine links
and clavicles in the neutral armor shape, uses broad front/back body contact and
restrains hip/knee/shoulder folding. Arrow is supine; forward melee is prone.
The shield is released sideways clear of the landing area. Outfit, materials,
rest skeleton, scales, finger poses and unrelated approvals remain protected.

Saved R2 scenes and native review phases are checked for torso facing/flatness,
waist folding, floor contact and eight limb landmarks beneath the torso. The
landmark test detects the rejected R1 tuck and finds none in 269 settled samples
per revised fall. It is not continuous triangle-level collision certification.
Multi-angle Cycles review: `art/hoplite/review/death_physics_r2_2026-10-02/`.
R2 is pending author review; no death sprites exported or installed.


### Hoplite ranged approved; melee death redo — 2026-10-02

Author: "That's maybe a bit too rigid, but it works for the ranged death. Let's
do the melee death over". R2 arrow/ranged death is approved as reviewed in
`art/hoplite/review/death_physics_r2_2026-10-02/hoplite_back_arrow_ragdoll_r2.gif`.
Its source/state/review files stay protected. R2 melee is rejected for stiffness.
Revise only forward melee with controlled torso and shoulder give, retaining
the requested flat prone landing and limbs clear of the torso. Original outfit,
materials, skeleton, scales, fingers and unrelated animation approvals remain.
The new melee R3 requires review; no sprite export or installation this round.


### Hoplite melee death: knees first — 2026-10-02

Author: "maybe falling to the knees a bit first". R3 melee needs a clearer
knee-drop beat before the forward collapse. Revise only the melee onset and
dependent equipment timing, retaining soft torso motion, a flat prone landing
and limbs clear of the body. The R2 ranged death remains approved and unchanged.
Original outfit, materials, skeleton, scales, fingers and unrelated animation
approvals remain protected. New melee R4 requires review; no sprite export or
installation this round.


### Hoplite selected death approval and blood export â€” 2026-10-02

Author: "That will do, let's use that, we'll need blood pooling for both and
then get it set in-game". R4 knees-first forward/melee death is APPROVED
(source commit 271e450). R2 ranged/arrow remains APPROVED. Add blood beneath
both settled poses and export/install these two motions across all seven
shield and two beard appearances. Reuse R4 for both non-arrow native death
blocks, including Maceman/siege causes; R2 fills the arrow block. Preserve all
other appearances, actions, shadow-free climbing, audio, config and runtime.
This author request explicitly authorizes the art-only in-game installation.
Recipes and receipts: `art/hoplite/deaths_game_ready_r1/`.


### Hoplite approved deaths installed with blood — 2026-10-02

R4 knees-first melee and R2 arrow deaths INSTALLED at 15:58:09 -05:00,
all fourteen shield/beard appearances and default. Blood pools under both
settled corpses, without team tint or blood shadow. Both non-arrow native
death blocks reuse R4; arrow uses R2. Complete package / runtime checks and
mocked install / injected-failure rollback passed. 5,376 unique renders,
8,640 installed death slots; all 9,716 unrelated variant sprite crops and
pivots identical. Private actions, shadow-free climbing, audio/config/runtime
preserved. Installed previews decoded from the actual game files. Live gameplay
remains for the author; the game was not launched.
Receipt / rollback: `art/hoplite/deaths_game_ready_r1/installation.json` and
`runtime/preview/backups/20261002-155803-hoplite-deaths-ragdoll-r1`.



### Hoplite single deliberate thrust candidate — 2026-10-02

Author: "the double stab action for attacking is way too fast and looks spastic
in-game even on slower speeds"; selected "One deliberate thrust". Existing
melee approval is superseded for this correction. Build one underarm thrust
with a slower wind-up and full recovery, preserving the current look, three
attack heights, fingers, rest skeleton, scales and unrelated animation work.

R1 candidate: 1.65 seconds at normal speed, wind-up to 0.40 s, extension at
0.75 s, release at 0.85 s, recovered at 1.45 s, then guard pause. The previous
overhead/regrip and second jab are omitted. Uses installed B3 phases 1–3 and
B4 phase 4, with new continuous timing and planted legs. Those inputs are
preservation anchors; the generic human-authored reference clips beneath
them are Quaternius CC0 Punch_Cross / OverhandThrow, not a spear capture.

Fresh-reopen audit preserves 21 meshes/materials, 65 rest bones, 40 fingers,
original scales and nine existing actions. 399 half-tick pose samples and 201
triangle-contact samples: no tested spear/body, spear/shield or shield/body
cuts. Original grip/strap contacts are reported separately. Wrist/ground/loop
and timing metrics are in `actions/single_thrust_r1/audit.json`; these are
sampled contact/proxy checks, not continuous collision/anatomical certification.

R1 PENDING AUTHOR REVIEW. Cycles multi-angle clips for level/up/down:
`art/hoplite/review/single_thrust_r1_2026-10-02/`. Proposed playback only;
not native/in-game playback. Sources: `art/hoplite/actions/single_thrust_r1/`.
No sprite export, game installation, audio or runtime changes this round.
The separate exact-Hoplite timing/sound route and state 107 building attacks
remain implementation work after approval; native damage cadence is protected.


### Hoplite three stabs and deeper pullback — 2026-10-02

Author: "Have him pull back a bit more before the strike and give me a second
variant of this stab too", then "3 attack animations total". Revise R1's
chamber and supply THREE single-strike variants. R1 is not approved; all other
animation/look approvals remain protected. No export or installation yet.

R2: deeper low underarm stab (hand draws back another 14 cm), higher chamber/
thrust, and deliberate overhand stab. Low/high cycles are proposed 1.65 s;
overhand is 2.15 s, with a slower raise and controlled return. Each has level,
up and down aiming data. Original fingers, model/materials, rest bones,
scales, nine original actions, installed art/audio/runtime, climbing and deaths
remain protected. Quaternius CC0 Punch_Cross/OverhandThrow are generic human
coordination references beneath B3/B4 preservation inputs, not spear captures
or quality certification of existing AI work.

The first fixed-roll chamber failed wrist checks; old phase-6 articulation
failed forearm/cuirass checks, and local-channel interpolation caused an
overhand spear/shield sweep. Those probes remain documented. R2 uses a
bounded arm solve for the chambers and world-shaft targets with complete-arm
continuity for the overhand, followed by recovery along the solved path.

Saved-file audit: 1,317 half-tick pose samples and 663 integer-tick triangle
checks over nine aimed actions. No tested spear/body, spear/shield,
shield/body or forearm/hand-to-cuirass cuts. Wrist swing under 7.50 degrees,
ankle drift under 3.92 mm, original look/fingers/actions preserved. These
checks are sampled, not continuous collision or anatomical certification.

R2 PENDING AUTHOR REVIEW. Recipes/checks:
`art/hoplite/actions/single_thrust_r2/`; multi-angle Cycles previews and
matched pullback/arm proofs: `art/hoplite/review/single_thrust_r2_2026-10-02/`.
Private runtime timing/three-variant selection, synchronized hit sounds,
interruptions and building attacks remain work after art approval; native
damage cadence stays protected.


### Hoplite three attacks approved for native playback — 2026-10-02

Author: "Ok, we'll call that good make sure they're smooth and fast in-game to
fit the attack window." APPROVED all three R2 attacks shown in review commit
66776ece, source 65ebf399. Export/install deeper underarm, higher and overhand
single-strike motions for all fourteen shield/beard appearances. Timing may be
compressed to native windows; preserve the look and unrelated approvals.

Native melee remains four passes: low / high / low / overhand, durations
21 / 45 / 21 / 45 updates (0.525 / 1.125 seconds at 40 Hz). Full extension
must align with native counter 3. Add intermediate sprite poses driven by the
native current-minus-last clock; do not alter native state, delay, counters,
targets, damage or audio cadence. State 107 uses the low level-aim thrust in
its native 28-update pass; its building damage/sound still occur at pass end.
Recipes and installation receipts: `art/hoplite/attacks_game_ready_r2/`.

The approved source has three styles and three aims, with sampled preservation
and contact checks. Game-scale smoothness and live interrupted-action behavior
remain author QA after installation. The game is not launched by this work.


### Hoplite three single attacks installed — 2026-10-02

Author approved all three R2 stabs and requested smooth, fast native-window
playback. Installed source `ad6918e4` retains the four
native melee passes as low / high / low / overhand: 21 / 45 / 21 / 45 updates
(0.525 / 1.125 seconds at normal speed). The 32 sampled sprite poses reach full
extension at native hit counter 3 and recover to guard within the same window;
speed and pause follow the engine clock. Damage and sound banks are unchanged.

All seven shields and both beard appearances passed crop round-trip, decoded
PNG/mask, slot, pivot and inventory checks: 32,256 unique frames. The 288 exported
geometry samples passed the scoped wrist and clearance checks. The twelve native
style/aim transitions share the same exported guard pose. Complete runtime
checks and the actual installer against workspace copies passed, including an
injected post-write failure that restored original art, runtime and receipt.
The game was closed during installation and was not launched by this task;
live combat QA remains unverified.

Receipt: `art/hoplite/attacks_game_ready_r2/installation.json`. Runtime startup
marker: `Hoplite attacks ready: three single-strike styles`; first-use markers
name each style. Existing movement, shadow-free climbing, deaths, audio,
configuration and all unrelated installed files were retained. For rollback,
close the game and use `art/hoplite/attacks_game_ready_r2/rollback.ps1`; it checks
for later installation drift before restoring backup `C:\Users\danjo\source\repos\shcde-byzantine-mod\runtime\preview\backups\20261002-203741-hoplite-three-attacks-r2`.


Sentinel required queue correction,2026-10-05: the author correctly withdrew R49 hit as out of scope. CARRIER_ARCHER.md explicitly has no hit/flinch state; the earlier R48/R49 journal statements selecting hit were the agent's error and are superseded. R49 files are archived, not approved or quality-rejected. Exact R48 walk baseline restored; all seven current 3D animation groups and the separately approved bow deformation remain unchanged. art/sentinel/ANIMATION_CHECKLIST.md and .json now reconcile all required states. Next required review: hand-axe stab, then swing. Historical drafts/installs do not approve the current Sentinel loadout.


Sentinel author scope and Claude handoff,2026-10-05: the author requires axe swing, not stab; excludes ladder fall; selects two unit-specific deaths, melee and arrow; fire shared. Bloodless disease attribution remains unconfirmed. These directions supersede the previous required-queue correction where it selected stab/fall/three deaths. R50 is an unfinished failed17-key equipped-fit prototype, not a saved native action or complete candidate playback. All seven approved animation groups and the separate bow deformation remain unchanged. Work stopped at author request; art/sentinel/HANDOFF_TO_CLAUDE_2026-10-05.md records exact sources, failures and resume instructions. No sprite export, runtime or deployment.

Sentinel axe chop and rest block, 2026-10-05: the author approved the R51 axe chop, the Vanguard's approved R53 overhead cut carried over with the Sentinel's hand axe and the round shield on his forearm ("axe chop is good, what's next?"). For the Archer sit/rest block (slots 704-718) the author wants no separate standing rest: "We already have a rest idle. He just holds it down by his side." The block reuses the approved R39 relaxed idle (bow held down at his side); no new rest motion is authored.

Sentinel belt axe, 2026-10-05 (author): "That axe also needs to hang from his belt right side front when the bow is out." In bow mode the hand axe hangs from the belt at his right front; in melee it is in his right hand.

Sentinel belt axe review, 2026-10-05 (author, on R52): "The axe position needs to be closer to the quiver"; "I think the axe is too big too" / "Make it smaller". The axe size applies to both the belt carry and the melee chop.

Sentinel axe size and horizontal swing, 2026-10-05: after the size comparison and three belt positions the author said "Excellent, now a horizontal swing, we have done this too for the vanguard". The axe is 75% of its earlier size (about 60 cm) in hand and on the belt; the belt position choice is still open. The Sentinel's second melee attack is the Vanguard's accepted R69 horizontal cut carried over with his axe and round shield (review R53).

Sentinel celebrate, 2026-10-05: the author rejected the first R54 cheer ("what the heck is that animation? He's shoving his hand around and into his back"): its bow hand turned about 270 deg at the wrist and its arm path came from the look-2 cheer. Rebuilt with the arms lifting out to the sides into a V, wrists unchanged from the relaxed idle, bow held level overhead.

Sentinel stowed kit, 2026-10-05 (author, after approving the R55 climb): "Oh crap, I just realized his bow is on his back, and we can just hide it." In the ladder climb (and the stowed dig kit) the bow is hidden instead of slung across the back shield.

Sentinel belt axe hiding, 2026-10-05 (author): "Same with the axe clipping into his body" (after "we can just hide it" for the bow). Where the belt-hung axe would clip into his body it is hidden: the ladder climb, the dig, and the sprint (unsolved in the R52 sweep).

## Death and ladder requirements for every unit - 2026-10-06

Author: "There's no fall from a ladder animation in this game." "The third death animation is for
disease I believe. It's the exact same animation as melee death but without the blood splatter."
"Correct the documentation on death from disease being the third death animation needed for every
unit, and the required 'fall from ladder' we don't need that."

- No unit needs a fall-from-ladder animation. A unit that climbs ladders needs only the climb.
- Every unit needs three deaths: melee (with the blood splatter), arrow, and disease. The disease death
  is the melee death without the blood splatter.
- The carrier docs (art/hoplite/CARRIER_*.md) still list native slot blocks, including "fall from a
  ladder" rows and inferred death causes; where they disagree with this section, this section wins.

### Icon Bearer thrust R94 - 2026-10-06

Author on R93 (the approved R61 thrust with the current cape and banners): "I thought we had a straighter thrust?
The physics are good but the wrist is not tilted forward far enough. The blade should be nearly parallel with the
arm. The wrist can tilt pretty far forward for a stab." R94 restores R61's own sword grip and tilts the wrist so
the blade lies nearly in line with the forearm at full extension. Author: "Excellent! Much better." Every Icon
Bearer animation is now approved in 3D; his disease death (doubled-over slot 113) is the approved melee death
without the blood, per "Death and ladder requirements for every unit" above.

### Border Rider target-height melee continuation — 2026-10-07 (Sol)

Author: "Make note we need a more middle stab attack that will work for Low, Then we'll need high and middle"; continuation authorized: "Ok, let's do that". First prepare a shallower middle/low-target thrust as a separate R119 candidate, retaining the approved palm-down grip, connected body recoil/shoulder movement, round shield and cape. R117/R118 stay protected. Per-height runtime selection and replacement of the native attack pair remain separate decisions after 3D review.

### Sentinel staged export and shield preview - 2026-10-07 (Sol)

Author: "Since each animation is a separate action, perhaps we can just use a null animation placeholder for digging and get the rest in-game so I can verify which ones look right. Then we can get the dig in there too." First: "Before we do that, I want to preview all the shield variants he can spawn with and see how he looks with team color."

Preview all seven approved Sentinel patterns on the current look with team color before export. The latest direction supersedes the October 6 hold: prepare the approved motions for game checking with a stationary dig/fill placeholder, retaining valid carrier slots. Transfer and fit the complete author-approved Hoplite dig later, replacing only dig/fill. Existing animation approvals remain intact. R62 is a static Cycles preview; sprite banks, spawn selection and installation remain subsequent work.

### Sentinel shield paint finishes - 2026-10-07 (Sol)

Author: "make the flower and diamonds white like the moon one." Then: "make the gold crosses paler like the Chi Rho, less yellow, more gold". R63 changes flower/border and diamond paint to the crescent white, and both cross designs to pale gold sampled from the original Chi-Rho motif. Approved layout, shield geometry, current appearance and animations remain protected. New paint previews precede the staged export; dig/fill placeholder sequence remains unchanged.

### Sentinel approved shield finishes and eight-team proof - 2026-10-07 (Sol)

Author: "Excellent. I don't recall seeing all 8 of the game's team colors on him". The R63 white flower/border and diamonds plus pale gold crosses are approved in 3D. Show the current Sentinel in all eight native player-team colors (red, blue, orange, yellow, purple, black, cyan, green), using the inspected game palette and shader operation; fixed white/gold paint and non-team equipment remain untinted. The staged dig/fill-placeholder export plan remains unchanged. R64 is an offline static palette proof, not game acceptance.


## Border Rider medium attack height R120 (2026-10-07)

The author rejected R119: "That's too low for a medium attack". Keep R119
as an unapproved low-target candidate. R120 raises the attack to a near-level
shaft with full recoil and recovery, using the protected R46 complete donor.
Original fists, native joint guards, seat/legs, horse and approved equipment
remain protected. 3D review comes first; no export or installation in this round.

### Sentinel deeper team materials - 2026-10-07 (Sol)

Author: "As I suspected it's too bright. Deepen the colors till the match the vanilla units a bit better. Black should be more charcoal than grey". R64 brightness is rejected. Retain the approved white/gold designs and native game palette; deepen only the team-eligible source cloth and shield fields, with the extracted vanilla Archer as a brightness reference. Review all eight colors before staged sprite export. Geometry and motions remain protected.


## Border Rider high-target attack R121 (2026-10-07)

The author approved medium R120 on e100407f: "Perfect! Next?"; recorded
in 643b6f56 as 3D-APPROVED, not installed. Next is a high-target lance
thrust with recoil and complete recovery using the protected complete R46
source. R121 uses a reachable upward aim; original fist, native joint bounds,
seat/legs, horse, current round shield and cape remain protected. Full
native multi-angle review precedes export and installation.

## Hoplite digging: review arm motion before grip spacing (2026-10-07)

Author direction after R21: use the right elbow's room to push the shovel, with
shoulders and torso supporting more arm movement. The approved R20 primed v14
pose remains the start. Both full underhand-left/overhand-right contacts and wide
spacing stay fixed for this first arm-motion review: "First, see if you can get
the arm motion right". A natural left-hand slide toward the upper hand may be
considered later if necessary. R22 is a proposed empty-shovel study; it is not
approval of the arm motion, shaft angle, soil cycle or shared bank. Game B4 stays
installed until a completed digging motion is reviewed and exported.

### Hoplite dig R23 deeper drive (2026-10-07, Codex)

State: **PROPOSED**. Author on R22: "You got the general motion right, but that's
too gentle and not enough movement. You can move the shoulder joints and elbow
joints to allow him to really stick that shovel in deep". This acknowledges the
general direction only; a stronger amplitude was requested, not full digging
approval. The new R23 study extends the right elbow from137.91 to95.95 degrees,
including14.17 degrees through the final14.5cm blade descent. The blade tip
reaches12cm below ground; the shoulders and supporting body accommodate the
unchanged full p14 hand contacts, fingers, original limbs and wide stations.

All325 reopened full/half samples pass the original joint/grip/asset/feet gates.
All163 native frames have zero right-arm/armor or shield and left-arm/shield
crossings; inherited source/adjacent seam contacts remain in preparation and
recovery. All164 main render images plus30 shield-hidden diagnostic images were
visually reviewed; this does not prove buried clearance or author acceptance.
See `art/hoplite/actions/dig_deep_drive_r23/README.md` and the portable manifest
under `art/hoplite/review/dig_deep_drive_r23/`. The soil marker is render-only;
actual pry/load/deposit, the approved shared full dig bank and game export remain
pending. R21 remains quarantined; installed B4 is unchanged.


## Icon Bearer movement and combat (author, 2026-10-07)

Walk at Crossbowman speed by default. The approved R88 sprint is reserved for
a faster edited speed. Remove direct Healer behavior; retain the separate
support aura. Use the approved R94 thrust and R85W cut for sword combat.
Keep carrier79, exact saved identity and every stock Healer unchanged.

Implementation: separate ByzantineIconBearerController0.1.0, INSTALLED from
c7baa4980d221a8ce0e3e7545c49a5073374f157. Private1024-frame attack banks,
native targeting flag and fighter dispatch affect only tagged Icon Bearers.
Receipt: runtime/icon-bearer/installed.json; author live acceptance pending.


## Border Rider horse-mounted bow case R122 (2026-10-07)

PROPOSED equipment review, baseline aa8790ed. Author: case the bow like the
Mameluk on every spear-out action; do not attach it to the moving rider.
Frozen Mameluke R40 native case/lip/string; current real cavalry bow.
35-degree aft angle, original height/flank plane;125-mm rearward adaptation
is nearest sampled shield-clear fit. Actual horse Torso2 transport with full
source/capture horse-phase verification; saddle suspension, no rider anchor.
Seven current actions corrected: R117/R118/R120/R121, salute, both deaths.
657 fresh-saved comparisons preserve original body/horse/shield/cape geometry.
Four thrusts and salute clear; both final death endings clear and grounded.
Native Bullet settles the cased bow during collapse; transient contacts remain
recorded. R120 approval stands; R121/R122 author review pending. No export,
installation, game launch, or changes to shooting/idle/gallop motion.
Review: art/border_rider/review/bow_case_r122/README.md.
Old code-built R40 retention and empty-case consistency in drawn-bow banks
remain in the final assembly/export decision; apply the same equipment rule.


## Border Rider deeper spear windup R123 (2026-10-07)

Author: all spear attacks need more pullback, shoulder rotation and the right hand behind the waist before delivery. Develop one complete medium attack first, retaining original fists, native arm guards, mounted support and the approved saddle-mounted Mameluke bow case. Other attack heights remain unchanged pending this review. The preceding Excellent! Next? accepted the shown R122 bow-case fit, not the unshown death-case behavior; attack windup now needs revision. No sprite export or install.


R123 PROPOSED complete medium: actual14.7cm additional pullback vs R120,80.1cm forward stroke,2.5s full action. Preparation shaft follows shoulders; aligns before delivery. Original fist and native limits preserved,121 half-frame saved audit,3782 protected local-bone comparisons exact. New case clears76 equipped samples and preserves21 display meshes. Fresh541-frame cloth, cycle4 fit6.42cm; armor residual84 disclosed. Three complete native views include weapon side, rear-right and game angle; widened side framing includes spear tip. Low/downward/high actions remain queued behind the medium verdict. Human source prior is Quaternius CC0 Punch_Cross, not cavalry mocap.


## Border Rider R123 withdrawal (2026-10-07)

Author rejected R123 and requested undo and rereading the instructions. R123 motion and its new cloth are withdrawn from active/export selection; the four pre-R123 R122 equipped thrust scenes are verified intact and restored as the current review baseline. Preserve the accepted horse-mounted bow-case fit. Original request was rearward hand draw behind waist, a small shoulder turn and a stronger thrust. The 45-degree outward spear sweep, extra alignment phase and changed cycle were the agents additions, not the requested result. Do not carry them to the other attacks or cite numerical checks as proof of correct motion. Reread unit authority, animation runbook and combat guide; no new motion attempted in this withdrawal. Exact verdict and restored SHA-256 inputs: art/border_rider/review/deep_windup_r123/rejection.json.

### Hoplite dig R24 arm-driven lever and side toss (2026-10-07, Codex)

State: **PROPOSED**, author review pending. R23 was rejected for squatting and
insufficient arms. The requested sequence is right-arm shovel insertion, pull
the upper handle down as a lever to lift dirt, and toss it to the side. R24 keeps
both approved p14 complete grasps and fingers fixed, with the original wide hand
stations and all source geometry, rests, lengths and anatomical limits.

The right elbow extends about 63 degrees and advances 42 cm during insertion.
The lower-hand fulcrum stays fixed during the lever: the upper handle drops 22 cm
as the blade rises 15 cm, while additional hip drop stays 8 cm. Dirt loads, releases
with the tool's actual velocity, lands stationary and hides before the source
reset. Continuous total-twist unwrapping prevents half-twist forearm/hand flips.
The saved complete 3.2 second action passes 385 full/half-frame mechanical samples;
all 193 native frames receive scoped mesh contact checks. Coverage and retained
contact limitations are pinned in art/hoplite/review/dig_lever_r24/manifest.json.
The four-view GIF and unobstructed arm diagnostics are for author review; no new
approved shared dig bank, sprite export or installation. B4 remains installed.

### Sentinel in-game correction R67 — author, 2026-10-07

Reduce the Sentinel's apparent size by 15% across every action and shield variant.
It must WALK at Crossbowman speed. Restore the second melee attack and use axe
kill cues. Review both axe attacks and verify the approved stats; downloaded axe
strike recordings may be considered separately. The approved R51/R53 source
motions and existing balance values remain the authority. R67 native playback
and live movement acceptance await the author's game review.


## Border Rider straight rearward draw R124 (2026-10-07)

Author: "pull back, rotate the shoulders a bit and really thrust from a position where he pulls back his right and all the way behind his waist"; R123 rejected and withdrawn. Correct the existing complete medium thrust first. Preserve forward aim, original fist, native joint guards, seated support, equipment and horse-mounted bow case. Obtain the deeper draw from connected shoulder and elbow motion, with a small distributed torso turn. No sideways sweep or separate alignment phase. Other thrust heights remain queued for the same treatment after review.


### Hoplite dig R24 arm-driven lever and side toss (2026-10-07, Codex)

State: **PROPOSED**, author review pending. R23 was rejected for squatting and
insufficient arms. The requested sequence is right-arm shovel insertion, pull
the upper handle down as a lever to lift dirt, and toss it to the side. R24 keeps
both approved p14 complete grasps and fingers fixed, with the original wide hand
stations and all source geometry, rests, lengths and anatomical limits.

The right elbow extends about 63 degrees and advances 42 cm during insertion.
The lower-hand fulcrum stays fixed during the lever: the upper handle drops 22 cm
as the blade rises 15 cm, while additional hip drop stays 8 cm. Dirt loads, releases
with the tool's actual velocity, lands stationary and hides before the source
reset. Continuous total-twist unwrapping prevents half-twist forearm/hand flips.
The saved complete 3.2 second action passes 385 full/half-frame mechanical samples;
all 193 native frames receive scoped mesh contact checks. Coverage and retained
contact limitations are pinned in art/hoplite/review/dig_lever_r24/manifest.json.
The four-view GIF and unobstructed arm diagnostics are for author review; no new
approved shared dig bank, sprite export or installation. B4 remains installed.

### Sentinel in-game correction R67 — author, 2026-10-07

Reduce the Sentinel's apparent size by 15% across every action and shield variant.
It must WALK at Crossbowman speed. Restore the second melee attack and use axe
kill cues. Review both axe attacks and verify the approved stats; downloaded axe
strike recordings may be considered separately. The approved R51/R53 source
motions and existing balance values remain the authority. R67 native playback
and live movement acceptance await the author's game review.


## Border Rider hand target first R125 (2026-10-07)

Author wants to establish how far rearward the hand will go before animation changes, keeping the spear "PERFECTLY ALIGNED", then clarifies "It needs to be way more". First show a static proposed hand location on the existing spear axis. R125's proposed30cm additional rearward target is an agent suggestion for review, not an author-approved amount, a fitted arm pose or verified anatomical reach. Preserve the current animation and original hand while this distance is reviewed.

## Sentinel playback rejection and process correction (2026-10-07)

The author rejected both installed melee previews as choppy/low-framerate,
questioned repeated vertical chops and missing horizontal readability, and
requested: "Make sure we harden our process against this failure". Preserve the
approved R51/R53 source actions; correct their complete exported playback and
review both before replacement installation. Source approval, release checks
and author approval of native playback are separate. R68's dense 40 fps timing
and short guard transitions are candidates pending the author's verdict.

### Hoplite dig R25 direct arm thrust (2026-10-07, Codex)

R24 was rejected for insufficient direct downward arm thrust. R25 B adds an
earlier right-elbow-down/front and lowered-top-hand key before the deep torso
hinge, then a complete empty recovery. Both entire p14 grasps and all fingers
remain fixed. The 1.8s native entry study is PROPOSED for author review, with
217 reopened full/half checks and 109 native mesh samples; no new skin contact
identities beyond the p14 source. Source endpoint sleeve/skin contacts and the
deep-hunch/visor silhouette remain recorded. See art/hoplite/review/dig_thrust_r25/.
Loaded lever, lift and side toss await entry review. B4 stays installed; no new
shared bank, sprites, full-motion approval or install.


## Border Rider deeper draw animation R126 (2026-10-07)

Author says 'Ok, let''s see the animation' after the R125 proposed30cm rearward target. Attempt a complete medium thrust and recovery with the same spear alignment. The target-distance review does not establish reachable anatomy. Preserve fingers, limb lengths, original native guards and all unrelated equipment; no export/install before author reviews the complete action.


R126 outcome: no usable complete animation. Fixed-length and native guard diagnosis found the R125 marker unsupported in the tested poses; closest full-chain endpoint misses by about12cm and leans backwards excessively. Visually rejected, no bake/export/install. Do not infer anatomical feasibility from a marker approval. Preserve current sources and test actual equipped reach before proposing future targets.

## Sentinel vertical source selection (2026-10-07)

Author: "The swing attack was updated on the Varangian for the vertical attack, use that animation instead." Select approved Varangian R4 one-handed overhead for Sentinel, retaining its kit/fingers, current 85% size/palette, R53 horizontal, Crossbowman walking/stats/axe kill cues. R69 transfer/native preview is pending author review; original R51 approval remains historical. Refresh dense playback source freeze and guard joins before release.

### Vanguard attentive idle and ranged combat stance - 2026-10-07 (Sol)

Author: "He doesn't need to have his javelin raised that much, but that's a good combat stance for ranged attacks. The alert stance is idle, but paying attention". Retain the raised R107 pose as a ranged-combat stance reference, not the alert idle. Lower the right-hand javelin/arm for an attentive idle; preserve the corrected spare grip, shield assembly, original hands and appearance. Review the complete corrected 3D loop before any native export/install.

## Vanguard attentive idle approval and throw-grip follow-up, 2026-10-07 (Sol)

The author accepted R108 with "Good! What's next" after the quieter attentive
idle clips. Record the exact saved scene/hash in its approval.json. R107 remains
the raised ranged-combat stance reference and does not become alert idle.

Continue through the approved throw with the corrected actual spare grip.
Preserve its original full-body motion, fingers, shield wrist, right throwing
assembly and source release timing. The combined corrected throw receives its
own complete review; independent source approvals do not approve new native
timing, sprite export or installation.

### Hoplite dig R26 arm push (2026-10-07, Codex)

R25 was rejected for bending the body rather than using the arms. R26 D holds
root/pelvis/spine at the approved p14 source while the right elbow drops22.23cm
and the humerus swings94.81degrees; the blade enters7.32cm below the ground.
Right complete contact is fixed. The previously allowed natural LH axial slide
preserves its original palm orientation/fingers and restores source endpoints.
A small left clavicle timing delay removes C added skin contacts within original
bounds and source assets. The complete1.8s entry/empty-return chunk is PROPOSED;
217 saved full/half and109 native mesh samples pass their scope, with54 actual
images reviewed. Inherited source joins remain. U-HOP-02/full dig/fill stay open;
no approved bank/export/install and B4 unchanged. See art/hoplite/review/dig_arm_push_r26/.


## Border Rider shoulder draw R127 (2026-10-07)

Author says the previous attempt was better and wants continued work. Resume from R124, reject R126 falling-back pose. Separate chest-frame shoulder retraction and axial rotation from arm motion; preserve original fist and native guards. Complete the pull-back, straight stab and recovery, measure actual travel and show multi-angle 3D before any sprites. The R12530cm marker remains a requested spatial goal, not proven reachable anatomy.


R127 complete medium candidate:61 frames at24fps,9.55cm additional rear draw over R124,79.59cm stroke; original30cm extra draw remains unmet. Fresh121-sample verification preserves original fists/guards, mesh/material data and connected seated hip/leg sockets. Earlier full-world thigh cancellation was rejected and corrected with original local translations/scales. Complete equipped review keeps round shield, horse-mounted cased bow and fresh native cape. Author review, other heights, transitions, export/install remain pending. See art/border_rider/review/shoulder_draw_r127/README.md and incident record.

### Hoplite R27 static destination (2026-10-07)

R26 D was author-rejected for orienting the shovel too vertically. Latest direction explicitly pauses animation and asks to settle the destination from approved p14. R27 proposes one45degree ground-contact stance, with right elbow down/front, modest body support and original grasp orientations/fingers; LH28cm axial slide uses prior conditional authorization. Six matched production views, reopened one-pose original bounds/assets/contacts/feet/shield and scoped distal mesh checks support review only. Blade surface contact, no deep burial or loaded action yet. Full dig/fill U-HOP-02 remains open; B4 unchanged. See art/hoplite/review/dig_end_pose_r27/manifest.json and static_pixel_review.md.


### Vanguard R110 - outward throwing elbow, wider brace, quicker recovery (2026-10-07)

The author rejected R109 complete motion for an inward elbow, slow post-release
lowering and legs/feet too close during the backstep. Reopen U-VAN-02 evidence;
retain independent R105 grip/relaxed-idle and R108 attentive-idle approvals.
R110 is a separate complete 3D candidate: original palm/shaft target, coupled
calibrated right-arm hinge solve, rear-foot lateral backstep widened by 140mm,
front support planted, post-release lowering shortened from 1.0s to 0.45s.
Protect original fingers, shield wrist/mount, spare grip, appearance and meshes.
Keep original source F-curve corners when retiming protected motion; uniform
samples alone aliased them and failed the first saved regression. Protected
body/spares now use corners plus sixteenth-frame keys; changed arm/leg quarter-
frame solves have independent bounded interpolation checks. Blender merges nearby
keys; avoid extra samples near source corners and assert each surviving key's
source value at its actual retained time. Review complete
material clips, recovery and contact at fixed multiple angles before export.
Evidence: art/vanguard/animation_review/javelin_throw_revision_r110/.
No native export, installation or author acceptance implied by numerical gates.


## Sentinel requested live melee review R70 (2026-10-07)

Author approved R69 vertical with "Much better, next?" and then requested "I want to see in-game I think if that's all". Export/install the complete approved Varangian R4 body motion and R53 horizontal at 40 Hz across all seven shields/eight facings, with 16 guard transitions each way. Restore all original Sentinel finger controls while preserving approved body motion, kit, 85% size, Crossbowman walking/stats and axe kill cues. Keep the authorized dig/fill placeholder until shared dig is ready. Installation is for author review; corrected live acceptance and whole-unit completion remain pending.


## Border Rider high/low draw R128 (2026-10-07)

Author accepted R127 medium: good enough, high/low next. Preserve its source motion/appearance and supersede the earlier30cm marker with actual sufficient-depth verdict. R128 refits only native right-arm rotations to high14deg and low13deg shaft lines. Keep full original body/hip/legs/shield poses and fist; use61 native keys at20fps for3-second performances, pose curves preserved. Real native checks, fresh separate cape/case contact audits and complete multi-angle review required. High/low approval, transitions, sprites and installation pending.


### Hoplite R28 static right-arm extension (2026-10-07)

R27 was author-rejected for the upward-twisted right elbow. R28 C restores the exact approved p14 source and proposes one static end-of-shove destination with a near-straight right arm (25 degrees flexion) and a down-facing bend. Original grips, fingers, native assets/rest/lengths/scales, planted feet and back mount pass independent reopening; all four scoped distal skin/sleeve equipment pairs are clear. Matched production views and independent pixel review support a pose verdict only. Shaft stays at45 degrees; conditional LH axial travel is34.61cm, with modest10-degree body accommodation and5cm hip support. No interpolation, recovery, motion approval, bank/export/install; U-HOP-02 remains open and B4 unchanged. See art/hoplite/review/dig_end_pose_r28/manifest.json.

### Vanguard throwing arm rejection and R111 review, 2026-10-07

Author rejects R110: "Exact same issue with the arm". Keep original fingers,
shield/spare grip and approved appearance. Preserve the wider step and quicker
recovery as working features, without assuming separate author approval. Refit
the complete throwing arm and inspect its actual bend plane; lateral elbow
gain alone did not answer the request. R111 remains a 3D proposal, with complete
multi-angle review before native sprite export/install. U-VAN-02 remains open.


## Border Rider attack timing R129 (2026-10-07)

Author requested1second or less for an attack. Complete medium/high/low cycles are now1.00second, preserving full preparation, thrust and recovery and every source pose/frame. Separate equipped scenes retain all curves, meshes/shaders, fists/grips and bow case;19phase evaluated bone/mesh comparison is exact. Existing fitted cape cache is uniformly retimed, not freshly simulated; old residuals and speed-diagnostic boundary disclosed in review/attack_timing_r129/INCIDENT.md. Complete three-view videos and hashes saved; author review pending, no export/install or DPS change.


### Hoplite R29 buried static finish (2026-10-07)

Author requested both backswing and shove finish, identifying the missing ground entry. R28 nominal tip ended at the surface; only the cambered edge penetrated. R29 proposes8cm tip burial with11.31cm shaft-directed advance from that contact position, preserving original C arm/grasp geometry through a common upper-body/tool translation and source-foot replant. Total hip drop13cm is visible; source-to-finish approach retains transverse relocation and is not an axial-only full stroke. Saved original arm/contact/assets/rest/lengths/source-foot/shield and guarded forward knees pass independent checks, four matched camera pairs inspected. Hip/ankle cones and connected motion are not certified. Source p14 remains approved only as the backswing; R29 destination author verdict pending, U-HOP-02 open, B4 unchanged, no animation/export/install. See art/hoplite/review/dig_end_pose_r29/manifest.json.


## Border Rider target gaze R130 (2026-10-07)

Author rejected headbanging while favoring the faster speed. All three complete attacks retain one-second timing and unchanged body/arm/spear movement, with a target-facing neck/head overlay. The actual equipped render driver is a frozen mesh capture; native measured skin deltas update only its two rider head/neck surfaces after exact source/capture correspondence checks. Reopened full-cycle gaze, non-head bones, palm/finger skin and equipped protected-vertex audits pass; static side/quarter/head sheets and complete videos are ready. Existing fitted cape retained, author verdict pending; no export/install. Reusable render-driver and owning-armature safeguards are documented in review/head_target_r130/README.md and INCIDENT.md.


## Border Rider R130 approval (2026-10-07)

Author accepted the shown complete low/medium/high one-second target-facing attacks: "Good! Next?" Exact scenes/videos are bound in art/border_rider/review/head_target_r130/approval.json. Next equipment gate is the empty horse-mounted bow case during bow-in-hand actions, then weapon changeover and final native/facing export coverage. Source approval is separate from game installation/acceptance.


### Hoplite R30 connecting shove trial (2026-10-07)

Author authorized trying the connection between the displayed p14 backswing and R29 buried finish. R30 B bakes only approach and soil entry, preserving the full right grasp, original fingers and left palm orientation with an axial lower-hand slide. The early left shoulder timing and near-straight endpoint elbow-plane transition are eased after A failed19 skin-crossing samples and4 step guards. All145 saved native/half poses pass original arm/contact/assets/lengths/source-foot/shield and forward-knee checks; scoped new skin crossings are removed and the other three equipment pairs clear. Left garment overlap remains explicitly reported. Three native camera sequences inspected; replay holds/reset are review-only. The blade enters8cm after surface contact along the shaft. Author verdict and lift/toss/recovery/full dig/fill remain pending; U-HOP-02 open, B4 unchanged, no export/install. See art/hoplite/review/dig_thrust_r30/manifest.json.


Sentinel correction, author 2026-10-07: smooth step into/out of the shooting stance after each shot preferred; retain direction in all eight idle facings. Current installed melee looks okay but a little slow. Preserve approved Varangian overhead and accelerated horizontal; shooting/idle failed live acceptance remains open.


### Hoplite R31 lower working hold (2026-10-07)

Author corrected R30 high LH grip, excessive axial slide and high tool start/extra lean. R31 proposes separate lower start and buried finish, with LH at the measured wooden-shaft midpoint and only0.268micrometres endpoint difference. Start blade is19.46cm lower, both retain source torso inclination28.91degrees; hip support12cm then22cm and preloaded knees are explicit tradeoffs. Original source palms/radial/full RH grasp/fingers/assets/rest/lengths/feet/shield and original arm/knee caps pass independent saved-pair checks; all four scoped distal equipment pairs clear in both poses. Eight actual production-look views inspected. Starting RH is farther forward and LH wrist margin only0.0504degrees; author static verdict and all interpolation/arm-dominant motion/full dig/fill remain open. Historical p14 approval unchanged, U-HOP-02 open, B4 unchanged. Packet: art/hoplite/review/dig_pose_r31/manifest.json.


Sentinel author correction 2026-10-07: idle should not hyperventilate; step back into idle naturally without sweeping the legs. R73 preview rejected, prior approvals remain separate.


## Mounted hybrid cavalry behavior - author, 2026-10-07

Border Rider and Mameluk share melee-priority automatic lance/bow behavior.
Author: "When given an attack order on something they CAN hit in melee, they
melee it. If it's an enemy on a wall, they shoot it. If it's a structure like
a farm, they melee it." Defensive/aggressive acquisition prefers reachable
melee. While moving, shoot until a reachable enemy enters the melee-engagement
radius. "They prioritize melee when possible, and shoot just as a passive
reflex." Author: "We should design this now, and use it for the Mameluk too."
No manual weapon toggle is required. Border Rider keeps the requested slower
bow cadence and Camel Lancer-like melee; Mameluk emphasizes heavy melee.
Bow-stowing animation is not requested; spear draw starts with bow already
cased and rolls over the shoulder into the right hand. Pause further transition
art while the gameplay design is established. Confirmed rules and explicitly
proposed safeguards/implementation gates: docs/design/MOUNTED_HYBRID_COMBAT.md.
This records requirements, not implementation, installation or game approval.


### Hoplite R32 closer shovel finish (2026-10-07)

Author requests a nearer digging spot by the hips. R32 proposes ONE buried finish with the rigid shovel15cm inward and unchanged shaft diagonal/roll/scale/tip height, full RH grasp and LH midpoint offset .255m. Body/legs/feet/shield and all source fingers/assets/original arm caps are retained; independent onepose source/native checks pass and four scoped actual distal skin+sleeve equipment pairs clear. Four matched final views reviewed; elbows are more flexed and tool/boot projected proximity is not a physical clearance certificate. Closer-start fixed, lateral and lower trials still fail left-arm/armor checks; no newstart was saved and R31 start remains reference. Author finish verdict, closer start and connecting/full dig/fill remain open, historical p14 approval and installed B4 unchanged. Packet: art/hoplite/review/dig_pose_r32/manifest.json.


Sentinel author correction 2026-10-07: "The lazy left foot twists before setting the foot in the right position, it has to move with the hips". R74 recovery rejected; prior animation approvals remain.


### Hoplite R33 near-body initial dig hold (2026-10-07)

Author corrects the starting hold: arms must stay bent and the haft nearly touch the body. R33 returns to protected p14 calibration and proposes ONE initial hold with coherent rigid tool rotation (pitch45/yaw60/roll-60), original full palm/radial/finger wraps and constant LH .255m midpoint. Actual wood/outfit gap is2.54cm;29cm of working shaft lies within5cm, while the lower haft angles outward. Elbows86/92degrees and reaches73/69percent meet local comfort preferences; original physical caps, torso stance/assets/feet/backshield retained. Independent saved-native checks pass, all four selected distal arm/equipment and shaft/cuirass pairs clear; five native views reviewed with remaining hand occlusion disclosed. Author initial verdict and finish/connecting/full dig/fill/shared-bank approval remain open; no export/install, B4 unchanged. Packet: art/hoplite/review/dig_initial_pose_r33/manifest.json.


Sentinel author direction 2026-10-08: reuse the existing archery pose to chain attacks/shots; do not step in and out or put the bow down after each shot. This supersedes the per-shot return-to-relaxed-idle approach; relaxed/alert idle remain separate non-shooting actions.


Border Rider direction (2026-10-08, R134): author approves shown spear/shield riding motion; lengthen the lance modestly across actions, preserving its grip and existing motion. New length is a separate 3D review; see art/border_rider/review/lance_length_r134/README.md.


- Border Rider direction (2026-10-08, R135): the saddle-cased bow must fit visibly against the horse and saddle, with physical strap anchors in front/side/gait views. The approved riding motion, grip, horse, shield and longer lance remain protected. Review the source fit before propagating/exporting; art/border_rider/review/bow_mount_r135/README.md.


### Hoplite R34 reset initial digging pose (2026-10-08)

R34 v4 proposes ONE initial static pose: LH underhand/RH overhand source-derived closed grips, downward blade beside the inside/right of the left foot, and a 9.91 cm minimum sampled working-haft gap. Frozen wrist/native twist/shoulder/clavicle checks and independent source/contact/foot/equipment/shaft/blade/forearm checks pass. Five native images reviewed. Original tucked-LH supination floor remains explicitly RED under the named prospective task correction; physical NativeGuard is unchanged. The forward hunch and visible LH sleeve/coat patch remain author-review concerns. Author verdict pending; full dig/fill and sharing remain open, installed B4 unchanged. Native source and review: art/hoplite/review/dig_reset_r34/initial_v4/manifest.json.

2026-10-08 Hoplite initial-dig correction: the author identifies LEFT arm/elbow as mangled and requires the opposite bend; head may be fine. Correct and review ONE initial pose from front/back/left/right minimum, preserving original fists and native human joint protection. R35 is a direction diagnostic with sleeve geometry REFUSED, not approved motion or game art. See art/hoplite/actions/dig_left_hinge_r35/README.md and review manifest.


- Border Rider direction (2026-10-08, R136): propagate the approved saddle-mounted case across current actions, empty during drawn-bow states; retain released death endings. Prepare stationary relaxed and attentive spear-ready idles with bow stowed, source fists and native cloth preserved. Source previews require author review before sprite export/install.


Border Rider direction (2026-10-08, R137): relaxed spear points upright; provide a visible whole-arm lift from the existing level carry. Preserve the R136 saddle bow, original grip/fists, seated motion and all unrelated actions. `art/border_rider/review/upright_rest_r137/README.md` holds the proposed review; author verdict/export/native assignment/game acceptance pending.

2026-10-08 Hoplite R36 confirmed: left elbow still points inward, less severely; nudge it outward a little with full hand/shovel fixed. Author also requests trying to complete the dig animation now: full shove/lever/load/lift/toss/recovery with preserved underhand/overhand grips and human joint limits. Static and motion approval remain separate, no export/install yet.

2026-10-08 Hoplite R36 confirmed: AO supplies a complete five-phase dig cycle with exact original full grips and source-native BOTH hinge guards. Native 01e0d0f271f417c98c65fc09262e3f48ef2a5cb2ada9b9028d22b99a6a84fd3c, 5.9s/60fps/709 half-frame poses; original physical caps, fingers/rest/meshes/feet and shield mount protected. Ground pressure buries the blade8cm while RH elbow lowers11.706cm relative to shoulder and extends65.017 to53.010degrees. Four-direction full motion is a review draft: visible pressure style, shallow lever, short side dump and independently refused actual sleeve/coat/shield contacts stay open. The source-only body stage is CANDIDATE_UNAPPROVED, not a certified retarget or accepted shared bank. Full dig/fill, author acceptance and game export/install remain open; authoritative exact inputs and reviews are in art/hoplite/actions/DIG_CURRENT.json.

2026-10-08 Hoplite R37 confirmed: "He needs to thrust the shovel in with his arms more. Use the arms". Ground entry must visibly extend and drive the arms, especially RH elbow down/front, rather than coming from the body. Both hands retain their exact original shovel grips; source fingers, bone lengths and joint protections remain. AO is rejected for this motion requirement; author approval remains pending.

2026-10-08 Hoplite R37 confirmed: More arm contribution requested after AO review. Current D uses a fixed-chest, fixed-shoulder arm-driven contact-to-burial stroke with exact original grips, followed by complete lever/lift/short dump/recovery. Current four-angle candidate, dense unapproved skeletal source and distinct passing mechanical/refused equipment receipts are pinned in art/hoplite/actions/DIG_CURRENT.json; author acceptance and production dig/fill stay open.
## Crusader Equipment Choices R4 - 2026-10-08

Author confirms four shield shapes: two newest downloaded heaters, the
original purchased Crusader kite and the retained triangular kite.
Cross and pattern remain independently selectable, with no new cosmetic
distribution probability. A better triangular alternative remains open.

For the one-handed branch, replace the Type XIV proposal with the newest
Nordling blade/guard, using D Arming Sword 241012 for the authored
octagonal pommel and supplied steel/leather finish. D, not round-pommel C,
was explicitly selected. Retain the dark-brown grip. The author believes
the pommel should fit the period; dating is not asserted without evidence.

Preserve existing two-handed gear, mounted lance kit, R33/R34 transfer
approvals and original fingers/body motion. Painted-source and first-heater
fits are local review candidates, not source approval or game changes.

## Hospitaller Equipment Correction R5 (2026-10-08)
The author supersedes the non-pommel-only enlargement request: "Well, actually all of it, it looks very tiny". Enlarge the whole one-handed sword, retaining D Arming Sword241012 octagonal pommel, dark-brown grip and original physical hand pose. The author also reports the heater "practically backwards"; its painted face must point outward with a real palm attachment. The 25-percent candidate is an agent-chosen review amount, not an approved final scale. Keep R4 and approved transfers unchanged; no complete action or installation approval is inferred.

2026-10-08 Hoplite R38 confirmed: author wants high hips/soft knees, forward body weight and substantial shoulder/elbow shovel entry followed directly by handle-down levering and dirt extraction. Keep entire corrected BOTH-seed grasps and original p14 anatomy protections. X native/four-view/source bank is a complete unapproved candidate; safe joints and full shield clearance do not approve choreography or retained LEFT elbow garment overlap. Dig/fill sprites/game remain unchanged.
## Varangian sword ladder equipment - author direction, 2026-10-09

The sword may be sheathed at his side while climbing: “The sword can be in a sheath at his side. Does he not have a sheath? He can use all 4 limbs to climb”. Both hands and both feet climb; this supersedes the prior fixed right arm carrying an unsheathed sword. Fit a belt sheath to the existing sword, retain the round shield on his back, the 30-degree ladder lean, visible ascent and no ground shadow. The isolated correction is art/varangian/review_tools/sword_ladder_sheathed_r1; new animation approval remains pending.
## Hospitaller Relaxed Sword-Shield Rest R6 (2026-10-09)
The author requests another 10 percent enlargement of the whole R5 sword, a normal rest pose with sword tip down and hand at his side, and shield slightly raised at chest without touching or covering the helmet. This is a separate rest-pose review, preserving the combat stance and approved transfers. All-part size is relative to R5, not the R4 original. New cloth must match the rest pose; frozen combat cloth is not suitable evidence. No animation, alternate-shield or installation approval is inferred.
## Varangian sword climbing cloak and sheath review - author direction, 2026-10-09

Author: "Ok, let's finish up, let me see multiple angles to see the sheath and sword, let's get the cloak fitted". Preserve the current left-hip sheathed sword, back shield and four-limb climb. Refit only separate climbing cloak geometry/attachments and its dependent motion. Render native front/side/back/quarter outfit views plus the complete equipped climb; retain original deep red, lean/ascent and no ground shadow. Author review remains pending. Scope/evidence: art/varangian/review_tools/sword_climb_cloak_fit_r1/README.md.
## Hospitaller Right Elbow Rest Correction R7 (2026-10-09)
The author rejects R6 right-elbow inversion despite the other appearance being reasonable at first glance. This does not approve the rest pose, cloth or action bank. Use the actual rest-calibrated FK guard and native hinge/pronation limits for the separate static R7 candidate; source R6 remains reproducible. Only the right chain and its rigidly held sword pose change, not equipment scale or the left shield. Full motion requires a separately reviewed coordinated-body/phase profile, contacts and native cloth, not this fixed-body gate.

2026-10-09 Hoplite dig starting stance (author direction, not pose acceptance): stand more straight; remove the air-sit silhouette seen in side profiles. Modify the initial stance first, preserving LEFT underhand and RIGHT overhand shovel use; review the static stance before its push or complete animation.
Varangian climbing cloak fitting amendment, 2026-10-09: original shield/torso triangles clear all145 frames, but an actual mantle section has only12.335mm of space. Permit a20mm rigid back-shield clearance adjustment for the new climbing cloak candidate; retain shield geometry/paint/size, sword/sheath fitting and all body/finger motion. Show the change in multi-angle review; author approval pending. Evidence: art/varangian/review_tools/sword_climb_cloak_fit_r1/README.md.

2026-10-09 Hoplite human digging reference (author direction, not pose acceptance): remove the half-squat/high-arm initial hold. At the supplied pre-lift phase use closer feet, high hips and a forward hinge with shoulder/elbow extension; maintain LEFT underhand and RIGHT overhand, with previously authorized conditional shaft slide and current wrist-angle freedom. Keep the static reference pose separate from an upright initial hold and complete dig/fill acceptance.
## Hospitaller Rest Wrist Direction R8 (2026-10-09)
The author rejects R7 rolled-over right wrist and the sword pointing behind him. Keep the original grip/fingers and sword size while correcting the arm/wrist so the blade points toward the ground in front. R7 source/checks remain failure evidence, not rest-pose approval. The separate R8 static candidate is proposed for multi-angle review; full motions/garments and other shield fits remain open, and original two-handed/mounted approvals stay scoped.
## Wildlife animation author direction2026-10-09

No new corpse-removal animation or mechanic; retain final grounded corpses. Wolf pups/juvenile states have no native audited requirement; gazelle fawn/sex coverage remains. Prefer whole pre-made animations and preserve all approved rests. Native bear/boar actions and isolated CC0 Pig Death donor are review candidates in the landscape companion3cfd544f39; do not count previews as export/live acceptance. Exact20-action evidence/remaining work in docs/art/ANIMAL_NATIVE_ACTIONS_2026-10-09.md and C-LAND-03.

2026-10-09 Hoplite fresh shovel reset (author direction): retire all prior dig shovel/pose/action development and fit new end-grip model to three marked reference views. Preserve historical approvals and character/anatomy source, but do not use p14 body or old sockets as active pose. R43 AJ is one static draft, not equipped/grasp or motion approval; LEFT underhand and RIGHT overhand end grip, wrist tilt within original limits. Native views and actual surface/equipment review precede animation or transfer.
## Hospitaller Clothed Rest And Four Shields R9 (2026-10-09)
Preserve the author-approved R8B sword-down body/wrist/grip. Repair the mantle itself around both upper arms and show the two downloaded heaters, Crusader kite and clean triangle. The separate R9 static garment/board candidate is proposed; full motion, inherited cape contacts, author review and integration remain open. Original two-handed/mounted approvals retain their scope.
## Wildlife arrow-death and brown bear direction2026-10-09

Author permits ordinary death motion reused for arrow death with an embedded arrow and requests blood splatter on all five species deaths. Make bear darker brown. Preserve approved rest/source motions and final corpse hold. Separate private art/effects/material review precedes sprites and native integration; main C-LAND-03 and companion L-28/L-28-ANIM remain open. docs/art/ANIMAL_DEATH_EFFECTS_2026-10-09.md.

2026-10-09 Hoplite R44 animation direction: Author requests animation from R43 AJ and rear T crossbar parallel with ground. Supersedes the earlier static-only phase; does not constitute approval. Preserve new-tool underhand LEFT/overhand RIGHT roles and original native anatomy/fingers; bounded wrist tilt and8cm lower-hand shaft accommodation in this trial. Native review before full dig/fill, receiver transfer, export or installation.
## Hospitaller Right Arm Rest Tuck R10 (2026-10-09)
Author asks for a slightly more tucked right arm. Preserve the exact R9 clothed four-shield rest; make a small connected upper-arm adjustment with the original fist and rigid sword mount, leaving the left side and garment assets unchanged. Static native-limit/contact and multi-angle proof is proposed in art/hospitaller/rest_arm_tuck_r10/manifest.json; author and full one-handed motion remain open.

2026-10-09 Hoplite R45 animation direction: Author likes R44 style but reports barely any motion. Retain correct LEFT underhand/RIGHT overhand grips and level T crossbar; increase arm push, lever and lift without changing original anatomy/fingers or deepening squat. Positive style feedback is not approval of complete dig/fill or installation.

2026-10-09 Hoplite R46 animation direction: Author identifies upside-down shovel and asks more knee bend, forward lean and arm movement. Supersede fixed pelvis/shallow knee task style, keep original arm hard limits, native character/fingers, underhand LEFT/overhand RIGHT and level T crossbar. Rotate actual tool about shaft to make scoop face up; develop complete larger native stroke/recovery for review, no full dig/fill or game approval inferred.
## Hospitaller Equipment And Closer Rest R11 (2026-10-09)
Author requests larger Heater2 and both kite shapes,10 percent shorter sword length without reducing width/thickness, and sword arm closer to side. Preserve exact R10 rest as checkpoint, Heater1 size, native joints/fingers, physical hand-relative sword mount, left chain, original gear textures and cloth. Proposed R11 contracts the blade about its root and enlarges those three boards15 percent with fixed hardware. Further arm tuck remains UNFINISHED: rejected native/drape trials crossed the frozen cloak. Retain exact R10 pose and cloth for this partial gear preview. Static/native multi-angle evidence: art/hospitaller/equipment_size_r11/manifest.json. Full one-handed action/garment work and author/game acceptance remain open.

2026-10-09 Hoplite R47 animation direction: Author accepts R46 digging motion as suitable and requests smoother/faster with dirt dumping. Credit exact R46 motion suitability approval while preserving its body/path/grips. R47 timing/effects are a separate proposed polish:3.2s cycle, smoothed arms, visible carried dirt exiting blade edge and landing beside unit. Costume/grasp/reverse fill/game acceptance remain separately open.

2026-10-09 Hoplite R48 animation direction: Author approves complete R47 smooth/faster loaded dig/toss/recovery. Preserve its body/grips/timing; back shield visible, ground removed and spear may be hidden. Share the exact dense body/shovel/dirt source first, then fit each humanoid receiver kit independently; original matching rigs/weights need no arm re-authoring. Receiver equipped appearance and game delivery have separate verdicts.

2026-10-09 Hoplite R49 scope direction: Author says Vanguard/Sentinel have their own agents; this chat only reviews Hoplite. R48 demonstrations establish body motion reuse, not approval of floating receiver shield fittings. Keep approved R47 digging intact and show close Hoplite side/rear back-shield views before any fitting decision.
## Hospitaller Inspection Idle And Paired Reviews R12 (2026-10-09)
Author approves the shown R11 equipment/rest appearance and requires all future previews both with and without cloak/mantle. New slow idle lifts the sword point up/out, looks at it, then lowers the hand beside his hip. Keep exact approved equipment/fingers/wrist, native joint ranges and physical grip. Full raise/look/lower candidate with matching baked-garment ON/OFF review is recorded at art/hospitaller/sword_inspection_idle_r12/manifest.json. This direction and source appearance approval do not approve R12 motion or complete the one-handed bank/game.
2026-10-09 Vanguard author direction: hold current appearance installation/export; review the completed approved Hoplite R47 moat-digging motion transferred to Vanguard first. Add the original Cataphract triangular long-kite shield as an additional independent Vanguard shape option; retain the existing shield and nine selected paintings. Receiving fit/shape approval and native game delivery remain separate.
2026-10-09 Sentinel digging: author requests bow hidden and floating back shield corrected. Preserve approved shared R47 digging motion; use the Sentinel existing round shield fitted against his back. 3D review precedes dig/fill sprite integration; no other action/loadout changes.
## Hospitaller Inspection Wrist R13 (2026-10-09)
During the one-handed inspection idle, turn the native right hand inward so the eyes can see the blade flat. This supersedes constant wrist orientation during the inspection only; approved sword-down rest and the complete R12 body path remain protected. Keep original fingers and physical hand-relative weapon mount. Continue matching cloak/mantle ON-OFF complete previews. Candidate and measured limits: art/hospitaller/sword_inspection_wrist_r13/manifest.json; author verdict pending.
## Hospitaller Quiet Idle And Cloth Catch (2026-10-10)
Provide a separate standard sword-and-shield idle: very slow head turns with little body movement, keeping the approved sword-down stance. Continue cloak/mantle ON and OFF previews. Correct cloth catching on the returning hand/weapon without changing the approved sword-inspection motion. R14 proposal/evidence: art/hospitaller/quiet_idle_cloth_r14/manifest.json. No export or game acceptance yet.
## Hospitaller Cloth Colour Balance (2026-10-10)
The author requests a slightly lighter red and cloak/mantle closer to the coat colour. Use removable masked material edits; preserve native game RGB, historical deep-black dye, white cross print, textures and existing motion. R15 matched proposal: art/hospitaller/cloth_colour_r15/manifest.json. Numerical gains and current appearance remain subject to author review; no new idle/cloth/game acceptance is inferred.
## Hospitaller Dark Colour Comparison (2026-10-10)
Review the colours against a dark neutral background and try a slightly brighter red. Keep actual lighting, native game RGB, black dye policy and cloak/coat balance unchanged; separate background contrast from material brightness. R16 proposal: art/hospitaller/cloth_colour_r16/manifest.json. Gains/appearance remain pending author verdict.
2026-10-10 Border Rider R146 confirmed direction: try the lance in a sling behind his shoulder, moving naturally while he shoots without passing through the horse; show several native preview angles. R144 rigid saddle carry remains rejected. This authorizes a separate source-preview candidate, not sprite export or installation; previously approved riding, gear and shooting anatomy stay protected.
## Hospitaller R16 Colour Approval (2026-10-10)
Keep the shown R16 colour pass: author "Ok, that's good." Native red gain1.40 and outer balance1.12 are approved in the shown material appearance, with native RGB/deep-black policy retained. Exact scope/hashes: art/hospitaller/cloth_colour_r16/author_verdict_r16.json. Further action/cloth/export/game review remains separate.
2026-10-10 author trial direction: test a near-upright left-shoulder carried lance during bow states, naturally tilting across the back with torso rotation, kept clear of horse/rider (collision physics may help). This is an unapproved source prototype; R147 hidden-lance bow bank remains the fallback. Do not revive rejected R146 sling or deploy without 3D review.

2026-10-10 Hoplite R49 approval direction: Author approves equipped Hoplite: "It's good, did we ever wire things up proper in-game". Preserve approved motion/back shield. Old B4 remains installed; native mapping/sprites/install and live acceptance of new dig are pending, separate from this3D approval.
2026-10-10 author R149 correction: It can't be pointing that high up, and it can't be magically floating like 14 inches away from his back, it has to naturally rest. Go back, and follow the previous instructions more closely. Preserve earlier left-shoulder/back carry requirement; direct support contact and lower pole projection must be reviewed, not inferred from collision tests.


## Cataphract matching scale barding (2026-10-10)

The full scale-mail rider variant must use matching scale-mail horse armor. Lamellar riders keep their lamellar horse armor. Preserve the current horse armor coverage, leather-lined seams, saddle opening and team-colored tack. Source: author request2026-10-10; native appearance candidate at art/cataphract/review/horse_scale_r91/.
2026-10-10 Sentinel dig equipment requirement: stowed axe must stay attached and move with the soldier through the digging/filling cycle. Author report: "I just realized the axe isn't moving with him. It's not attached during this animation." Preserve approved body/shield/tool motion while correcting the attachment; new fitting approval remains separate.
2026-10-10 author R150 reset supersedes LEFT shoulder: attach lance to RIGHT shoulder, almost straight up/down along back of shoulder and horse RIGHT flank; diagonal across back when upper body turns right. Undo subsequent left-side fitting changes by returning to protected R147 actor baseline; retain failed trials as immutable evidence, no shared checkout revert. Earlier high/floating mounts remain rejected. Source review and whole-bank/game acceptance remain open.
2026-10-10 R151 carry correction supersedes R150 free shoulder pivot: lance too low; lower end must stay at horse RIGHT flank throughout shooting, upper can slide across back shoulders as needed chiefly for rightward turns. Actor/body/fists and full canonical lance protected. R150 source review FAILED; source-only correction pending.

2026-10-10 Hoplite R50 game delivery: 2026-10-10 R50 installed ByzantinePreview0.1.9: exact approved R47/R49 motion, 60 native poses x8 facings with forward digging/reverse filling in the existing60-update work window; six smooth shield patterns with clean/black beards, brighter cream-gold/white motifs and no plain spawns; sleeve joins across affected actions. Normal scale0.99; ladder0.90, existing alignment and no shadow. Whole-install ABI and23840 actual production-method checks pass; art/hoplite/game_ready_r50/install_receipt.json. Other-unit files and behavior preserved. Author in-game acceptance pending.

Cataphract animation preview policy (author, 2026-10-11): show one armor finish per motion preview; do not duplicate gold/steel clips when only the armor color changes. Preserve independent material/team-mask/export validation.
2026-10-11 Hoplite shield paint correction: author rejects creamy beige/white motifs; flower and crescent/star stay white. Chi-Rho and both cross patterns use gold comparable to Sentinel, including Bs/discs; compass edge ornament is gold with star facets retained. Review on yellow, blue and red before export; this supersedes the previous #fff0bd cream-gold requirement for these Hoplite regions.
2026-10-11 shared heraldry color rule (author): gold shield and standard artwork becomes white for displayed yellow team; other displayed team colors retain gold. Scope clarification: shield and standard artwork, excluding gold metal equipment and armor trim. Apply first to Vanguard, Sentinel, Hoplite and Icon Bearer; all other units adopt the same rule on their next in-game update. Follow native team-color remapping, not player-owner numbers. Existing white symbols and team fields stay unchanged.
2026-10-11 heraldry color review (author): Sentinel shield team field appears dark against its outfit; Vanguard kite and triangular shield brightness varies. Requested all displayed team colors on each before approval. art/team_heraldry/colors_r2 shows the unchanged source materials across all eight colors, with yellow artwork white and other artwork gold. This request does not approve full export or select a new brightness recipe.
2026-10-11 shared unit color standard (author): use native Archer/Spearman team parts to correct brightness and document repeatable color behavior. Gold shield and standard artwork becomes white on displayed yellow, gold on other colors; prior clarification excludes equipment metal/armor/fittings. art/UNIT_COLOR_STANDARD.md defines native palette/math and review workflow. R3 numeric brightness tolerances are screening guidance and corrected materials await visual verdict.
2026-10-11 Lord R34 confirmed direction: boot metal splints match forearm gold, preserving current boot leather, purple pants/arm cloth and approved fit. Review native material correction before export/install; no new action authored. See art/lord/varangian_base/boot_gold_r34/BRIEF.md.
2026-10-11 color standard clarification (author): "Get those in-game before I approve, and we will use this from now on if it looks good in-game". This authorizes test export/installation before the usual source-verdict gate. Prior praise does not approve the standard or appearance for final adoption. R3 calibration and white artwork on displayed yellow remain provisional until the installed-version verdict.
2026-10-11 Lord R35 review: keep approved R34 body and carry immutable; cloak is primary team-color surface with original textured wool PBR. New upper attachment must fit current armor; recorded native physics alone does not establish a seamless cloth loop. Four complete MP4 angles precede author acceptance/export/install. See art/lord/varangian_base/walk_cloak_r35/NEXT_CLOAK_FIX.md.
2026-10-14 author direction, Hospitaller on-foot sword+shield: Continue with attacks. Start with a complete overhead cut and recovery, then missing shielded attack variants; multi-angle cloak/mantle ON/OFF previews. Preserve the fitted gear, fists/grips, native anatomy limits and R16 colour. R26 run accepted for now with loop cleanup deferred; no whole-bank or game approval.
Lord greeting direction, 2026-10-14: author: "Ok, get started on the greeting animation. Keep the model as it is and show me a preview from a few angles." Preserve the approved R40 equipped appearance and two-handed carry endpoints. Author a restrained complete greeting from the human-authored Quaternius Talking source, freshly simulate the approved cloak and review front-quarter, rear-quarter and side motion. No model, sprite or game changes.

2026-10-15 Hospitaller sword/shield R28: author says No good and proposes reusing Byzantine sword-unit attacks if the rig permits. R27 displayed chop is REJECTED; retain all source/media/cloth failure evidence unchanged. Investigate actual Varangian/Vanguard approved complete sword actions and rest-aware transfer to the current protected Hospitaller. Preserve native grips, gear proportions, R16 colour, joint limits and R26 run; review transferred body action before fresh cloth. Transfer quality/author acceptance remain open, no export/install.
2026-10-15 Hospitaller R28 review boundary: reuse existing Byzantine attacks through explicit native retarget, not a direct shared-rig copy (measured65 vs78 bones). Varangian extreme overhead fitting remains failed without relaxing native limits. First complete Vanguard R49-derived thrust body candidate5dd53a91 shown from six native RGB angles, no cloak/mantle for arm review. Source body phases/step supported, native grip/gear/R16 unchanged, explicit native ready connector; right-hand reach substantially shortened and timing/holds remain pending. Numeric193-pose equipped pass is not source fidelity or author approval. No fresh cloth or installation; complete sword/shield bank remains OPEN.
2026-10-15 Hospitaller R29: author requests Try the thrust from the icon bearer after rejecting Vanguard-derived R28 E and criticizing original Vanguard R49. Use actual current Icon R94 thrust (R61 underlying body), not its unrelated cut or long cloth settle hold. Preserve existing knight gear/fingers/materials/native joint bounds; inspect source and current grip compatibility, resolve any necessary grip change explicitly. Historical Icon acceptance is source context only, not new-port approval. No installation or new physics bake.
2026-10-15 Hospitaller R29 body trial outcome: transfer actual Icon R94 arm directions plus coordinated body/step/recovery, not R28 projected hand reach. Existing knight grip is incompatible with source blade direction: preserve it pending explicit author fitting decision, show complete native motion honestly as EQUIPPED FAIL (six blade/shield windup contacts and55.4212deg blade mismatch).145 half-poses verify source-arm vectors/original anatomy/assets separately; numerical source fidelity is not usable equipment or author acceptance. Keep failed ankle2e-5 bound failure visible too. No fresh cloth until body/grip decision, no hidden native-limit or fist changes. Current checkpoint art/hospitaller/icon_thrust_r29/checkpoint.json; all joins/variants/full bank/game remain OPEN.
2026-10-15 Hospitaller R30 requirement: Keep the existing grip unchanged. R29 grip-adjustment question resolved NO; its pending checkpoint remains historical. Fit the arm/shoulder/torso motion around the original fixed hand/sword relationship instead. Do not loosen joint bounds or silently alter fingers/mount; source arm fidelity may need adaptation and must not be claimed exact. Current action/equipment quality remains OPEN.
2026-10-15 Hospitaller R30 result: existing grip remains fixed as directed. Whole-arm chain moves around shoulder to align blade to source instead of altering sword attachment or wrist; native limits and source body/step preserved. Actual145 saved blade-direction checks and scoped equipment/upper-forearm torso contacts pass; arm-source direction difference up to0.959953 explicitly adapted, not exact retarget. Complete37-phase/six-view body trial shown with no cloth, same2.4s native action and original holds. Existing ankle-target bound still fails unchanged, so NOT EXPORTABLE; no overall motion/author approval. Exact evidence art/hospitaller/icon_thrust_r30/checkpoint.json. Do not reopen remount permission or mistake prior pending-choice records for current direction.
2026-10-15 Hospitaller R31 author correction: That's not right, but it's workable keep the stab straighter, he's moving his arm out to the side while stabbing, rather than direction it in front of him. R30 usable checkpoint is not full approval. Preserve existing grip and body timing; correct actual hand travel, not only blade aim. Measure lateral endpoint drift separately from blade-axis fidelity and contacts; native bounds remain unchanged. No new source or garment changes.
2026-10-15 Hospitaller R31 result: exact unchanged-grip/body correction directs the hand forward in a stable lateral lane rather than outward. Source body/step/forward height/timing retained, only native right upper/forearm controls altered. Saved145-pose comparison reproduces R30 RED hand drift0.58578 and R31 near-zero lateral hand drift; actual blade tip only about48 percent straighter (0.99932 to0.51761), so do not report a perfectly straight weapon path. Source blade aim is not hand/tip trajectory; future checks measure all separately. Full six-angle body preview recorded; author comfort/timing verdict and known ankle, common-ready joins, cloth/full bank/game OPEN. art/hospitaller/icon_thrust_r31/checkpoint.json; no remount or native-limit change.
2026-10-15 Hospitaller R32 contract: actual elbow must unfold and hand extend toward the enemy, elbow lower and near sword-arm side, not rotate a folded arm. R31 AUTHOR REJECTED; hand-path pass did not prove extension. Keep sword-to-fist grip/fingers unchanged, permit normal wrist animation within unchanged native limits; agent's prior raw-wrist freeze was an extra restriction, not the author's grip requirement. Preserve native body/step timing, native source geometry/materials and failed checkpoints. New source/model/cloth/game changes out of scope.
2026-10-15 Hospitaller R32: fix actual native upper-arm/elbow/forearm chain, not hand-path metrics alone. Original physical fist/weapon grip and native joint limits retained; bounded wrist/forearm rotation is animation, not a remount. Low-elbow chamber and full arm extension are checked separately from blade direction through the entire drive. Failed sources/trials remain preserved; no human motion approval or export from numerical checks. Original C raw body/step/time unchanged; only three right-arm control rotations authored.
2026-10-15 Hospitaller R33 user contract: straight DEEP normal-grip stab, not a raised reverse-looking/overhand stab. No physical sword remount or finger change. Keep the normal fist/palm orientation and blade directed forward through the full drive, with meaningful forward hilt/arm/body travel. Tucked elbow is not an elbow-below-hand requirement. Prior R32 near-full28deg bend and down20deg axis targets are agent inventions superseded by this correction. Verify native coupled-chain continuity and actual equipped motion; author verdict remains required.
2026-10-15 Hospitaller R33 process: preserving physical grasp does not freeze world palm orientation. Keep the blade/fist mount and original fingers; coordinate the entire shoulder/upper-arm/forearm/hand chain. Independent valid endpoint/IK poses are not a continuous action. Rigid-line Q/R/V graphs fail continuity and remain unpromoted. Native hinge-coordinate interpolation followed by a connected shoulder-socket tuck retains original native bounds and actual grasp. Whole selected body/arm path reverses for withdrawal. Actual saved blade/handle trajectory, contacts, native speed and complete RGB review remain separate from author acceptance; residual arc/style and numerical foot failures are not waived.
2026-10-15 Hospitaller R34 author direction: elbow down and in toward his side as he thrusts straight forward, locking his elbow out; unnatural body-breaking movement is rejected. R33 W is AUTHOR REJECTED, preserved. Required near-straight finish retains a small anti-hyperextension margin. Hand trajectory, elbow guide, moving shoulder/torso and weight transfer must be coordinated; do not preserve a bad borrowed body curve merely to get raw-control equality. No grip reversal, limb stretching, native-limit bypass or claim that numeric guards alone prove natural motion.
2026-10-15 Hospitaller R34 process: native valid endpoint poses and independent arm SLERPs did not establish coordinated movement. Couple pelvis/chest heading, shoulder height, monotonic elbow flex, a straight wrist rail and a moving torso-relative pole before solving native rotations. Replay these controls analytically at each dense bake/recovery phase rather than blending raw FK off the control manifold. Preserve actual original grasp/fingers and anatomical limits. Expand saved equipped review across the full recovery clock: B had a brief pommel/hip contact hidden between the older sampling phases; C moves the chamber forward. Baked input empties are diagnostic curves, not live IK. Movement/classifier, native guard/contact, numerical foot targets, RGB review and author acceptance remain separately reported.
2026-10-16 Hospitaller R35 lesson: a near-straight finish and forward world travel did not establish a prepared thrust. R34 actual sword tip moved forward during windup; the classifier omitted preparation and hip-relative travel. Require actual evaluated handle/tip draw-back and drive independent of the step. Turn the sword-side shoulder rearward, hold the forward step until the drive and replay the entire body/arm/foot controller on its explicit donor clock. A preferred pole direction is not an anatomical bound: retain native limits and full path/low-elbow guards while reporting guide deviation honestly. Actual native geometry, classifier negatives, native guard mutations, complete RGB comparison and author acceptance remain distinct.
2026-10-16 Lord greeting R43: author That's good approves the shown opening-pose cape shoulder fit from three angles. Preserve the fitted cape and exact R42 body motion. Scope/evidence: art/lord/varangian_base/remaining_actions_r39/greeting_cape_r43/approved_shoulder_fit/AUTHOR_APPROVAL.json; complete motion and game integration remain open.
2026-10-16 Hospitaller next action confirmed: overhead sword-and-shield cut, raise on right, step with hips/shoulders into descending strike, shield guarding, return to approved ready. First body-only six-angle review; garments follow after body approval.
2026-12-09 Lord greeting: after approving the complete three-angle R43 preview, the author requested correction of remaining cape contacts and another look as needed. Preserve the approved body animation and compare any revised cape against the exact archived clip.
**Varangian shield and finish direction (author, 2026-12-09)**. Keep the petal wheel from the first Varangian shield comparison and deepen the team-colored field. Reuse designs from other approved shields, with the boss removed when it covers the motif, including the Chi-Rho. The author liked the fire-gilded armor with silver trim and wants the helmet to match. R2 shield choices, paint and helmet finish await visual review. See art/varangian/review_tools/round_shield_helmet_r2/README.md.

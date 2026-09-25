# Gear and outfit guide for the shared humanoid

> **Status:** researched and prototyped, 2026-09-25. This guide covers **how** gear is attached,
> adjusted and swapped. What each unit wears and carries stays in [`DESIGN.md`](../DESIGN.md).
> Precedence: the author's live instructions, then DESIGN.md, then the unit files, then this guide.
>
> **Other docs:**
> - [`shared_humanoid/ATTACHMENT_GUIDE.md`](shared_humanoid/ATTACHMENT_GUIDE.md) (Sol's) stays the
>   reference for the socket API and the grip rules.
> - [`ANIMATION_PLAYBOOK.md`](ANIMATION_PLAYBOOK.md) covers motion.
>
> This guide adds labelled charts, plain-language position nudges, loadout files for swaps, armour
> layers, authoring conventions, and where each piece of Byzantine gear historically sits.

## 1. Goals and rules

The author's goals: the work goes smoothly, body parts are easy to identify, equipment is easy to
reposition, and outfits and weapons are easy to swap (DESIGN.md, 2026-09-25). Five rules deliver
that:

1. **Attach by named frames, never by offsets.** Every item attaches through a body socket on a
   bone and a matching socket on the item, using Sol's `align_by_names`. Never use a world-space
   shift from a joint.
2. **Adjust by nudges, never by editing coordinates.** A position change is either a nudge in plain
   terms ("up 2 cm, tilt forward 5°") stored in a small JSON file, or a drag of the socket marker in
   Blender that a script writes back. Nobody hand-edits numbers inside a builder script.
3. **A unit is a loadout file.** Slot to item: swapping a weapon or an outfit piece is a one-line
   change.
4. **One vocabulary for the body.** Everyone uses the anatomy role names from
   [`anatomy_map.json`](hoplite/shared_spearman/anatomy_map.json), shown on the labelled charts in
   section 2.
5. **Nothing is accepted without its checks** (section 8), and every check is judged at close-up
   and at sprite size.

## 2. Finding body parts: the labelled charts

`shared_humanoid/review/charts/` holds rendered charts of the approved spearman with every body part
named:

| Chart | Shows |
|---|---|
| `chart_front.png`, `chart_back.png`, `chart_right_side.png`, `chart_left_side.png`, `chart_three_quarter.png` | Every anatomy role, the 12 named joints, and every socket, full body |
| `chart_game_camera_30deg.png` | The same, from the game's 30-degree camera (at readable size; true sprite size is in the loadout sheets) |
| `chart_hand_right.png`, `chart_hand_left.png` | Every finger bone, the wrist, and the hand sockets |

How to read them:
- Labels read `role (bone)`, for example `right_forearm (lowerarm_r)`.
- Colours: **his right** is orange, **his left** is blue, and the centre line is grey. Each chart
  says which of his sides faces the viewer.
- Marks: a dot is a bone, a ring is a joint, a yellow diamond is a body socket with X/Y/Z axis
  ticks, a cyan diamond is a prop socket, and a red mark is a landmark that is never a grip
  (the wrist).

Use the role names when asking for changes: *"move the shield 2 cm toward the right_forearm
elbow"*, not *"move it left"*. To regenerate the charts after sockets change, run
`shared_humanoid/candidates/gear_loadout_pilot/run_charts.py` on the approved blend (section 11).

## 3. How attachment works

### 3.1 Sockets

The system is Sol's (`tools/attachment_sockets.py`, `shared_humanoid/ATTACHMENT_GUIDE.md`):

- **Body socket:** a frame stored relative to an **animated pose bone**: `translation_m` plus
  `rotation_wxyz`, in metres. It follows every action exactly.
- **Prop socket:** a frame in the prop's own object space, such as `spear_main_grip`, the shaft
  centre 0.985 m above the butt.
- **Attaching:** `align_by_names` bone-parents the prop and snaps its prop socket onto the body
  socket.

The prototype measured the alternatives over all 131 frames of idle, walk and thrust:

| Mechanism | Follows the animation | Notes |
|---|---|---|
| Plain bone parenting, identity inverse | **No** | Blender puts the child at the bone's **tail**, not its head: 44.3 mm off on `hand_r`, 240 mm off on `lowerarm_l`. The glTF importer guesses bone tails, so this offset is arbitrary |
| Bone parenting with a computed inverse (what `align_by_names` does) | Yes, 0.0001 mm | Survives glTF export exactly |
| Socket bones added to the rig | Yes, 0.0003 mm | An unkeyed socket bone keeps its last pose when the action changes (60 mm / 8° leak); needs keys in every action |
| Child Of constraint | Yes, 0.0001 mm | glTF export freezes it unless baked |
| Armature constraint | Yes, 0.0003 mm | Only when the owner is parented to the rig (1.7° off otherwise) |
| Skinned to the rig | Yes, 0.0007 mm | Right for garments, not for rigid props |

**Keep Sol's bone-local sockets and `align_by_names`.** They follow exactly, survive export, can be
nudged, and add no bones to the rig.

### 3.2 The socket set

Body sockets are named `<side>_<body part>_<function>`; prop sockets are named
`<item>_<function>`. Status as of 2026-09-25:

| Body socket | On (role, bone) | Carries | Status |
|---|---|---|---|
| `right_palm_shaft_grip` | right_hand (`hand_r`) | Spear, lance, menavlion, axe and mace hafts, icon pole or siphon | Sol's; **being re-solved** (section 7) |
| `left_forearm_shield_strap` | left_forearm (`lowerarm_l`) | Strapped shield | Pilot (`gear_frames.json`) |
| `head_helmet_seat` | head (`Head`) | Helmet, felt cap | Pilot |
| `upper_back_shield_sling` | upper_spine (`spine_03`) | Shield on the march; slung bow case or two-handed axe | Pilot; clear of the body in every frame |
| `left_palm_grip` | left_hand (`hand_l`) | Shield handle, bow, the second hand on two-handed weapons, the Icon Bearer's icon | To add |
| `left_hip_scabbard` | pelvis | Sword, on a belt or a baldric | To add |
| `right_hip_case` | pelvis | Axe case, spare mace, belt quiver | To add |
| `right_shoulder_carry` | right_shoulder / right_upper_arm | Varangian axe or lance resting on the shoulder | To add |
| `saddle_seat` | horse spine bone | The rider | Mounted units ([playbook section 7](ANIMATION_PLAYBOOK.md#7-mounted-units)) |

The same set exists in other games:
- **Unreal (Lyra sample):** `weapon_r`.
- **Skyrim:** `WEAPON`, `SHIELD`, `QUIVER`, `WeaponBack`, `WeaponSword`, `WeaponAxe`, `WeaponMace`,
  `WeaponBow`.
- **0 A.D., an open-source RTS whose hoplites are built from a body plus props:** `weapon_R`,
  `weapon_bow`, `shield_arm`, `helmet`, `back`, `rider`.

See section 10.

**Two-handed items** (menavlion braced, Varangian axe, bow draw, icon on a pole, siphon): the main
hand holds the item's main socket. The off hand reaches an `<item>_off_grip` socket on the item by
IK (`lowerarm_l`, chain of 2, with a pole target for the elbow). The item leads and the arms follow
([playbook 5.4](ANIMATION_PLAYBOOK.md#54-weapons-shields-and-other-props)).

**Drawn and stowed.** Each item can list a stow socket (sword at the hip, shield on the back).
Between units, stowing is a loadout change. Inside an action, such as sheathing or dropping a
weapon, it is a Child Of switch (`anim_cookbook.attach_child_of` / `release_prop`).

## 4. Adjusting positions: nudges

`tools/attachment_nudge.py` adds a **nudge** per attached item, in plain terms, on top of its body
socket. Sol's frame files and schema are untouched.

| Field | Plus means | Minus means |
|---|---|---|
| `forward_cm` | toward where he faces | backward |
| `right_cm` | toward **his** right | toward his left |
| `up_cm` | up | down |
| `tilt_forward_deg` | the item's top tips forward | tips back |
| `turn_right_deg` | its front turns to his right (clockwise from above) | to his left |
| `roll_right_deg` | its top leans to his right | to his left |

Nudges live in `attachment_nudges.json` next to the frames manifest:

```json
{
  "schema": "attachment_nudges/1",
  "frames_manifest": "attachment_frames.json",
  "nudges": {
    "spear": {"body_socket": "right_palm_shaft_grip", "prop_socket": "spear_main_grip",
              "forward_cm": 0, "right_cm": 0, "up_cm": 2,
              "tilt_forward_deg": 5, "turn_right_deg": 0, "roll_right_deg": 0}
  }
}
```

A nudge is read once, at the standing pose, and stored as a bone-local frame, so the adjusted item
still follows every animation.

**Three ways to adjust:**
1. **Say it:** *"spear up 2 cm, tilt forward 5°"*. Sol edits the nudge file, rebuilds, and sends a
   before/after sheet (`nudge_review.py`: front, side and top close-ups plus the full body, before
   and after).
2. **Drag it in Blender yourself:**
   - Open the candidate `.blend` in Blender (you open it; agents never launch the desktop app).
   - Select the **SOCKET marker** for the item, move or rotate it, and save.
   - Sol runs the write-back script. The next build reproduces your drag exactly: measured 0.0003 mm
     and 0.000° over 131 frames.
   - Drag the marker, not the weapon. Under the rig's current height scale, rotating the weapon
     itself loses about 11 mm at the grip when Blender saves it; the marker loses nothing.
3. **Ask for a comparison:** any nudge can be rendered both ways side by side before it is kept.

## 5. Swapping outfits and weapons: loadouts

`tools/gear_kit.py` builds a unit from two small files:
- **An items registry** (`items.json`): what each item is.
- **A loadout** per unit (`loadout_<name>.json`): which item goes in which slot.

```json
{"schema": "gear_items/1",
 "items": {
   "spear":  {"object": "Byzantine_Right_Hand_Spear", "kind": "prop", "prop_socket": "spear_main_grip"},
   "mace":   {"object": "Gear_Mace", "kind": "prop", "prop_socket": "mace_haft_grip"},
   "shield": {"object": "Byzantine_Left_Forearm_Shield", "kind": "prop", "prop_socket": "shield_strap_center",
              "parts": ["Shield_Leather_Forearm_Band"], "parts_on": ["left_forearm_shield_strap"]},
   "mail_hauberk": {"object": "Gear_Mail_Hauberk", "kind": "skinned", "hides": ["torso_under_hauberk"]}}}
```

```json
{"schema": "gear_loadout/1", "unit": "byzantine_spearman", "name": "maceman_shield_on_back",
 "frames": ["attachment_frames.json", "gear_frames.json"],
 "slots": {
   "main_hand": {"item": "mace", "attach": "socket", "socket": "right_palm_shaft_grip"},
   "off_hand": null,
   "head": {"item": "helmet", "attach": "socket", "socket": "head_helmet_seat"},
   "torso": {"item": "quilted_cuirass", "attach": "skinned"},
   "back": {"item": "shield", "attach": "socket", "socket": "upper_back_shield_sling"}}}
```

Kinds: `prop` for rigid items on a socket, `skinned` for garments and armour layers. `parts` are
pieces that belong to another socket; `parts_on` lists those sockets, for example the shield's
forearm strap. `hides` names body regions masked while the item is worn.

**One call builds the unit:** `gk.apply_loadout(rig, loadout, items, frames, anatomy, sockets)`.

**Pilot results** (six loadouts, `shared_humanoid/candidates/gear_loadout_pilot/`):
- The six were: spearman, spear to axe, mace with the shield slung on the back, shield back on the
  forearm, bareheaded and unarmoured, and mail hauberk instead of the cuirass.
- **Speed:** each swap took 6-11 ms.
- **Drift:** every prop stayed on its socket within 0.0005 mm through all 131 frames.
- **Round trips:** spear to axe and back, shield forearm to back and back, helmet off and on: each
  returned identical geometry.
- **Intersections:** the back-slung shield touches nothing in any frame. Counts for the same pairs
  match the approved file, except the spear against the hand, which is the grip problem in
  section 7.
- **Review sheets:** in `review/`, one per loadout. Each shows game-camera frames at true sprite
  size (enlarged 3x) above three-quarter frames, for idle, walk and thrust.

**Slots for all eight units**, from the historical kit in section 9:

| Slot | Examples |
|---|---|
| `head` | Helmet with mail curtain, felt cap |
| `torso` layers, in order | Padded coat, mail, lamellar, over-coat |
| `main_hand` | Spear, menavlion, mace, axe, sword, siphon |
| `off_hand` | Strapped shield, bow, icon |
| `back` | Slung shield, bow case, two-handed axe |
| `hip_left` | Sword |
| `hip_right` | Axe case, spare mace, quiver |
| `shoulder` | Resting axe or lance |
| `mount` | Horse and tack |

## 6. Building a new item

### 6.1 Rigid items (weapons, shields, helmets, cases)

- **Origin and axes.** Model the item at the world origin with its **origin at the main grip
  centre**. +Z runs along the long axis toward the head or tip (Sol's spear convention), and +Y
  faces the blade edge, striking face or shield front. Helmets: origin at the seat, +Z up, and the
  face toward the direction the character faces (-Y in the rig).
- **Units:** metres, scale applied, one object per item.
- **Name the grip, not the offset.** Add a prop socket per contact point (`<item>_main_grip`,
  `<item>_off_grip`, `shield_strap_center`) to the frames manifest.
- **One shaft size.** Every shafted item is 33 mm at the hand, the spear's diameter, so one
  solved grip fits all of them. That is a modelling standard for this project, not a historical
  measurement.
- **Budget for sprites.** A 90 px unit shows a spear shaft as 1-2 px and a hand as 3-5 px. Keep
  props simple, a few hundred to about 1,500 triangles [suggested]. Widen thin parts on the
  **render copy**, never in the approved model
  ([playbook 5.9](ANIMATION_PLAYBOOK.md#59-export-to-sprites)).
- **Textures and team colour.** Give each item its own UV layout and texture set at a consistent
  texel density, and export a UV layout image for the author to paint. Team colour is a mask
  region per item. Which region carries team colour is still an open design question.

### 6.2 Skinned items (padded coats, mail, lamellar, skirts)

1. **Model in the rig's rest pose.** The Quaternius bind pose is a T-pose, with the arms level at
   about 1.4-1.5 m.
2. **Leave a gap to the layer below,** about 2 cm. That matches the historical rule that armour
   sits over padding "at least a finger thick" (*Peri strategias* 16).
3. **Transfer weights from the body.** Use Data Transfer, nearest face interpolated
   (`gk.transfer_weights`), then limit each vertex to 4 bones and normalise. On the pilot hauberk:

   | Weighting | Worst stretch (99th percentile) | Worst walk intersections |
   |---|---|---|
   | Nearest face interpolated | 0.82 (0.39) | 117 |
   | Projected face interpolated | 0.815 (0.38) | 114 |
   | Nearest vertex | 2.69 (0.87) | 148 |
   | Automatic (heat) weights | 0.71 (0.43) | 541, and it ignored the 4-bone limit |

   The body's own tunic stretches 0.71 (0.25) in the same area.
4. **Hide the body underneath with a Mask modifier.** `gk.covered_vertices` finds the region and
   `gk.create_hide_region` makes the mask, which is switched on only while the item is worn.
   Hiding and deleting gave identical results: faces 3,796 to 2,417, worst walk intersections 117 to
   86. The Mask leaves the shared body mesh untouched.
5. **Check it against every action** with the tests in section 8.

**Layer order, inside out:**
1. tunic
2. padded coat (*kabadion*)
3. mail (*lorikion*)
4. lamellar (*klibanion*)
5. padded over-coat (*epilorikion*)

Source: Dawson 1998; section 9.

## 7. Grips and hands

The spear grip is the one open fitting problem:

| Attempt | Result |
|---|---|
| Original placement | The shaft went through the wrist; it was placed from `hand_r`'s head, which is the wrist |
| Sol's palm socket | Knuckle row 33.6° off the shaft; fingers inside the shaft up to 8.3 mm (ring) and more for the index and middle |
| Sol's aligned knuckles | Angle fixed (2.8°), but the shaft sits in front of the fingertips, outside the palm. **Rejected by the author** |

**Why:** the borrowed Quaternius fist is curled nearly shut, with 4-7 mm of free radius against the
spear's 16.5 mm. It cannot hold a 33 mm shaft without re-posing.

**In progress:** a dedicated agent is working in `shared_humanoid/candidates/grip_wrap_solver/`.
- It adds an **enclosure gate**, `tools/grip_enclosure.py`: the shaft touches the palm, every
  finger touches the shaft, the wrap covers about 200° with the thumb closing over, and nothing sinks
  through. The gate must first reject both earlier attempts.
- It then solves the grip **by closing each finger until it touches** the shaft, joint by joint,
  using bone rotations only.
- If the borrowed hand can't wrap without warping, the fallback is a purpose-built grip hand with a
  33 mm channel.

**Grip classes** (after Bannerlord's `item_usage` and the industry notes in section 10):
- `shaft_1h`: spear, mace, axe
- `shaft_2h`: braced menavlion, Varangian axe
- `pole`: icon or standard
- `bow`
- `shield_strap`: forearm strap plus handle
- `shield_center`: round shield, hand only
- `siphon`

Each class gets one solved hand pose. Every item of that class reuses it.

## 8. Checks for every item and loadout

| Check | Pass condition | Tool |
|---|---|---|
| Grip drift (prop socket vs body socket) | under 0.001 mm at every keyed and half frame | `gear_kit.validate_loadout`, `attachment_nudge.frame_error` |
| Grip overlap | at most 2 mm per finger into the shaft; knuckle row within 10° of the shaft | Sol's `tools/grip_quality.py` |
| Grip enclosure | palm contact, finger wrap and thumb closure (section 7) | `tools/grip_enclosure.py` (in progress) |
| Intersections | no worse than the approved file's baseline for the same pair (`approved_baseline.json`) | `gear_kit.validate_loadout` |
| Ground | props and feet above the ground plane | playbook checks |
| Prop size | a rigid item keeps its authored length in every frame | measure the evaluated mesh (see section 11, issue 1) |
| Skinned layers | worst stretch in line with the body's own garments; at most 4 bones per vertex, weights summing to 1 | `gear_kit.edge_strain`, `gear_kit.influence_stats` |
| Sprite size | reads in all 8 facings at true size | loadout review sheets |

## 9. Where Byzantine gear sits, from the sources

Researched 2026-09-25. The date of each source matters: the manuals are mostly 10th century, and
the crusade-era evidence is the *Alexiad* (about 1148), Kinnamos (about 1180) and Choniates (about
1210). Source keys:
- **PM:** *Praecepta militaria*.
- **LT:** Leo VI, *Taktika*.
- **Strat.:** *Strategikon*.
- **ST:** *Sylloge Tacticorum*.
- **Anon.:** *Peri strategias*.

Full links are in [the playbook's appendix B](ANIMATION_PLAYBOOK.md#appendix-b-sources) and in the
list after the table. 1 spithame (a hand span) is at most 23.4 cm (McGeer); Dawson argues for
smaller values [debated].

| Item | Where it sits and how it attaches | Size | Evidence |
|---|---|---|---|
| Helmet | Iron, with a point "no less than three fingers" (about 6 cm) and a plume on the crest. Mail curtain hung from the brim by a wire run through slots (Yasenovo helmet, 10th c.); chin strap. Heavy cavalry mail can cover all but the eyes | head | Anon. 16; LT 6.2; Dawson (Levantia); PM III.4; *Alexiad* IV |
| Infantry cap | Felt cap held by cloth bands wound like a turban | head | PM I.3 |
| Padded coat (*kabadion*) | Knee length, opens down the front; short broad sleeves slit to the shoulder and buttoned back | knee length | PM I.3; Dawson 1998 |
| Mail (*lorikion*) | Under the lamellar; waist length with elbow sleeves in the 10th c. [debated]. Worn by picked front-rank men | waist | LT 6.2, 6.21; McGeer |
| Lamellar (*klibanion*) | Waist length. Heavy cavalry add elbow sleeves, padded forearm guards and a padded knee-length skirt, both faced with mail | waist | PM III.4; Dawson 1998 |
| Over-coat (*epilorikion*) | Padded coat over the armour, empty sleeves hanging behind | | PM III.4; LT 6.22 |
| Infantry shield | Kite shape (broad top, narrow base) in 10th-12th c. infantry. Grip on the inner side; shoulder strap for the march. Arm straps [unverified] | at least 6 spithamai, up to 1.40 m | PM I.3; ST 38.1; Madrid Skylitzes; McGeer pp. 205-6 |
| Smaller shields | Menavlatoi, javelin-men and archers carry small shields; cavalry 0.94-1.17 m, and under Manuel I "reaching to their feet" | | PM I.4, I.9, IV; Kinnamos III.16 |
| Spear (*kontarion*) | Held upright; braced in the ground against cavalry | 3.7-4.7 m (PM's 5.9-7 m is called improbable) | ST 38.3; LT 5.2; McGeer p. 206 |
| Menavlion | Oak or cornel sapling "just so thick that hands can wield them" | shaft 2.7-3.6 m, blade 35-47 cm | Ouranos 56.8; PM I.11 |
| Javelins | 2-3 per javelin-man; darts in leather cases | about 2.7 m | ST 38.6, 39.8; Strat. XII.B.5 |
| Bow and quiver | Bow case for a strung bow, quiver with a cover. Foot archers carry bow-and-quiver cases slung on the shoulder. Which hip each sits on is [unverified] | bow 1.17-1.25 m; 30-60 arrows | LT 6.2, 6.22; ST 39.4; PM I.4 |
| Sword | Cavalry: on a baldric from the shoulder, left side. Infantry: on a waist belt. Varangians: on the shoulder | | LT 6.2; PM I.3; *Alexiad* |
| Axe | Infantry and archers: in a leather case on the belt. Cavalry: in a case hanging from the saddle. Varangians: two-handed axe carried on the shoulder | | LT 6.11, 6.21-22; *Alexiad* II, IX, XIV |
| Mace | All iron, 3-, 4- or 6-cornered head; one in the hand, spares on the belt or saddle | | PM III.7 |
| Icon | **Held in the hand.** Basil II had his sword in his right hand and the icon in his left. Carried before the emperor. **No source puts an icon on a pole**; banners flew from lance-height shafts with streamers | | Psellos I.16; Villehardouin; Clari; Madrid Skylitzes fol. 31r |
| Hand siphon | A short thick tube, about forearm length, held level at chest height: one hand at the rear, one on a loop underneath. Fired from behind iron shields held by other soldiers. Fuel container unknown | forearm length | LT 19.64; Vat. gr. 1605 fol. 36r |
| Horse tack | Steppe-style saddle with thick cloths, strong bridle, two iron stirrups, lasso, hobble, saddlebag; armour cases behind the cantle. Heavy-cavalry horse armour: felt and boiled leather to the knees, only eyes and nostrils showing | | LT 6.9-10, 6.18; PM III.5 |

**Attachment points the evidence calls for:**
- head: helmet with a plume or finial, mail curtain, chin strap
- torso layers: padded coat, mail, lamellar, over-coat
- pennons at both shoulders
- a baldric from the right shoulder to the left hip
- a waist belt: sword, axe case, knife, spare mace
- an archer's shoulder strap for the bow-and-quiver case
- left arm: shield grip, plus a strap for carrying it on the back
- the shoulder, for a resting axe or a slung lance
- both hands, for two-handed items
- the saddle: stirrups, cases, holsters

**Questions for the author.** Where the design differs from the sources; nothing is changed until
you decide:
1. **Hoplite shield:** the sources favour a **kite** for 10th-12th c. infantry, and the oval is the
   earlier form.
2. **Hoplite torso:** a leather over-layer isn't attested; a padded textile over-coat is. Mail was
   for picked front-rank men.
3. **Hoplite spear:** the approved spear is 2.86 m; the sources give 3.7-4.7 m. It may stay shorter
   for sprite readability; that's your call.
4. **Vanguard:** four javelins plus a 3 m spear has no support. The sources have separate
   javelin-men with 2-3 javelins each.
5. **Sentinel:** a small hand shield **is** attested for foot archers. This is still an open item
   in DESIGN.md.
6. **Cataphract:** 10th-century heavy cavalry carry mace, sabre and sword, with the archers riding
   separately. In the 12th century the long lance and long shield take over. A bow on every
   Cataphract fits the 12th century's general reliance on archery (Kinnamos) better than the 10th.
7. **Icon Bearer:** a hand-held icon in the left hand and a sword in the right is directly attested
   (Basil II). An icon on a pole is not, so pair the icon with a separate cloth banner instead.
8. **Varangian:** a two-handed axe can't be swung with a shield on the arm, so sling the shield on
   the back when fighting.
9. **Fire Siphoner:** the one picture shows an unarmoured operator, with iron shields held by other
   soldiers, and no tank on the back.

**Online texts:** McGeer, *Sowing the Dragon's Teeth* (archive.org `sowing-the-dragons-teeth`);
Dennis's *Strategikon*, *Taktika* and the three treatises (archive.org
`maurice-strategikon-dennis-1984`); *Alexiad*, tr. Sewter (archive.org `sewter-alexiad-2009-ed`);
Kinnamos (archive.org `brand-1976-kinnamos-12th-century`); Choniates (archive.org
`choniates-annals-1118-1207`). Dawson, "Kremasmata, Kabadion, Klibanion", *BMGS* 22 (1998). The
hand-siphon picture is on Wikimedia Commons as `Hand-siphon_for_Greek_fire,_medieval_illumination.jpg`.

## 10. How other games do it

- **Unreal:**
  - [Sockets](https://dev.epicgames.com/documentation/en-us/unreal-engine/skeletal-mesh-sockets-in-unreal-engine)
    are named attach points relative to a bone.
  - The Lyra sample's equipment definitions name the actor, its socket (`weapon_r`) and a transform.
  - Modular characters share one skeleton
    ([docs](https://dev.epicgames.com/documentation/en-us/unreal-engine/working-with-modular-characters-in-unreal-engine)).
- **Skyrim:** a weapon's file names where it is sheathed: `WeaponBack`, `WeaponSword`, `WeaponAxe`,
  `WeaponMace`, `WeaponBow`, `QUIVER`, `SHIELD`. Drawn weapons go to `WEAPON` in the right hand
  ([Beyond Skyrim wiki](https://wiki.beyondskyrim.org/wiki/Arcane_University:Nifskope_Weapons_Setup)).
- **Bannerlord:**
  - Holster lists such as `sword_left_hip` and `sword_back`, plus `item_usage` grip families such as
    `hand_shield` (hand only) vs `shield` (arm and hand)
    ([docs](https://moddocs.bannerlordmodding.com/asset-management/weapon_smithing/)).
  - Armour carries coverage flags: `covers_body`, `covers_legs`, `covers_head`, `covers_hands`.
- **0 A.D.:** prop points are objects named `prop-...` attached to bones; its Athenian hoplite is a
  body mesh plus props at `weapon_R`, `shield_arm` and `helmet`
  ([actor file](https://github.com/0ad/0ad/blob/master/binaries/data/mods/public/art/actors/units/athenians/infantry_spearman_b.xml)).
  This is the closest existing match to what we are building.
- **Roblox:**
  - A fixed attachment list, including `RightGrip` and `LeftGrip`.
  - Grip points are oriented "perpendicular to the lower arm bone ... pointing forward".
  - Layered clothing uses inner and outer fitting shells, with an order number per layer
    ([spec](https://create.roblox.com/docs/avatar/character-bodies/specifications)).
- **Quaternius** (our body source):
  - One 65-joint skin; outfits split into Arms, Body, Legs and Feet.
  - The Arms part carries the bare hands, so skin ships inside each outfit part.
  - The seams overlap: feet 0-0.45 m, legs 0.40-1.05 m, body 0.92-1.56 m. Parts from different
    outfits still meet as long as those bands are kept.

## 11. Known issues, in order

1. **Height scale stretches props.**
   - The base is shortened by the `Shared_Humanoid_Height` parent, which scales **Z only** (0.9).
     Rigid props that follow rotating bones inherit that squash.
   - The approved 2.860 m spear stretches to 3.171 m in the thrust. In the palm-socket candidate
     it measures 2.574 m at idle.
   - The loadout kit restores true size at the standing pose only.
   - **Root fix:** bake the 0.9 height into the rig and meshes, so every object has uniform scale.
     Stopgap: Child Of without scale.
   - This affects every weapon and shield. Fix it before any more fitting.
2. **Spear grip:** in progress (section 7).
3. **The pilot hauberk** still touches the hanging arms (155 triangle pairs; the approved cuirass
   has 401).
4. **The pilot axe and mace blades** face forward only in the standing pose, because they reuse
   the spear grip's orientation. They need their own solved grip.

**Blender 4.4 pitfalls hit while building the kit:**
- A bone's `matrix_local`, read before an edit-mode round trip, returns garbage afterwards; always
  `.copy()` it.
- `Object.matrix_local` is stale for objects hidden with `hide_viewport`; use
  `matrix_parent_inverse @ matrix_basis`.
- `vertex_group_limit_total` ignores `temp_override` and acts on the real active object.
- Datablock names are cut at 63 characters, and a longer name then looks up as `None`.
- `parent_set(ARMATURE_AUTO)` on an object already parented to the scaled rig shifts it; unparent
  first.

## Appendix: files and commands

| Path | What |
|---|---|
| `tools/attachment_sockets.py` | Sol's socket API (`align_by_names`) |
| `tools/attachment_nudge.py` | Nudges and the drag write-back |
| `tools/gear_kit.py` | Loadouts, true-size props, weight transfer, hide regions, validation, review renders |
| `tools/body_charts.py` | Labelled charts |
| `tools/gear_kit_selftest.py` | Self-test for the three modules above |
| `shared_humanoid/candidates/gear_loadout_pilot/` | Pilot sockets (`gear_frames.json`), `items.json`, six loadouts, baseline, review sheets and the builder scripts |
| `shared_humanoid/review/charts/` | The labelled charts |

Run from the repository root, headless, at low priority:

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$approved = 'art/hoplite/shared_spearman/shared_spearman.blend'
$pilot = 'art/shared_humanoid/candidates/gear_loadout_pilot'
& $blender --background -t 2 --factory-startup --python-exit-code 1 --python art/tools/gear_kit_selftest.py
& $blender --background -t 2 --factory-startup --python-exit-code 1 $approved --python "$pilot/calibrate_gear_frames.py"
& $blender --background -t 2 --factory-startup --python-exit-code 1 $approved --python "$pilot/build_loadouts.py"
& $blender --background -t 2 --factory-startup --python-exit-code 1 $approved --python "$pilot/run_charts.py"
& "$pilot/run_nudge_roundtrip.ps1"
```

The builders write to `out/` next to themselves (git-ignored); the reviewed copies are in
`review/`.

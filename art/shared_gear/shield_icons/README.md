# Designs for 1181-1308: shields, the Icon Bearer, the Varangian

Designs common in the game's window, 1181-1308, for the author to choose from. The author, 2026-09-27:
- "I had an idea for shield iconography, it might be neat to have it vary a bit"
- "Collect designs and icons that would be common around 1181 to 1308 and we can use them for the shields and icon
  bearer"
- "Likewise good designs for the Vrangian shields. I don't know if they'd have that Norse bird design I currently have
  on theirs"

How the folder works:
- **Drawn by us:** every design is our own drawing from simple geometry. No image was traced or copied, and nothing
  downloaded is in the repo. The symbols are public domain; the sources below were only looked at (2026-09-27).
- **Rebuild:** `py -3 art/shared_gear/shield_icons/make_icons.py` redraws the whole folder, contact sheet included.
  Every PNG has an SVG of the same drawing beside it.
- **Emblems** (shields, Varangian): 1024 x 1024, one colour (white) on transparent. The shield's field is the team
  colour, so the emblem is its only painted part; tint it when applying it (gold on the sheet).
- **Banner:** `banner_bandon.png` is the outline of a bandon, a square with three streamers (1024 x 512). Its emblem
  is a shield emblem's PNG set in the square.
- **Icons:** `icon_*.png`, full colour, 560 x 760. That is the panel's painted field inside its gold frame
  (0.28 x 0.38 m at 2000 px/m). The field, halo, face and robe colours are `ib_common.build_icon`'s materials; hair,
  Christ's dark blue himation, armour, the Child's robe, the pale spear and staff, and the wings are ours.
- **Game sizes:**
  - a 0.5 m round shield: 29 px, at the sprites' 57.37 px/m;
  - the Varangian's shield, rim 0.812 m: 47 px;
  - the icon panel, 0.34 x 0.44 m: 20 x 25 px.
- **The sheets:**
  - `contact_sheet.png`: the shields, gold on the game's red and blue team tints, in-period designs first (so the
    numbers differ from the first sheet, 65a7f88; the file names do not);
  - `contact_sheet_icon_bearer.png`: the Icon Bearer's banners and icons;
  - `contact_sheet_varangian.png`: the Varangian's round-shield candidates beside the current raven shield.

**Ratings.** Shields, banners and icons are rated by their evidence for 1181-1308:
- **In period:** dated inside the window;
- **12th c.:** 12th-century evidence, at or just before 1181;
- **Near:** evidence from just before and just after, none found inside;
- **Earlier:** only before. These stay in the folder, listed last.

The Varangian candidates are rated **attested**, **plausible** or **weak**, as the lead asked.

## Shields

| # | Emblem (file) | What it is | Evidence: where and when | 1181-1308 | Notes |
|---|---|---|---|---|---|
| 1 | Quartered (`quartered`) | The field quartered, two quarters painted | St George's kite shield, quartered red and green inside a meander border, on a 13th-century relief icon from St Paraskevi Ikonomou, Kastoria, now in the Byzantine Museum, Athens ([Commons](https://commons.wikimedia.org/wiki/File:Saint_Paraskevi_Ikonomou_Church_Saint_George_Icon_13_Century.jpg)). | In period (13th c.) | Fills the square, so the shield's outline clips it: fits round and kite shields. The meander border is left to the rim. |
| 2 | Scalloped sun (`scalloped_sun`) | Scalloped band round a four-lobed centre, with a boss | St George's round shield on the icon of St George with scenes from his life, Sinai, first half of the 13th century ([Commons](https://commons.wikimedia.org/wiki/File:St_George_Icon_Sinai_13th_century.jpg)). | In period (13th c.) | Our simplification of one painted shield; for round shields. |
| 3 | Double-barred cross (`patriarchal_cross`) | Patriarchal cross: a short bar above the main one | Theodore I Laskaris's aspron trachy, 1212-1221: the emperor and a nimbate military saint in armour hold a double-barred cross on steps between them ([Commons](https://commons.wikimedia.org/wiki/File:Aspron_trachy_of_Theodore_I_Laskaris.png)). Earlier: the Limburg Staurotheke, 945-959 ([Wikipedia](https://en.wikipedia.org/wiki/Limburg_Staurotheke)); a "patriarchal cross on four steps" on a 9th-century fleet commander's seal ([Commons](https://commons.wikimedia.org/wiki/File:Seal_of_Niketas,_commander_of_the_Imperial_Fleet.jpg)). | In period (coins, 1212-1221) | Often set on steps; left off here to keep it apart from No. 4. |
| 4 | Cross on steps (`calvary_cross`) | Latin cross on three steps (Calvary cross) | The same 1212-1221 coin: its cross stands on steps. It "first appears on coinage from the time of Byzantine Emperor Heraclius (r. 610-641)" ([Christian cross variants](https://en.wikipedia.org/wiki/Christian_cross_variants)); an "ornate double cross on steps" on a 10th-century strategos's seal ([Commons](https://commons.wikimedia.org/wiki/File:Seal_of_Michael,_strategos_of_Seleukeia.jpg)). | In period (coins, 1212-1221) | Not tied to Heraclius. Tall: suits a kite shield, smaller on a round one. |
| 5 | Greek cross (`greek_cross`) | Equal-armed cross | A "Greek square cross" on a cavalry banner in the Madrid Skylitzes, a 12th-century manuscript ([Commons redrawing, fol. 43b](https://commons.wikimedia.org/wiki/File:Byzantine_banner,_Madrid_Skylitzes,_fol._43b.png); [Madrid Skylitzes](https://en.wikipedia.org/wiki/Madrid_Skylitzes)). "In the 10th century, the cross became a more prominent symbol" on standards ([Byzantine flags and insignia](https://en.wikipedia.org/wiki/Byzantine_flags_and_insignia)). English crusaders took crosses in 1188, and English soldiers wore red crosses from the 1270s ([Flag of England](https://en.wikipedia.org/wiki/Flag_of_England)). | In period (banners, crusaders' crosses) | The boldest shape here; reads at any size. |
| 6 | Ball-ended cross (`ball_cross`) | Cross whose arms end in discs | Cavalry banners in the Madrid Skylitzes (12th century), fol. 30v and 31r ([Commons redrawing, 30v](https://commons.wikimedia.org/wiki/File:Byzantine_banner,_Madrid_Skylitzes,_fol._30v.png); [31r](https://commons.wikimedia.org/wiki/File:Byzantine_banner,_Madrid_Skylitzes,_fol._31r.png)). | 12th c. | The banners' cross is thin; thickened here for game size. |
| 7 | Rosette (`rosette`) | Eight-petalled rosette in a ring | A Guard shield in the Madrid Skylitzes (12th century) has petals round its boss inside a ring (Varangian V3, below). The Middle Byzantine "rosette caskets" are named for their rows of carved rosettes, e.g. the Veroli Casket, late 10th or early 11th century ([Veroli Casket](https://en.wikipedia.org/wiki/Veroli_Casket)). | 12th c. | Petals widened for game size. |
| 8 | IC XC NIKA cross (`ic_xc_nika_cross`) | Cross with IC XC / NI KA, "Jesus Christ conquers", in the quarters | "IC XC NIKA" on 12th-century Sicilian coins of Roger II ([Christogram](https://en.wikipedia.org/wiki/Christogram)). Earlier: the anonymous Class C follis, 1034-1041, a coin that names no emperor ([Commons](https://commons.wikimedia.org/wiki/File:Byzantine_coin,_Class_C_follis_attributed_to_Michael_IV_%28FindID_6442%29.jpg)). | 12th c. (Norman Sicily) | Our own block letters. They blur at 30 px into a cross with four marks. |
| 9 | Cross with four discs (`four_discs_cross`) | Cross with a disc in each quarter | "Images of flags with crosses quartered with golden discs survive from the 10th century" ([Byzantine flags and insignia](https://en.wikipedia.org/wiki/Byzantine_flags_and_insignia), citing Babuin 2001). | Earlier (10th c.) | The author's lean for the Icon Bearer's banner. Not the excluded four-B cross, which has B shapes in the quarters. |
| 10 | Flared cross (`flared_cross`) | Cross whose arms widen toward their ends | The "Byzantine cross", with "outwardly widening ends", common in relics until c. 800 ([Christian cross variants](https://en.wikipedia.org/wiki/Christian_cross_variants)); St Theodore Tiron holds one in the Hosios Loukas mosaics, katholikon c. 1011-12 ([Commons](https://commons.wikimedia.org/wiki/File:Hosios_Loukas_%28diakonikon,_east_lunette%29_-_Theodore_Tiron.jpg); [Hosios Loukas](https://en.wikipedia.org/wiki/Hosios_Loukas)). | Earlier | Reads well at 30 px. |
| 11 | Cross-crosslet on steps (`cross_crosslet`) | Cross on steps whose arms end in small crossbars, pellets at the tips | "Seen on several coins and artifacts of the Late Macedonian, Doukas, and Early Komnenos dynasties of the Byzantine Empire (c.950-1092)" ([Christian cross variants](https://en.wikipedia.org/wiki/Christian_cross_variants)). | Earlier (to 1092) | Our simplification: pellets at the three tips only. Its detail blurs at 30 px. |
| 12 | Chi-Rho (`chi_rho`) | Monogram of Christ: X (chi) through P (rho) | "Displayed on the labarum military standard used by Constantine I in 312 AD"; 4th-century sarcophagi ([Christogram](https://en.wikipedia.org/wiki/Christogram); [Chi Rho](https://en.wikipedia.org/wiki/Chi_Rho)). | Earlier (4th c.) | The author's choice for the Border Rider's shield (DESIGN.md). The monogram only, not Constantine's labarum. |
| 13 | Iota-Chi (`iota_chi`) | I and X crossed as a six-armed star | "Found in early Christian ossuaries in Palestine"; a 4th-century sarcophagus from Constantinople ([Christogram](https://en.wikipedia.org/wiki/Christogram)). | Earlier | The ring is our addition, so it reads as a wheel at 30 px. |
| 14 | Staurogram (`staurogram`) | Tau-Rho: a cross with a P's loop on top | Early New Testament papyri; a Christian symbol "from c. the 4th century"; on a solidus of Anastasius I, 507-518 ([Staurogram](https://en.wikipedia.org/wiki/Staurogram)). | Earlier | Reads as a cross with a knob at 30 px. |

## Icon Bearer: banners

"The *bandon* was the main Byzantine battle standard from the 6th century on", "a square or rectangular field with
streamers attached" ([Byzantine flags and insignia](https://en.wikipedia.org/wiki/Byzantine_flags_and_insignia)). The
Madrid Skylitzes banners use "a relatively restricted range of colours (red, white, and blue) used either
monochromatically or in alternating bands" (same article). The sheet shows each bandon in the team colour with its
emblem in gold.

| # | Banner | Emblem file | Evidence: where and when | 1181-1308 | Notes |
|---|---|---|---|---|---|
| 1 | Cross with four discs | `four_discs_cross` | Flags with "crosses quartered with golden discs" from the 10th century (Babuin 2001, via the same article). | Earlier (10th c.) | The author's lean. The source gives the discs as gold, not the field's colour; here the field is the team colour. |
| 2 | Ball-ended cross | `ball_cross` | Madrid Skylitzes, fol. 30v and 31r: a light cross with discs at its ends on a red field ([Commons redrawings](https://commons.wikimedia.org/wiki/File:Byzantine_banner,_Madrid_Skylitzes,_fol._30v.png)). | 12th c. | |
| 3 | Greek cross | `greek_cross` | Madrid Skylitzes, fol. 43b: a "Greek square cross" ([Commons redrawing](https://commons.wikimedia.org/wiki/File:Byzantine_banner,_Madrid_Skylitzes,_fol._43b.png)). | 12th c. | |
| 4 | Plain, streamers only | none | Madrid Skylitzes, fol. 42v and 80r: plain pennants in red, white and blue ([Commons redrawing](https://commons.wikimedia.org/wiki/File:Byzantine_pennants,_Madrid_Skylitzes,_fol._42v.png)). | 12th c. | |

Just after the window, Pseudo-Kodinos (14th century) lists processional banners in the same article:
- one named *archistratēgos*, the Orthodox title of the Archangel Michael, "Supreme Commander of the Heavenly Hosts"
  ([Michael](https://en.wikipedia.org/wiki/Michael_%28archangel%29));
- one "in the form of a cross with the images of St. Demetrius, St. Procopius, St. Theodore Tiro and St. Theodore
  Stratelates";
- one "depicting St. George on horseback";
- one "in the shape of a dragon".

A saint's banner could therefore carry one of the icons below.

## Icon Bearer: icons

Simplified for the panel at game scale, about 20 x 25 px: bold shapes, a halo and blocks of colour, no fine faces.
The sheet shows each icon large, at game size and at 4x.

| # | Icon (file) | What it shows here | Evidence for 1181-1308 | Rating |
|---|---|---|---|---|
| 1 | The panel now (`icon_current`) | Red robe, gold halo, a face | `ib_common.build_icon`, drawn from its numbers for comparison. | |
| 2 | Virgin Hodegetria (`icon_hodegetria`) | The Virgin holding the Child on her arm and pointing to him | See the Hodegetria evidence below. | Prized in the window; carrying it not verified here |
| 3 | Virgin and Child, frontal (`icon_nikopoios`) | The Virgin holding the Child before her (the Nikopoios type) | Isaac II's hyperpyron, 1185-1195: "The Virgin enthroned facing, holding the nimbate head of the infant Christ" ([Commons](https://commons.wikimedia.org/wiki/File:Hyperpyron_IsaacII.jpg)). The type "was carried as a banner and hung at the gates of Constantinople" and "was considered as the protector of the state and of the army" ([Nicopeia](https://en.wikipedia.org/wiki/Nicopeia), undated). | In period |
| 4 | Christ Pantokrator (`icon_pantokrator`) | Bust with a cross in the halo, a Gospel book and a blessing hand | "Christ Pantokrator enthroned facing" on the gold coins of Alexios I, 1092/3-1118 ([Commons](https://commons.wikimedia.org/wiki/File:Hyperpyron_of_Alexios_I.jpg)), John II, 1118-1122 ([Commons](https://commons.wikimedia.org/wiki/File:Hyperpyron_of_John_II_Komnenos,_1118-1122_AD.jpg)), and Theodore II at Magnesia, 1254/5 ([Commons](https://commons.wikimedia.org/wiki/File:Hyperpyron_of_Theodore_II.jpg)). | In period; not found carried in battle |
| 5 | St George (`icon_george`) | Young, dark hair, armour, red cloak, spear and small round shield | See the military saints' evidence below. | In period |
| 6 | St Demetrios (`icon_demetrios`) | Banner and oval shield, as on the Komnenian seal | See the military saints' evidence below. | In period |
| 7 | St Theodore (`icon_theodore`) | Black hair, pointed beard, spear and shield | See the military saints' evidence below. | Near: before and after the window |
| 8 | St Michael (`icon_michael`) | The archangel: wings, a staff and an orb | See St Michael's evidence below. | In period |

**The Virgin Hodegetria.**
- It was "the traditional protectress of Byzantine Constantinople", and "at times of siege it was paraded along the
  city walls" ([Palladium](https://en.wikipedia.org/wiki/Palladium_%28protective_image%29), undated).
- The Byzantine emperors are said to have carried it at the head of their triumphal processions
  ([de.wikipedia, Hodegetria](https://de.wikipedia.org/wiki/Hodegetria), undated).
- Under Latin rule, 1204-1261, "an icon of the Theotokos Hodegetria was housed" in the Pantokrator monastery
  ([Zeyrek Mosque](https://en.wikipedia.org/wiki/Zeyrek_Mosque)).
- Not found in the sources I could fetch: the icon carried before Michael VIII when he entered the city on
  15 August 1261. The pages on the entry name only the date and the Golden Gate
  ([Walls of Constantinople](https://en.wikipedia.org/wiki/Walls_of_Constantinople)).

**The military saints (Nos. 5-7).**
- A Komnenian seal, late 11th to early 12th century, shows "Demetrius holding banner in right hand and oval shield in
  left, George holding spear in right hand, with which he transfixes a serpent below, and small round shield
  (buckler) in left". Its description adds that the two "became familiar iconographic types during the rule of the
  Comnenid dynasty" ([Commons](https://commons.wikimedia.org/wiki/File:Seal_of_Manuel_Komnenos,_kouropalates.jpg)).
- St George has 13th-century icons at Sinai and Kastoria (Shields Nos. 1 and 2). The Franks credited him at Antioch
  in 1098 ([Saint George](https://en.wikipedia.org/wiki/Saint_George)).
- Demetrios became "one of the most important Orthodox military saints, often paired with Saint George"
  ([Demetrius of Thessaloniki](https://en.wikipedia.org/wiki/Demetrius_of_Thessaloniki)).
- Both Theodores "are shown with thick black hair and pointed beards"
  ([Theodore Stratelates](https://en.wikipedia.org/wiki/Theodore_Stratelates)).
  - Before the window: the Harbaville Triptych, "of the middle of the 10th century"
    ([Harbaville Triptych](https://en.wikipedia.org/wiki/Harbaville_Triptych);
    [Commons](https://commons.wikimedia.org/wiki/File:Triptych_Harbaville_Louvre_OA3247_n4.jpg)), and Hosios Loukas,
    c. 1011-12.
  - After it: Pseudo-Kodinos's banner, above.
  - The 1212-1221 coin under Shields No. 3 shows an armoured military saint, but I could not read his name.

**St Michael.**
- Isaac II's hyperpyron, 1185-1195, shows "Isaac, holding cruciform sceptre, and Archangel Michael; both holding a
  sword between" ([Commons](https://commons.wikimedia.org/wiki/File:Hyperpyron_IsaacII.jpg)).
- The seal of Michael, grand interpreter of the Varangians, shows "l'archange saint Michel debout tenant de la main
  droite le sceptre, de la main gauche le globe": the archangel standing, sceptre in his right hand, globe in his
  left (Schlumberger 1884, p. 350; [Commons](https://commons.wikimedia.org/wiki/File:SealOfGrandInterpreter.jpg)).

## Varangian

**The Guard in the window.** The details below are all from [Varangian Guard](https://en.wikipedia.org/wiki/Varangian_Guard):
- "largely recruited from Anglo-Saxons" by the late 11th century, after a large emigration in 1088;
- Kinnamos (late 12th century) calls the axe-bearers "the British nation";
- it defended Constantinople in 1204;
- its last formal mention is escort duty after Pelagonia in 1259, and "Varangians with their axes" still appear
  in 1329.

**The evidence is thin.** No written source I found says what the Guard painted on its shields. The one direct
witness is the Madrid Skylitzes (12th century). In its scene of Leo V's body dragged through the Skyla Gate
([Commons](https://commons.wikimedia.org/wiki/File:The_body_of_Leo_V_is_dragged_to_the_Hippodrome_through_the_Skyla_Gate.jpg)),
the guard with axes carries shields: mostly red round shields, one gold, one kite. Wikipedia's article captions that
picture "Depiction of the Varangian Guard".

**The author's ruling (DESIGN.md):** a round shield, and "historically accurate" iconography "with a little wiggle
room". Every candidate is therefore drawn for a round shield, round the current model's iron boss (0.216 m) and rim
(0.812 m). The axe and the dragon pass behind the boss, as the raven does now.

| # | Design (file) | What it is | Evidence | Rating |
|---|---|---|---|---|
| Now | Raven (current, the downloaded "Viking Shield") | A raven on dark red | The raven banner: from the Anglo-Saxon Chronicle's Viking force of 878 to Harald Hardrada's at Stamford Bridge in 1066. The article's only raven on a shield is on the Vendel I shield (Sweden, late 6th to early 7th century); it has nothing Byzantine or Varangian ([Raven banner](https://en.wikipedia.org/wiki/Raven_banner)). | attested 878-1066, war banner only |
| V1 | Rings round the boss (`varangian_rings`) | Concentric rings | A red Guard shield with rings round its boss, in the Skylitzes scene above. | Attested |
| V2 | Band of marks (`varangian_marks`) | A band of short strokes round the boss | Two red Guard shields there have a band of letter-like marks round the boss. | Attested. Drawn as plain strokes; the painted marks look like letters. |
| V3 | Petal wheel (`varangian_petals`) | Eight petals round the boss inside a ring | A red Guard shield there. | Attested |
| V4 | Plain, boss only (no file) | The team colour and the boss | A plain gold Guard shield there. | Attested |
| V5 | Three roundels (`varangian_roundels`) | Three small rings round the boss | A Guard kite shield in the same scene has small rings; set here on a round shield. | Plausible |
| V6 | The Guard's axe (`varangian_axe`) | One axe lying level | See the seal evidence below. | Plausible: a sign of the Guard in the period, never shown on a shield |
| V7 | Cross to the rim (`varangian_cross`) | A plain cross across the whole shield | See the cross evidence below. | Plausible: English and in period, not recorded in the Guard |
| V8 | Dragon (`varangian_dragon`) | A winged dragon, its body behind the boss | See the dragon evidence below. | Weak: always a standard, never a shield device, and not the Guard's |

**The Guard's axe (V6).**
- The seal of Michael, "pansébaste, sébaste et grand interprète des Varègues" (pansebastos, sebastos and grand
  interpreter of the Varangians), carries at the foot of its reverse "la fameuse hache, cette arme spéciale aux
  Varègues": the famous axe, the Varangians' own weapon (Mordtmann 1882, quoted by Schlumberger 1884, pp. 349-350;
  [Commons](https://commons.wikimedia.org/wiki/File:SealOfGrandInterpreter.jpg)).
- The *pansebastos* forms of the title belong to the Komnenian period ([Sebastos](https://en.wikipedia.org/wiki/Sebastos)).
- Byzantine writers called the Guard "axe-bearing barbarians", and Kinnamos (late 12th century) calls them
  "axe-bearers" ([Varangian Guard](https://en.wikipedia.org/wiki/Varangian_Guard)).
- The drawing leaves off the loop that Mordtmann describes at the grip's end: at game size it made the axe read as a
  key.

**Cross to the rim (V7).**
- English crusaders took a white cross in 1188, Henry II's choice when he and Philip II agreed to go on crusade.
- English soldiers wore red crosses "from the reign of Edward I (1270s), or perhaps slightly earlier, in the Battle
  of Evesham of 1265". In 1277 foot soldiers had pennoncels "of the arms of Saint George"
  ([Flag of England](https://en.wikipedia.org/wiki/Flag_of_England)).
- A cross was also the commonest Byzantine banner device (Shields No. 5).

**Dragon (V8).**
- Harold's dragon standard appears on the Bayeux Tapestry, c. 1070s.
- Henry of Huntingdon (12th century) tells of a golden dragon raised at Burford in 752.
- "Dragon standards were in fairly wide use in Europe at the time", with "no evidence that it explicitly identified
  Wessex" ([Flag of Wessex](https://en.wikipedia.org/wiki/Flag_of_Wessex);
  [Commons, the Tapestry's dragon](https://commons.wikimedia.org/wiki/File:Dragon_banner_-_Harold_Rex_interfectus_est.jpg)).
- A Byzantine banner "in the shape of a dragon" appears in Pseudo-Kodinos (14th century).

**English heraldry, checked and not drawn.** The English shields on the Bayeux Tapestry have plain fields, borders
and dots, and "no system of hereditary coats of arms" ([Bayeux Tapestry](https://en.wikipedia.org/wiki/Bayeux_Tapestry)).
English heraldry of 1181-1308 was personal or royal, so none of it is drawn here.

## What the sources show about shields

- **Madrid Skylitzes (12th century):** in the battle scenes I checked, soldiers carry plain round or kite shields,
  one colour with a rim and a boss:
  [Byzantines driving the Arabs to flight](https://commons.wikimedia.org/wiki/File:Byzantines_driving_the_Arabs_to_flight.jpg),
  [Krateros and the Cretan Saracens](https://commons.wikimedia.org/wiki/File:Byzantines_under_Krateros_defeat_the_Cretan_Saracens.jpg),
  [Phokas and Skleros](https://commons.wikimedia.org/wiki/File:BattlePhokasSkleros.jpg).
  - Its Guard shields add rings, marks and petals round the boss (Varangian above).
- **Hosios Loukas (11th century):** the mosaics show St George and St Theodore Tiron with plain shields, Theodore's
  with a decorated rim ([George](https://commons.wikimedia.org/wiki/File:Agios_Georgios_Hosios_Loukas.jpg);
  [Theodore](https://commons.wikimedia.org/wiki/File:Hosios_Loukas_%28nave,_south_arch%29_-_Theodore_Tiron.jpg)).
  - So some soldiers carrying no emblem is also true to the period.
- **Komnenian shields** "were usually of the long 'kite' shape, though round shields are still shown in pictorial
  sources" ([Byzantine army (Komnenian era)](https://en.wikipedia.org/wiki/Byzantine_army_%28Komnenian_era%29)).
  - Kite shields had "entirely superseded round shields in the Komnenian army by the mid twelfth century"
    ([Kite shield](https://en.wikipedia.org/wiki/Kite_shield)).

## Left out: tied to an emperor or dynasty

- The double-headed eagle: "not securely attested in connection with the emperor until the chrysobull of Andronikos
  II Palaiologos in 1301" ([Byzantine flags and insignia](https://en.wikipedia.org/wiki/Byzantine_flags_and_insignia)).
- The tetragrammatic cross (four B shapes in the quarters), linked to Andronikos II and Michael IX.
- Emperors' monograms, Constantine's labarum as his standard, and Andronikos II's crowned lion.
- The banner "with the emperor on horseback" in Pseudo-Kodinos.

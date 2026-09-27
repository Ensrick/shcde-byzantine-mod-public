# Shield emblems, 1181-1308

Emblems for varying the shields per soldier, like the Border Rider's horse coats (the author, 2026-09-27: "I had an
idea for shield iconography, it might be neat to have it vary a bit" / "perhaps you could have an agent collect common
icons not associated with a specific emporer to put in a folder").

- **One PNG per emblem:** 1024 x 1024, one colour (white) on transparent. The shield's field is the team colour, so the
  emblem is its only painted part; tint it when applying it (gold on the sheet).
- **Sources:** an SVG of the same drawing sits beside each PNG. `make_icons.py` draws both from simple geometry and
  rebuilds the whole folder, contact sheet included: `py -3 art/shared_gear/shield_icons/make_icons.py`.
- **Drawn by us:** no image was traced or copied, and nothing downloaded is in the repo. The symbols are public domain;
  the sources below were only looked at (2026-09-27).
- **Size:** each emblem sits inside a circle of radius 440 px (the canvas edge is 512), clear of a round shield's rim.
  No. 14 fills the whole square and lets the shield's outline clip it. Game size is about 30 px: a 0.5 m shield at the
  sprites' 57.37 px/m is 29 px across.
- **`contact_sheet.png`:** each emblem in gold on the game's red and blue team tints, at 200 px and at 30 px, with the
  30 px image also shown at 4x.

## The emblems

| # | Emblem (file) | What it is | Attested: where, when, source | Fits 1181-1308? | Notes |
|---|---|---|---|---|---|
| 1 | Greek cross (`greek_cross`) | Equal-armed cross | A "Greek square cross" on a Byzantine cavalry banner in the Madrid Skylitzes, a 12th-century manuscript ([Commons redrawing, fol. 43b](https://commons.wikimedia.org/wiki/File:Byzantine_banner,_Madrid_Skylitzes,_fol._43b.png)). "In the 10th century, the cross became a more prominent symbol" on standards ([Byzantine flags and insignia](https://en.wikipedia.org/wiki/Byzantine_flags_and_insignia)). | Yes | The boldest shape here; reads at any size. |
| 2 | Flared cross (`flared_cross`) | Cross whose arms widen toward their ends | The "Byzantine cross", an "upright cross with outwardly widening ends", common in Byzantine relics until c. 800 ([Christian cross variants](https://en.wikipedia.org/wiki/Christian_cross_variants)). St Theodore Tiron holds a small flared cross in the Hosios Loukas mosaics, katholikon c. 1011-12 ([Commons photo](https://commons.wikimedia.org/wiki/File:Hosios_Loukas_%28diakonikon,_east_lunette%29_-_Theodore_Tiron.jpg); [Hosios Loukas](https://en.wikipedia.org/wiki/Hosios_Loukas)). | Yes; the form is mostly earlier | Reads well at 30 px. |
| 3 | Ball-ended cross (`ball_cross`) | Cross whose arms end in discs | Byzantine cavalry banners in the Madrid Skylitzes (12th century), fol. 30v and 31r ([Commons redrawing, 30v](https://commons.wikimedia.org/wiki/File:Byzantine_banner,_Madrid_Skylitzes,_fol._30v.png); [31r](https://commons.wikimedia.org/wiki/File:Byzantine_banner,_Madrid_Skylitzes,_fol._31r.png)). | Yes | The banners' cross is thin; thickened here for game size. |
| 4 | Cross with four discs (`four_discs_cross`) | Cross with a disc in each quarter | "Images of flags with crosses quartered with golden discs survive from the 10th century" ([Byzantine flags and insignia](https://en.wikipedia.org/wiki/Byzantine_flags_and_insignia), citing Babuin 2001). | Yes | A flag design put on a shield (our choice). Not the excluded four-B cross, which has B shapes in the quarters. |
| 5 | IC XC NIKA cross (`ic_xc_nika_cross`) | Cross with IC XC / NI KA, "Jesus Christ conquers", in the quarters | Reverse of the anonymous Class C follis, 1034-1041, a coin that names no emperor ([Commons, find 6442](https://commons.wikimedia.org/wiki/File:Byzantine_coin,_Class_C_follis_attributed_to_Michael_IV_%28FindID_6442%29.jpg)). IC XC NIKA on 12th-century Sicilian coins of Roger II ([Christogram](https://en.wikipedia.org/wiki/Christogram)). | Yes | Our own block letters. They blur at 30 px, where it reads as a cross with four marks; better on a big shield. |
| 6 | Cross on steps (`calvary_cross`) | Latin cross on three steps (Calvary cross) | It "first appears on coinage from the time of Byzantine Emperor Heraclius (r. 610-641)" ([Christian cross variants](https://en.wikipedia.org/wiki/Christian_cross_variants)); crosses on steps stay common on Middle Byzantine lead seals, e.g. an "ornate double cross on steps" on the seal of Michael, strategos of Seleukeia, c. 10th century ([Commons](https://commons.wikimedia.org/wiki/File:Seal_of_Michael,_strategos_of_Seleukeia.jpg)). | Yes; 7th-century origin | Not tied to Heraclius: in use for centuries after him. Tall, so it suits a kite shield; smaller on a round one. |
| 7 | Double-barred cross (`patriarchal_cross`) | Patriarchal cross: a short bar above the main one | The "double-armed cross" of the Limburg Staurotheke, a True Cross reliquary of 945-959 ([Limburg Staurotheke](https://en.wikipedia.org/wiki/Limburg_Staurotheke)); a "patriarchal cross on four steps" on the seal of Niketas, commander of the imperial fleet, mid to late 9th century ([Commons](https://commons.wikimedia.org/wiki/File:Seal_of_Niketas,_commander_of_the_Imperial_Fleet.jpg)); on coins from the 8th century ([Patriarchal cross](https://en.wikipedia.org/wiki/Patriarchal_cross)). | Yes | Seals often set it on steps too; left off here to keep it apart from No. 6. |
| 8 | Cross-crosslet on steps (`cross_crosslet`) | Cross on steps whose arms end in small crossbars, with pellets at the tips | "Seen on several coins and artifacts of the Late Macedonian, Doukas, and Early Komnenos dynasties of the Byzantine Empire (c.950-1092)" ([Christian cross variants](https://en.wikipedia.org/wiki/Christian_cross_variants)). | Yes; Middle Byzantine | Used under three dynasties, so tied to none. Our simplification: pellets at the three tips only. Its detail blurs at 30 px; best on a big kite shield. |
| 9 | Chi-Rho (`chi_rho`) | Monogram of Christ: X (chi) through P (rho) | "Displayed on the labarum military standard used by Constantine I in 312 AD"; 4th-century sarcophagi ([Christogram](https://en.wikipedia.org/wiki/Christogram); [Chi Rho](https://en.wikipedia.org/wiki/Chi_Rho)). | Earlier (4th century) | The author's choice for the Border Rider's shield (DESIGN.md). The monogram only, not Constantine's labarum. The X is opened out so the P's loop stays clear at 30 px. |
| 10 | Iota-Chi (`iota_chi`) | Monogram of Jesus Christ: I and X crossed as a six-armed star | "Found in early Christian ossuaries in Palestine"; a 4th-century sarcophagus from Constantinople ([Christogram](https://en.wikipedia.org/wiki/Christogram)). | Earlier | The ring is our addition, so it reads as a wheel at 30 px. |
| 11 | Staurogram (`staurogram`) | Tau-Rho: a cross with a P's loop on top | Early New Testament papyri (P66, P45, P75); a Christian symbol "from c. the 4th century"; on a solidus of Anastasius I, 507-518 ([Staurogram](https://en.wikipedia.org/wiki/Staurogram)). | Earlier | Reads as a cross with a knob at 30 px. |
| 12 | Rosette (`rosette`) | Eight-petalled rosette in a ring | The Middle Byzantine "rosette caskets", about 43 ivory boxes named for their rows of carved rosettes, e.g. the Veroli Casket, Constantinople, late 10th or early 11th century ([Veroli Casket](https://en.wikipedia.org/wiki/Veroli_Casket); [Commons photo, end panel](https://commons.wikimedia.org/wiki/File:Veroli_casket_end_panel.jpg)). | Yes, but decorative rather than military | Petals widened for game size. |
| 13 | Scalloped sun (`scalloped_sun`) | Scalloped band round a four-lobed centre, with a boss | St George's round shield on the icon of St George with scenes from his life, Sinai, first half of the 13th century ([Commons](https://commons.wikimedia.org/wiki/File:St_George_Icon_Sinai_13th_century.jpg)). | Yes (13th century) | Our simplification of one painted shield; for round shields. |
| 14 | Quartered (`quartered`) | The field quartered, two quarters painted | St George's kite shield, quartered in red and green inside a meander border, on a 13th-century relief icon from St Paraskevi Ikonomou, Kastoria, now in the Byzantine Museum, Athens ([Commons](https://commons.wikimedia.org/wiki/File:Saint_Paraskevi_Ikonomou_Church_Saint_George_Icon_13_Century.jpg)). | Yes (13th century) | Fills the square, so the shield's outline clips it: fits round and kite shields. The icon's meander border is left to the rim. |

## What the sources show about shields

- In the Madrid Skylitzes (12th century) battle scenes checked here, the soldiers carry plain round or kite shields:
  one colour with a rim and a boss ([Byzantines driving the Arabs to flight](https://commons.wikimedia.org/wiki/File:Byzantines_driving_the_Arabs_to_flight.jpg);
  [Krateros and the Cretan Saracens](https://commons.wikimedia.org/wiki/File:Byzantines_under_Krateros_defeat_the_Cretan_Saracens.jpg);
  [Phokas and Skleros](https://commons.wikimedia.org/wiki/File:BattlePhokasSkleros.jpg)). The 11th-century Hosios
  Loukas mosaics show St George and St Theodore Tiron with plain shields, Theodore's with a decorated rim
  ([George](https://commons.wikimedia.org/wiki/File:Agios_Georgios_Hosios_Loukas.jpg);
  [Theodore](https://commons.wikimedia.org/wiki/File:Hosios_Loukas_%28nave,_south_arch%29_-_Theodore_Tiron.jpg)).
  So some soldiers carrying no emblem is also true to the period.
- Painted shield designs appear on the 13th-century icons of St George (Nos. 13 and 14). The other emblems come from
  banners, coins, seals and reliquaries of the same centuries.
- Komnenian shields "were usually of the long 'kite' shape, though round shields are still shown in pictorial
  sources" ([Byzantine army (Komnenian era)](https://en.wikipedia.org/wiki/Byzantine_army_%28Komnenian_era%29)); kite
  shields had "entirely superseded round shields in the Komnenian army by the mid twelfth century"
  ([Kite shield](https://en.wikipedia.org/wiki/Kite_shield)).
- The Skylitzes banners use "a relatively restricted range of colours (red, white, and blue) used either
  monochromatically or in alternating bands" ([Byzantine flags and insignia](https://en.wikipedia.org/wiki/Byzantine_flags_and_insignia)).
- Saints' banners (St Demetrios, St Theodore, St George on horseback: Pseudo-Kodinos, late Byzantine) carry figures,
  too detailed for a 30 px shield, so none is drawn here.

## Left out: tied to an emperor or dynasty

- The double-headed eagle: "not securely attested in connection with the emperor until the chrysobull of Andronikos
  II Palaiologos in 1301" ([Byzantine flags and insignia](https://en.wikipedia.org/wiki/Byzantine_flags_and_insignia)).
- The tetragrammatic cross (four B shapes in the quarters), linked to Andronikos II and Michael IX.
- Emperors' monograms, Constantine's labarum as his standard, and Andronikos II's crowned lion.

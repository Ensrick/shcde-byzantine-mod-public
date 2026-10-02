# Byzantine voice review sheets

These are **Greek recording drafts with English review meanings** for the eight
Byzantine troop units. The author edits the meanings and the Greek is adapted
accordingly. Use Modern Standard Greek with restrained Byzantine vocabulary.
Record only the Greek text; the [bracketed] cue before each line is a performance
direction and is never spoken.

**Full troop rewrite (author, 2026-10-01):** redo all troop voice scripts with
energy and distinct flavor, extending the Hoplite R2 direction. The seven other
unit sheets now contain 152 R2 prompts in total, including the four previously
omitted Vanguard ATKW alternatives. Recording approvals and deployment are tracked below. Existing audio
is retained until a separate recording installation; script edits alone do not install audio.

**Recording status, 2026-10-02:** the author supplied approved Sentinel (25),
Border Rider (20) and Vanguard (24) R2 recordings, plus Icon Bearer (24) R3.
Their WAV masters and source hashes are under each unit's `audio/` folder.
These 93 recordings and the Varangian's 20 October R2 recordings are installed,
with exact-unit routing and passing source/installed offline checks. The units
runtime is now 0.1.36; existing art and config were retained. Deployment receipts:
[Sentinel](../../runtime/units/sentinel_voice_install.json),
[Border Rider](../../runtime/preview/border_rider_voice_install.json),
[Vanguard](../../runtime/units/vanguard_voice_install.json), and
[Icon Bearer](../../runtime/units/icon_bearer_voice_install.json), and
[Varangian](../../runtime/units/varangian_voice_install.json).
The author's 19 Fire Siphoner R3 recordings are also installed, including
recruitment and the moat refusal. They use the same -14 LUFS median target and
passed full source/installed checks; see the
[Fire Siphoner receipt](../../runtime/units/fire_siphoner_voice_install.json).
Live listening is still unverified.
The Border Rider's first quiet-voice report led to a +5.1 dB gain correction with
a -1 dBFS sample-peak ceiling, installed 2026-10-02. All 20 clip durations
are unchanged and no samples clip. The
[level update receipt](../../runtime/preview/border_rider_voice_level_install.json)
records the bank-only deployment; the louder version awaits listening approval.
The author then reported quiet speech across the roster. The 140 existing
recorded clips (including the Hoplite's 27) have been mastered to a common
-14 LUFS family-median target, retaining the softer disband delivery and every
clip's frame count. See [voice mastering](VOICE_MASTERING.md) for measured
levels, reproduction and the bank-only installer. Listening approval is pending.
With Fire Siphoner added, the recorded roster is seven families and 159 clips.
The author's 20 Cataphract R4 recordings are also ready: their mastered WAVs,
bank and exact-unit runtime 0.1.37 pass full source checks and the installer dry
run. Installation awaits closure of the game; the installer stopped without
changing game files when it found the running process. This completes recording
sets for all eight troop units (179 clip slots). There is no additional troop
script in this roster. The next recording correction is Border Rider Moat1:
`[very loud, forcefully projected, firm] Πολεμώ έφιππος, δεν σκάβω!`
("I fight mounted; I don't dig!"). Save it as `BorderRider_Moat1.mp3`.

**Lord exclusion (author, 2026-10-01):** the Lord unit has no voice lines and is
excluded from this project voice roster. This is intentional, not pending work.
The former `LORD.md` dialogue placeholder has been removed. Do not create a Lord
troop script or add it to this rerecording pass.

**Short lines (author, 2026-10-02):** aim for three or four spoken Greek words
in all remaining recording scripts. The current Icon Bearer and Fire Siphoner
scripts are R3; Cataphract is R4. All 63 prompts fit that range. Performance cues
are nonspoken and do not count toward it. Retain the existing readiness,
movement, dismissal and recruitment rules while shortening. Previously
completed recording sets keep their approvals.

**Icon Bearer character (author, 2026-10-02):** "proud and prodigious."
Give him a booming, larger-than-life presence, hearty warmth and swagger.
He welcomes even a very long march with delight (author, 2026-10-02):
"Glorious! A long march!" Avoid repeating generic distance replies across units.
He cannot dig moats (author, 2026-10-02); all three Moat replies proudly
invoke his duty as Icon Bearer instead of agreeing to work.
Readiness may show eagerness for glory; support should sound personal and
rousing. The long "Lord, have mercy! At your command!" selection is replaced;
the brief mercy prayer now appears in Heal4, paired with encouragement.

**Fire Siphoner moat refusal (author, 2026-10-02):** he cannot dig.
His Moat1 recording must decline the order in character as a fire operator;
do not write acceptance of digging or other moat work for him.

**Cavalry moat refusal (author, 2026-10-02):** cavalry cannot dig moats.
Both Cataphract and Border Rider Moat lines must refuse the order. Native Moat
filenames are inventory slots, not evidence of digging ability. Cataphract's
three prompts and Border Rider's one prompt are corrected. The installed
Border Rider take predates this correction and needs rerecording.

**Delivery (author, 2026-09-29):** every line is fairly loud and intense ("All voicelines should be fairly loud and intense"). Each [cue] says so, starting with "Loud" or "Shouted", and still fits its own line.

**Rerecording rules (author, 2026-10-01):** most disband responses should sound
disappointed and uncertain, such as "Are you sure? Back home, then...", rather than
an exuberant pledge. This emotional direction takes precedence over the general
loud/intense rule for those lines. Recruitment responses must be pithy and short:
"At your service", "Muster" or "Reporting for duty" are the requested examples.
Apply these rules to the Hoplite rewrite and subsequent unit rewrites, including
the Varangian. Existing recordings remain the baseline until replaced separately.
Direction cues may use multiple words. Current author direction (2026-10-02):
aim for at most three cues per recording, use a fourth only if truly needed,
and never exceed four. Choose compatible vocal delivery and emotion cues.
Movement responses should sound like troops following the player's move command:
"We go", "Onward, infantry!" or "Right away, sir!" Prefer movement acknowledgements
over instructions to take their own positions or general formation slogans.
Movement dialogue must fit moving across the game's terrain: do not assume roads
exist or say the soldier is taking a road. Long-move responses can acknowledge
distance, a march or a ride without implying road infrastructure.

**Selection/readiness (author, 2026-10-01):** a selection response plays when the
soldier is ready for a command. Keep the enthusiasm, but make the words acknowledge
the player, readiness or waiting for orders. Apply this to all eight troop units.
Unit flavor can come from equipment, role, accent or a brief devotional phrase
paired with readiness. Standalone loyalty slogans, boasts, prayers or movement
announcements do not serve as selection acknowledgements.

**Assigned lines (author review, 2026-10-01):** Hoplite dismissal is only
"Back home, then..." and recruitment is "Reporting for duty!", fitting ordinary
infantry. The separated "Are you sure?" dismissal is assigned to the Varangian
draft with disappointed, uncertain delivery and his established Norse accent.
"At your service, my lord!" is the author's Cataphract recruitment line.

**Cataphract revision (author, 2026-10-02):** avoid dialogue about his weapons;
horses and riding are suitable. S4 now means "Awaiting your orders!". His chosen
voice needs strong loudness prompting: use explicit high volume, projection,
booming chest voice and full-volume war cries in the performance cues. Replace
vague cues such as "rhythmic" and "respectful" with concrete vocal delivery.
Keep disappointment and uncertainty in dismissal despite its clear projection.

**Forms of address (author, 2026-10-02):** for the remaining Vanguard, Fire Siphoner,
Icon Bearer, Border Rider and Cataphract scripts, use **άρχοντά μου** ("my lord")
more often than **στρατηγέ** ("general") when addressing the player. Many replies
should omit a title entirely to avoid repetition. Keep the reviewed Sentinel
script and the completed Hoplite/Varangian set outside this wording pass.
The Icon Bearer's **Κύριε ελέησον** is a prayer to God, not a player-address title.

**War cry and prayer (2026-09-27).** "God is with us" (Μεθ' ημών ο Θεός) is the Roman army's battle cry in Maurice's *Strategikon*, tr. G. T. Dennis (1984; archive.org `maurice-strategikon-dennis-1984`). Book II, §18 "The Battle Cry Sometimes Used" (p. 33): it was customary to shout "Nobiscum" when beginning the charge; Maurice prefers that all first recite the "Kyrie eleison" (Lord have mercy) in camp, then each meros shouts the "Nobiscum Deus" (God is with us) three times as it marches out. Book VII, "The Day of Battle", §16 (p. 75): the Nobiscum is shouted while moving up to the line, not during the charge. The *Strategikon* gives the cry in Latin; Μεθ' ημών ο Θεός is the usual Greek form of the same words. In the current drafts it appears in Cataphract ATKW2 and Icon Bearer ATKS2; Icon Bearer Heal4 retains Κύριε ελέησον. These are retained project phrases, not a claim to reconstruct historical battlefield delivery.

This is a writing inventory, **not a runtime voice feature**. The game must route each future recording by an exact custom-unit identity. Replacing a native carrier's files would also change ordinary stock troops and is not acceptable. Filename families below are present in the installed English troop-audio folder; their association with a Byzantine unit follows the current PreviewCatalog carrier mapping. Individual native event semantics are often only inferred from names. The Hoplite's M5 long-move and ladder caveats have a separate native audit.

| Unit | Carrier | Installed troop WAVs | Review sheet |
| --- | --- | ---: | --- |
| Hoplite | Pikeman / Pike | 26 | [R2 loud/aggressive rewrite](../hoplite/audio/VOICE_SCRIPT_R2.md); October recordings installed in 27 slots, with four approved attack takes shared across the two attack tables |
| Vanguard | Bedouin Skirmisher / Bedouin | 23 | [R2 — proud, explosive elite infantry](VANGUARD.md) |
| Sentinel | Archer / Arch | 24 | [R2 — alert, vigorous armoured bowman](SENTINEL.md) |
| Varangian | Swordsman / Sword | 19 | [R2 — hearty, fierce imperial guardsman; Norse accent](VARANGIAN.md) |
| Fire Siphoner | Fire Thrower / Agrenadier | 18 | [R3 — short, bold fire operator](FIRE_SIPHONER.md) |
| Icon Bearer (the author's "Standard Bearer") | Bedouin healer / Healer | 23 | [R3 — short, proud, prodigious standard bearer](ICON_BEARER.md) |
| Border Rider | Horse Archer / Ahorse | 19 | [R2 — spirited frontier horseman](BORDER_RIDER.md) |
| Cataphract | Knight / Knight | 19 | [R4 — short, strongly projected imperial cavalry](CATAPHRACT.md) |

Each troop sheet includes **every installed filename in that carrier family** and one proposed recruitment line outside the native inventory. The proposed new filename replaces the carrier prefix with the Byzantine unit's name and retains the carrier suffix, including its capitalization. The native counts exclude recruitment. There are **no victory lines** in these drafts; the author explicitly removed the Hoplite victory bark and no troop carrier here provides an evident victory WAV.

Common event notation: S = selection response; M = movement response; ATK = attack response; Disband = dismissal; Moat = moat work. These are working labels, not a complete native routing proof. In particular, ATKS/ATKW and ATKA/ATKH/ATKM/ATKNT/ATK_EQP meanings must be checked against the game before designing specialized lines. All attack lines below deliberately work as general combat acknowledgements. M5 is proven to be the Hoplite's long-distance move slot; that pattern for other carriers remains to be verified. A wall order has no separately named voice family in these inventories. For the Hoplite's exact findings, see [voice trigger audit](../hoplite/audio/VOICE_TRIGGER_AUDIT.md).

Source inventory: the installed Stronghold Crusader Definitive Edition EnglishSpeech/Troops directory, cross-checked against the local managed SFXManager audio catalog. The actual speech table should be audited per carrier before recording or wiring, especially unusual Archer, Fire Thrower, Horse Archer and healer attack variants.

# Byzantine voice review sheets

These are **English-first drafts** for the author's line edits. Greek is now drafted for the seven troop units (Claude, 2026-09-26), in the Hoplite script's register: Modern Standard Greek with restrained Byzantine vocabulary. The author edits the English next, and the Greek is then adapted to those edits. Record only the Greek text; the [bracketed] cue before each Greek line is an ElevenLabs direction and is never spoken.

**Delivery (author, 2026-09-29):** every line is fairly loud and intense ("All voicelines should be fairly loud and intense"). Each [cue] says so, starting with "Loud" or "Shouted", and still fits its own line.

**Rerecording rules (author, 2026-10-01):** most disband responses should sound
disappointed and uncertain, such as "Are you sure? Back home, then...", rather than
an exuberant pledge. This emotional direction takes precedence over the general
loud/intense rule for those lines. Recruitment responses must be pithy and short:
"At your service", "Muster" or "Reporting for duty" are the requested examples.
Apply these rules to the Hoplite rewrite and subsequent unit rewrites, including
the Varangian. Existing recordings remain the baseline until replaced separately.
Direction cues need not be restricted to two words: the author has used four
and welcomes fuller performance context. Choose compatible delivery/emotion cues
for each line; four is an example, not a hard maximum.
Movement responses should sound like troops following the player's move command:
"We go", "Onward, infantry!" or "Right away, sir!" Prefer movement acknowledgements
over instructions to take their own positions or general formation slogans.

**Assigned lines (author review, 2026-10-01):** Hoplite dismissal is only
"Back home, then..." and recruitment is "Reporting for duty!", fitting ordinary
infantry. The separated "Are you sure?" dismissal is assigned to the Varangian
draft with disappointed, uncertain delivery and his established Norse accent.
"At your service, my lord!" is the author's Cataphract recruitment line.

**War cry and prayer (2026-09-27).** "God is with us" (Μεθ' ημών ο Θεός) is the Roman army's battle cry in Maurice's *Strategikon*, tr. G. T. Dennis (1984; archive.org `maurice-strategikon-dennis-1984`). Book II, §18 "The Battle Cry Sometimes Used" (p. 33): it was customary to shout "Nobiscum" when beginning the charge; Maurice prefers that all first recite the "Kyrie eleison" (Lord have mercy) in camp, then each meros shouts the "Nobiscum Deus" (God is with us) three times as it marches out. Book VII, "The Day of Battle", §16 (p. 75): the Nobiscum is shouted while moving up to the line, not during the charge. The *Strategikon* gives the cry in Latin; Μεθ' ημών ο Θεός is the usual Greek form of the same words. It is used in Cataphract m3 and Icon Bearer ATKS2, and Icon Bearer S4 is the Κύριε ελέησον.

This is a writing inventory, **not a runtime voice feature**. The game must route each future recording by an exact custom-unit identity. Replacing a native carrier's files would also change ordinary stock troops and is not acceptable. Filename families below are present in the installed English troop-audio folder; their association with a Byzantine unit follows the current PreviewCatalog carrier mapping. Individual native event semantics are often only inferred from names. The Hoplite's M5 long-move and ladder caveats have a separate native audit.

| Unit | Carrier | Installed troop WAVs | Review sheet |
| --- | --- | ---: | --- |
| Hoplite | Pikeman / Pike | 26 | [R2 loud/aggressive rewrite](../hoplite/audio/VOICE_SCRIPT_R2.md), pending author review; [original recorded script](../hoplite/audio/VOICE_SCRIPT_DRAFT.md) and 27 existing clips retained as the baseline |
| Vanguard | Bedouin Skirmisher / Bedouin | 23 | [Vanguard](VANGUARD.md) |
| Sentinel | Archer / Arch | 24 | [Sentinel](SENTINEL.md) |
| Varangian | Swordsman / Sword | 19 | [Varangian](VARANGIAN.md) |
| Fire Siphoner | Fire Thrower / Agrenadier | 18 | [Fire Siphoner](FIRE_SIPHONER.md) |
| Icon Bearer (the author's "Standard Bearer") | Bedouin healer / Healer | 23 | [Icon Bearer](ICON_BEARER.md) |
| Border Rider | Horse Archer / Ahorse | 19 | [Border Rider](BORDER_RIDER.md) |
| Cataphract | Knight / Knight | 19 | [Cataphract](CATAPHRACT.md) |
| Lord model | Lord | Not a Troops WAV family | [Lord dialogue scope](LORD.md) |

Each troop sheet includes **every installed filename in that carrier family** and one proposed recruitment line outside the native inventory. The proposed new filename replaces the carrier prefix with the Byzantine unit's name and retains the carrier suffix, including its capitalization. The native counts exclude recruitment. There are **no victory lines** in these drafts; the author explicitly removed the Hoplite victory bark and no troop carrier here provides an evident victory WAV.

Common event notation: S = selection response; M = movement response; ATK = attack response; Disband = dismissal; Moat = moat work. These are working labels, not a complete native routing proof. In particular, ATKS/ATKW and ATKA/ATKH/ATKM/ATKNT/ATK_EQP meanings must be checked against the game before designing specialized lines. All attack lines below deliberately work as general combat acknowledgements. M5 is proven to be the Hoplite's long-distance move slot; that pattern for other carriers remains to be verified. A wall order has no separately named voice family in these inventories. For the Hoplite's exact findings, see [voice trigger audit](../hoplite/audio/VOICE_TRIGGER_AUDIT.md).

Source inventory: the installed Stronghold Crusader Definitive Edition EnglishSpeech/Troops directory, cross-checked against the local managed SFXManager audio catalog. The actual speech table should be audited per carrier before recording or wiring, especially unusual Archer, Fire Thrower, Horse Archer and healer attack variants.

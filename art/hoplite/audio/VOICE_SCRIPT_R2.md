# Hoplite voice rewrite — R2

**Status: author-review draft, 2026-10-01.** Requested rewrite for rerecording
with Eleven v4: every line loud, exuberant or shouted; attack responses aggressive
and delivered as war cries. All spoken words are Greek. English meanings below
are review aids; filenames and bracketed performance cues are not spoken.
The existing recordings and `VOICE_SCRIPT_DRAFT.md` remain the preservation baseline.
No audio has been generated, replaced or installed by this script revision.

## Voice and recording direction

An energetic Roman infantryman: proud, forceful, clear and ready to fight.
Selection replies address the player as a soldier ready for a command; keep them
enthusiastic and attentive. Selections and movement acknowledgements project
across a formation. Movement
responses acknowledge the player's command and the soldier setting off. Attack orders become
full-throated battle cries. Work orders stay vigorous. Dismissal sounds disappointed
and uncertain, settling into resigned acceptance. Recruitment is a short,
crisp acknowledgement. Keep one consistent voice, without a comic accent or constant growl.

Use Modern Standard Greek with restrained Byzantine vocabulary, as in the existing
voice rules. Loyalty is to the **αυτοκρατορία** (Empire/the wider realm), rather
than a generic "City". **Βασιλέας** means the emperor.
The brief liturgical phrase **Μεθ’ ημών ο Θεός** follows the project's existing
war-cry convention; the script does not attempt reconstructed medieval pronunciation.

Copy only the **Recording prompt** cell into ElevenLabs, one line at a time.
Each begins with a loudness cue plus an emotional cue, except dismissal, whose
disappointed, hesitant delivery takes precedence over exuberance. Eleven v4 supports
bracketed natural-language directions and combined cues; these are performance
instructions, not extra dialogue. See the [official audio-tag guide](https://elevenlabs.io/blog/elevenlabs-audio-tags-list).
Delivery remains a listening check: a tag is a direction, not a guarantee that a
particular voice will shout well. Save each accepted take under its exact filename.

## Selection — six alternatives

| File | Recording prompt | English meaning |
| --- | --- | --- |
| `Hoplite_S1.wav` | [loud, confident, alert, commanding] Έτοιμος, στρατηγέ! | Ready, general! |
| `Hoplite_S2.wav` | [loud, eager, energetic, attentive] Δώστε διαταγή! | Give the order! |
| `Hoplite_S3.wav` | [loud, proud, brisk, enthusiastic] Ασπίδα και κοντάρι, έτοιμα! | Shield and spear, ready! |
| `Hoplite_S4.wav` | [loud, resolute, defiant, unwavering] Στη γραμμή, ακλόνητος! | In the line, unshakable! |
| `Hoplite_S5.wav` | [loud, eager, energetic, attentive] Περιμένω τις διαταγές σας! | Awaiting your orders! |
| `Hoplite_S6.wav` | [loud, spirited, responsive, confident] Σας ακούω, στρατηγέ! | I'm listening, general! |

## Movement — five responses

| File | Recording prompt | English meaning |
| --- | --- | --- |
| `Hoplite_M1.wav` | [loud, eager, brisk, energetic] Πάμε! | We go! |
| `Hoplite_M2.wav` | [loud, prompt, respectful, eager] Αμέσως, κύριε! | Right away, sir! |
| `Hoplite_M3.wav` | [shouting, spirited, rhythmic, enthusiastic] Εμπρός, πεζικό! | Onward, infantry! |
| `Hoplite_M4.wav` | [loud, confident, responsive, brisk] Κατευθυνόμαστε εκεί! | We're heading there! |
| `Hoplite_M5.wav` | [loud, determined, upbeat, undaunted] Όσο μακριά κι αν είναι, θα φτάσουμε! | However far it is, we'll get there! |

M1–M3 remain ordinary move alternatives. M4 stays a general movement acknowledgement.
M5 is specifically the audited long-distance response; no additional movement slot
is introduced.

## Attack — eight aggressive war cries

Keep both filename families. Their suffixes do not establish stronger/weaker
target semantics, so every line works as a general combat response.

| File | Recording prompt | English meaning |
| --- | --- | --- |
| `Hoplite_ATKS1.wav` | [shouting, aggressive, furious, commanding] Εξολοθρεύστε τους άθλιους! | Annihilate the wretches! |
| `Hoplite_ATKS2.wav` | [shouting, fierce, urgent, commanding] Σπάστε τις τάξεις τους! | Break their ranks! |
| `Hoplite_ATKS3.wav` | [shouting, fervent, defiant, rallying] Μεθ’ ημών ο Θεός! Χτυπήστε! | God is with us! Strike! |
| `Hoplite_ATKS4.wav` | [shouting, commanding, forceful, resolute] Ασπίδες μπροστά! Συντρίψτε τους! | Shields forward! Crush them! |
| `Hoplite_ATKW1.wav` | [shouting, aggressive, urgent, merciless] Πάνω τους! Χωρίς έλεος! | At them! No mercy! |
| `Hoplite_ATKW2.wav` | [shouting, fierce, explosive, forceful] Τρυπήστε τους! Ρίξτε τους κάτω! | Run them through! Bring them down! |
| `Hoplite_ATKW3.wav` | [shouting, furious, patriotic, rallying] Για την αυτοκρατορία! Τσακίστε τους! | For the Empire! Smash them! |
| `Hoplite_ATKW4.wav` | [shouting, defiant, menacing, vehement] Θάνατος στους εχθρούς μας! | Death to our enemies! |

## Dismissal — one response

| File | Recording prompt | English meaning |
| --- | --- | --- |
| `Hoplite_Disband1.wav` | [disappointed, hesitant, subdued, resigned] Πίσω στο σπίτι, λοιπόν... | Back home, then... |

## Ladders — three responses

| File | Recording prompt | English meaning |
| --- | --- | --- |
| `Hoplite_Ladder1.wav` | [shouting, urgent, commanding, energetic] Στις σκάλες! Εμπρός! | To the ladders! Forward! |
| `Hoplite_Ladder2.wav` | [shouting, defiant, confident, fierce] Τα τείχη θα γίνουν δικά μας! | The walls will be ours! |
| `Hoplite_Ladder3.wav` | [shouting, commanding, rallying, determined] Ψηλά, αδέλφια! Καταλάβετε τα τείχη! | Up, brothers! Take the walls! |

These remain the same three Hoplite recording names. The native Pikeman table
uses `Spear_Ladder`, not `Pike_Ladder`; rewriting the words does not establish that
a ladder order triggers playback. No new routing or equipment-stow claim is made.

## Moat work — three responses, suitable for digging or filling

| File | Recording prompt | English meaning |
| --- | --- | --- |
| `Hoplite_Moat1.wav` | [loud, energetic, brisk, commanding] Φτυάρια στα χέρια! Εμπρός! | Shovels in hand! Forward! |
| `Hoplite_Moat2.wav` | [shouting, exuberant, encouraging, hearty] Στη δουλειά, αδέλφια! | To work, brothers! |
| `Hoplite_Moat3.wav` | [loud, determined, respectful, brisk] Στην τάφρο! Όπως διατάξατε! | To the moat! As you ordered! |

## Recruitment — one custom response

| File | Recording prompt | English meaning |
| --- | --- | --- |
| `Hoplite_Recruit1.wav` | [loud, crisp, dutiful, eager] Παρουσιάζομαι για υπηρεσία! | Reporting for duty! |

## Preserved rules and review scope

- Exactly **27** existing recording names: S × 6, M × 5, ATKS × 4, ATKW × 4,
  Disband × 1, Ladder × 3, Moat × 3 and Recruit × 1.
- No victory bark, new wall slot, pain/death slot or standalone combat-grunt slot.
  The war cries are attack-order responses, not a new sound on every melee strike.
- Recruitment remains a custom exact-unit event outside the stock Pike inventory.
- Existing [voice rules](../../voices/README.md) and
  [native trigger audit](VOICE_TRIGGER_AUDIT.md) supply the register and event scope.
  The user's current direction replaces the original restrained/quiet delivery.
- This draft is not approved for recording yet. Author edits take precedence.
  Varangian rewriting follows separately; its Norse-accent and weapon-neutral
  rules remain recorded in `../../voices/VARANGIAN.md`.

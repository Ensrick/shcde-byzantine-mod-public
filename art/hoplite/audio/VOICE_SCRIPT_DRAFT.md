# Hoplite voice script — recording draft

**Status:** 2026-09-26 draft for the author's review. No audio has been generated or installed. These are original lines in **Modern Standard Greek** with restrained Byzantine flavour, not an attempted reconstruction of tenth-century spoken Greek. Read as one practical infantryman: grounded, disciplined, alert; a little breath and effort on work and attack orders, no theatrical growling. Record **only the Greek text**. The square-bracketed notes are ElevenLabs direction cues and must not be spoken.

The Hoplite uses the Pikeman carrier. The installed game's `Stronghold Crusader Definitive Edition_Data/StreamingAssets/EnglishSpeech/Troops/` contains **exactly 26 `Pike_*.wav` files** in seven families. Record the 26 corresponding `Hoplite_*.wav` files below; bind each only to the Hoplite's own unit identity, never by replacing the shared `Pike_*.wav` files. The installed file list is corroborated by the local managed catalog in `../../../../ranger-sprite-prototype/output/SFXManager-audio.cs:745-748`. The existing variant voice framework in `../../../../ranger-sprite-prototype/runtime/VariantVoiceTable.cs` shows how unit-specific speech can be routed by carrier prefix and variant key. This is an inventory and script, **not** a claim that a Hoplite-specific runtime hook exists yet.

## Event meanings and confidence

| Carrier family | Count | Intended event | Confidence / open detail |
| --- | ---: | --- | --- |
| `Pike_S` | 6 | Unit selected / awaiting orders | Strong inference from family name and existing native Archer selection audit; Pikeman-specific queue not yet traced. |
| `Pike_M` | 5 | Movement order acknowledgement; `M5` is the long-distance response | Native Pikeman table and move caller audited; `M4` has a separate fallback branch whose exact meaning is still provisional. |
| `Pike_ATKS` | 4 | Attack response, probably when ordered against a stronger target | **Provisional** interpretation of `S`; verify native category and target-strength rule. Lines are safe as general defensive attack responses. |
| `Pike_ATKW` | 4 | Attack response, probably when ordered against a weaker target | **Provisional** interpretation of `W`; verify native category and target-strength rule. Lines are safe as general assertive attack responses. |
| `Pike_Disband` | 1 | Dismiss/disband | Strong inference from filename; exact in-game trigger not audited. |
| `Pike_Ladder` | 3 | Future Hoplite ladder order | Files exist, but the native Pikeman speech table points its ladder rows to `Spear_Ladder`, and the Pikeman has no ladder-climb animation state. Keep these as proposed custom Hoplite lines. |
| `Pike_Moat` | 3 | Moat-work order | Strong inference; use neutral wording because the same animation block plays forward for digging and backward for filling. Exact speech trigger not audited. |

Selection lines and most attack lines within a family are **alternate takes**, not distinct, known commands. Movement is an exception: `M5` is chosen for long-distance orders. The actor should leave roughly 100–200 ms of clean lead and tail, keep each line short enough for a game bark, and pronounce **Πόλη** as a proper name for Constantinople.

## Installed carrier filenames — 26 WAVs

The three `Pike_Ladder` filenames below are useful recordings for a future Hoplite ladder feature, but the native Pikeman speech table does **not** route to them. The other 23 names appear in native speech categories, although their individual order paths are not all audited. Hoplite-only playback still needs an exact-identity audio hook.

| Existing carrier slot | New recording | Greek line with direction | English meaning |
| --- | --- | --- | --- |
| `Pike_S1.wav` | `Hoplite_S1.wav` | [Calm, ready; clipped.] Έτοιμος, στρατηγέ. | Ready, general. |
| `Pike_S2.wav` | `Hoplite_S2.wav` | [Steady, matter of fact.] Περιμένω διαταγές. | Awaiting orders. |
| `Pike_S3.wav` | `Hoplite_S3.wav` | [Confident, low voice.] Η ασπίδα μου είναι στη θέση της. | My shield is in place. |
| `Pike_S4.wav` | `Hoplite_S4.wav` | [Small lift of pride.] Το κοντάρι μου είναι έτοιμο. | My spear is ready. |
| `Pike_S5.wav` | `Hoplite_S5.wav` | [Firm, reassuring.] Στέκομαι στη γραμμή. | I stand in the line. |
| `Pike_S6.wav` | `Hoplite_S6.wav` | [Quiet conviction, no shout.] Για τον βασιλέα και την Πόλη. | For the emperor and the City. |
| `Pike_M1.wav` | `Hoplite_M1.wav` | [Prompt acknowledgement.] Προχωρούμε. | We advance. |
| `Pike_M2.wav` | `Hoplite_M2.wav` | [Short and brisk.] Στη θέση μας. | To our position. |
| `Pike_M3.wav` | `Hoplite_M3.wav` | [Even pace.] Με σταθερό βήμα. | At a steady pace. |
| `Pike_M4.wav` | `Hoplite_M4.wav` | [Resolute.] Κρατούμε τη γραμμή. | We hold the line. |
| `Pike_M5.wav` | `Hoplite_M5.wav` | [Noting the distance, unshaken; brisk marching order.] Μακρύς ο δρόμος, μα προχωρούμε! | The road is long, but we advance! |
| `Pike_ATKS1.wav` | `Hoplite_ATKS1.wav` | [Urgent but controlled command to comrades.] Κλείστε τις τάξεις! | Close ranks! |
| `Pike_ATKS2.wav` | `Hoplite_ATKS2.wav` | [Firm, protective.] Ασπίδες μπροστά! | Shields forward! |
| `Pike_ATKS3.wav` | `Hoplite_ATKS3.wav` | [Determined; stress the last word.] Κρατήστε τη γραμμή! | Hold the line! |
| `Pike_ATKS4.wav` | `Hoplite_ATKS4.wav` | [Defiant, one breath.] Δεν υποχωρούμε! | We do not retreat! |
| `Pike_ATKW1.wav` | `Hoplite_ATKW1.wav` | [Attack order; sharp onset.] Τώρα, εμπρός! | Now, forward! |
| `Pike_ATKW2.wav` | `Hoplite_ATKW2.wav` | [Forceful, directed at comrades.] Σπρώξτε τους πίσω! | Drive them back! |
| `Pike_ATKW3.wav` | `Hoplite_ATKW3.wav` | [Quick coordinated command.] Τα κοντάρια μπροστά! | Spears forward! |
| `Pike_ATKW4.wav` | `Hoplite_ATKW4.wav` | [Seeing an opening; excited, controlled.] Η γραμμή τους σπάει! | Their line is breaking! |
| `Pike_Disband1.wav` | `Hoplite_Disband1.wav` | [Disappointed but obedient; no melodrama.] Αποχωρώ, όπως διατάξατε. | I depart, as ordered. |
| `Pike_Ladder1.wav` | `Hoplite_Ladder1.wav` | [Brief call to the squad.] Στις σκάλες! | To the ladders! |
| `Pike_Ladder2.wav` | `Hoplite_Ladder2.wav` | [Breath of physical effort.] Ανεβαίνουμε στα τείχη! | We're climbing onto the walls! |
| `Pike_Ladder3.wav` | `Hoplite_Ladder3.wav` | [Quick equipment check, determined.] Η ασπίδα στην πλάτη. | Shield on my back. |
| `Pike_Moat1.wav` | `Hoplite_Moat1.wav` | [Practical, accepting the task.] Πιάνω το φτυάρι. | I'll take up the shovel. |
| `Pike_Moat2.wav` | `Hoplite_Moat2.wav` | [To the work party; energetic.] Πιάνουμε δουλειά! | Let's get to work! |
| `Pike_Moat3.wav` | `Hoplite_Moat3.wav` | [Respectful, with slight effort.] Στην τάφρο, όπως διατάξατε. | To the moat, as ordered. |

## Additional lines if the Hoplite gets dedicated triggers

These are **proposed additions**, not replacements for an installed `Pike_*.wav` slot. The base inventory has no recruit, victory, pain, death, or ordinary attack grunt WAV under `Pike_`. Those events should not be invented as native slot mappings. The sibling prototype has an example of a custom recruitment bark for another unit in `../../../../ranger-sprite-prototype/runtime/RangerAudioRuntime.cs`, but the Hoplite has no such binding yet.

| Proposed file | Trigger to implement and verify | Greek line with direction | English meaning |
| --- | --- | --- | --- |
| `Hoplite_Recruit1.wav` | Only when this exact Hoplite is recruited, once; optional. | [Confident, crisp; just recruited.] Έτοιμος για μάχη! | Ready for battle! |
| `Hoplite_Victory1.wav` | Only when the new Hoplite victory button actually starts his cheer, once; optional. | [Release of tension into a brief cheer.] Η γραμμή άντεξε! Νικήσαμε! | The line held! We won! |

These should use the game's speech channel and respect mute, pause, and existing acknowledgements. A repeated animation preview click should not stack voices. If victory is only an animation preview, it may be better to omit the bark entirely until the author hears it in context.

## Items to verify with the author or a silent native queue audit

1. Do `ATKS` and `ATKW` actually distinguish a stronger and weaker target for the Pikeman, and what is the exact comparison? The spelling alone does not prove the condition. The script works as two general attack groups if the distinction differs.
2. The native Pikeman table references `Spear_Ladder1–3.wav`, not `Pike_Ladder1–3.wav`; whether any ladder speech event is queued for this carrier needs a silent native order audit. A Hoplite ladder behavior will need its own animation and exact-identity speech trigger.
3. Are `Pike_Moat1–3.wav` used for both dig and fill orders? The wording above deliberately fits either.
4. Recruitment and victory are proposed custom barks, outside the native Pikeman speech table; implement and verify their exact Hoplite-only triggers before expecting them in-game.
5. A native Pike-specific selection/order audit should log the queued filenames and speech categories for an exact Hoplite and ordinary Pikeman in a mixed selection before implementation, so ordinary Pikemen retain their original voices.

## Research notes

The voice is intentionally intelligible to a modern Greek listener. The historical touches are sparse: Byzantine military treatises are Greek-language works; the tenth-century *Sylloge Tacticorum* discusses organized formations and equipment ([Oxford Handbook of Byzantine Studies](https://academic.oup.com/edited-volume/29470/chapter-abstract/247165663), [Royal Holloway edition description](https://pure.royalholloway.ac.uk/en/publications/a-tenth-century-byzantine-military-manual-the-sylloge-tacticorum/)). **Βασιλέας** evokes the Byzantine emperor's title *basileus* ([Wiley reference](https://onlinelibrary.wiley.com/doi/abs/10.1002/9781444338386.wbeah03022.pub2)); **η Πόλη** evokes Constantinople as “the City” ([Princeton/Oxford chapter](https://doi.org/10.23943/princeton/9780691153018.003.0007)). These sources support the setting vocabulary, **not** the claim that any line above is a period quotation. Every line is newly written for this game.

# Cataphract — voice rewrite R4

**Author supplied recordings, 2026-10-02.** Short-line pass: aim for three or four
spoken Greek words per recording. Bracketed performance cues do not count.
All spoken dialogue is Greek; English meanings are review aids. Copy only the
**Greek recording prompt** cell, one line per recording. Bracketed English cues
are nonspoken performance directions. This script creates no audio and installs
no runtime changes. Earlier scripts/takes remain available through Git history
and the existing audio baseline; historical recorded takes may no longer match.

Carrier: Knight; 19 native recording names plus recruitment. A heavily armoured imperial horseman. Cavalry cannot dig moats. The native Moat filenames are retained only for refusal responses; their playback remains unverified.

## Voice and delivery

A proud imperial heavy horseman with a resonant, commanding voice. Recruitment is courteous and crisp; selections show disciplined confidence, movement replies have eager momentum, and attacks erupt into powerful cavalry cries. Keep 'At your service, my lord!' exactly in meaning.

Project command replies at high volume, with a powerful chest voice and clear,
emphatic articulation. Attack replies are full-volume shouted war cries, with
an explosive onset and a sustained roar through the phrase. Dismissal keeps
strong projection but sounds disappointed and questioning. Dialogue may refer
to horses and riding; avoid references to his weapons.
Use at most three direction cues where possible; a fourth is allowed only when
needed. Never exceed four cues in a recording prompt.

Selection replies address the player as a soldier ready for a command. Keep them
loud, enthusiastic and attentive, with each unit's own personality.

Use Modern Standard Greek with restrained Byzantine vocabulary. Movement lines
acknowledge the player's move command. Attack lines are loud, aggressive order
responses, not sounds for every melee hit. Dismissal sounds disappointed or
uncertain; that direction takes precedence over exuberance. Recruitment is pithy.
The [shared voice rules](README.md) apply; richer bracketed direction is allowed.

## Complete recording inventory

| Proposed WAV | Carrier WAV | Event / confidence | English meaning | Greek recording prompt |
| --- | --- | --- | --- | --- |
| Cataphract_s1.wav | Knight_s1.wav | Selection; inferred | Horse and rider, ready! | [very loud, booming projection, powerful chest voice] Ίππος και ιππέας, έτοιμοι! |
| Cataphract_s2.wav | Knight_s2.wav | Selection; inferred | Command me, my lord! | [very loud, forcefully projected, crisp enunciation] Διατάξτε με, άρχοντά μου! |
| Cataphract_s3.wav | Knight_s3.wav | Selection; inferred | Ready for any battle! | [very loud, booming, powerful chest voice] Έτοιμος για κάθε μάχη! |
| Cataphract_s4.wav | Knight_s4.wav | Selection; inferred | Awaiting your orders! | [very loud, firmly projected, emphatic] Περιμένω τις διαταγές σας! |
| Cataphract_s5.wav | Knight_s5.wav | Selection; inferred | At your signal, lord! | [very loud, forceful projection, crisp enunciation] Στο σύνθημά σας, άρχοντα! |
| Cataphract_s6.wav | Knight_s6.wav | Selection; inferred | Your horsemen stand ready! | [very loud, booming, emphatic] Οι ιππείς σας, έτοιμοι! |
| Cataphract_m1.wav | Knight_m1.wav | Move; inferred | As you wish, lord! | [very loud, strongly projected, clipped delivery] Όπως επιθυμείτε, άρχοντά μου! |
| Cataphract_m2.wav | Knight_m2.wav | Move; inferred | At once! Riding off! | [loud shout, forceful projection, explosive onset] Αμέσως! Φεύγω καλπάζοντας! |
| Cataphract_m3.wav | Knight_m3.wav | Move; inferred | Horsemen, we ride onward! | [shouted at full volume, booming, explosive] Ιππείς, καλπάζουμε εμπρός! |
| Cataphract_m4.wav | Knight_m4.wav | Move branch; exact meaning unverified | Heading straight there! | [very loud, strongly projected, clipped delivery] Πηγαίνω κατευθείαν εκεί! |
| Cataphract_m5.wav | Knight_m5.wav | Likely long move; verify | Far? I'll ride there! | [very loud, booming projection, powerful chest voice] Μακριά; Καλπάζω ως εκεί! |
| Cataphract_ATKW1.wav | Knight_ATKW1.wav | Attack variant; meaning unverified | Trample them without mercy! | [shouted at full volume, roaring war cry, fierce] Ποδοπατήστε τους χωρίς έλεος! |
| Cataphract_ATKW2.wav | Knight_ATKW2.wav | Attack variant; meaning unverified | God is with us! | [shouted at full volume, booming battle cry, forceful projection] Μεθ’ ημών ο Θεός! |
| Cataphract_ATKW3.wav | Knight_ATKW3.wav | Attack variant; meaning unverified | For the emperor! Charge! | [shouted at full volume, roaring cavalry cry, aggressive] Για τον βασιλέα! Έφοδος! |
| Cataphract_ATKW4.wav | Knight_ATKW4.wav | Attack variant; meaning unverified | I'll trample them all! | [shouted at full volume, roaring, ferocious] Θα τους ποδοπατήσω όλους! |
| Cataphract_Disband1.wav | Knight_Disband1.wav | Dismissal; inferred | You dismiss me, lord? | [loud and projected, disappointed, uncertain questioning tone] Με απολύετε, άρχοντά μου; |
| Cataphract_Moat1.wav | Knight_Moat1.wav | Moat refusal; carrier playback unverified | I'm a horseman; I don't dig! | [very loud, forcefully projected, emphatic] Ιππέας είμαι, δεν σκάβω! |
| Cataphract_Moat2.wav | Knight_Moat2.wav | Moat refusal; carrier playback unverified | That's work for infantry! | [very loud, strong projection, incredulous] Αυτή είναι δουλειά πεζών! |
| Cataphract_Moat3.wav | Knight_Moat3.wav | Moat refusal; carrier playback unverified | I don't dig, lord! | [very loud, forcefully projected, firm] Δεν σκάβω, άρχοντά μου! |
| Cataphract_Recruit1.wav | No native recruit WAV | Proposed exact-unit recruitment callback | At your service, my lord! | [very loud, booming projection, crisp enunciation] Σας υπηρετώ, άρχοντά μου! |

## Recording scope

20 prompts: every installed Knight troop filename, plus one custom
recruitment response. Native suffix capitalization is preserved. M5 uses long-distance
wording, but its exact long-move trigger remains unverified for this carrier;
M4 is a general movement acknowledgement. No victory, pain, death or extra wall
bark is added. Native carrier events and future exact-unit routing are separate
from script review; custom recordings must leave stock troops' speech intact.

The moat prompts are refusals retained for inventory completeness. Cavalry
cannot dig moats; a native Moat filename does not establish that ability.
Playback of these refusal slots remains unverified.

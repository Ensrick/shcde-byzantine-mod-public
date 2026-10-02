# Cataphract — voice rewrite R3

**Author-review draft, 2026-10-02.** Short-line pass: aim for three or four
spoken Greek words per recording. Bracketed performance cues do not count.
All spoken dialogue is Greek; English meanings are review aids. Copy only the
**Greek recording prompt** cell, one line per recording. Bracketed English cues
are nonspoken performance directions. This script creates no audio and installs
no runtime changes. Earlier scripts/takes remain available through Git history
and the existing audio baseline; historical recorded takes may no longer match.

Carrier: Knight; 19 native recording names plus recruitment. A heavily armoured horseman with a mace. Moat responses retain the carrier's existing inventory, but mounted playback remains unverified.

## Voice and delivery

A proud imperial heavy horseman with a resonant, commanding voice. Recruitment is courteous and crisp; selections show disciplined confidence, movement replies have eager momentum, and attacks erupt into powerful cavalry cries. Keep 'At your service, my lord!' exactly in meaning.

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
| Cataphract_s1.wav | Knight_s1.wav | Selection; inferred | Horse and rider, ready! | [loud, proud, resonant, confident] Ίππος και ιππέας, έτοιμοι! |
| Cataphract_s2.wav | Knight_s2.wav | Selection; inferred | Command me, my lord! | [loud, eager, attentive, respectful] Διατάξτε με, άρχοντά μου! |
| Cataphract_s3.wav | Knight_s3.wav | Selection; inferred | Ready for any battle! | [loud, confident, forceful, spirited] Έτοιμος για κάθε μάχη! |
| Cataphract_s4.wav | Knight_s4.wav | Selection; inferred | My mace stands ready! | [loud, eager, proud, confident] Η κορύνη μου, έτοιμη! |
| Cataphract_s5.wav | Knight_s5.wav | Selection; inferred | At your signal, lord! | [loud, attentive, eager, courteous] Στο σύνθημά σας, άρχοντα! |
| Cataphract_s6.wav | Knight_s6.wav | Selection; inferred | Your horsemen stand ready! | [loud, proud, attentive, spirited] Οι ιππείς σας, έτοιμοι! |
| Cataphract_m1.wav | Knight_m1.wav | Move; inferred | As you wish, lord! | [loud, courteous, brisk, confident] Όπως επιθυμείτε, άρχοντά μου! |
| Cataphract_m2.wav | Knight_m2.wav | Move; inferred | At once! Riding off! | [loud, prompt, energetic, eager] Αμέσως! Φεύγω καλπάζοντας! |
| Cataphract_m3.wav | Knight_m3.wav | Move; inferred | Horsemen, we ride onward! | [shouting, commanding, rhythmic, spirited] Ιππείς, καλπάζουμε εμπρός! |
| Cataphract_m4.wav | Knight_m4.wav | Move branch; exact meaning unverified | Heading straight there! | [loud, brisk, responsive, respectful] Πηγαίνω κατευθείαν εκεί! |
| Cataphract_m5.wav | Knight_m5.wav | Likely long move; verify | Far? I'll ride there! | [loud, hearty, confident, undaunted] Μακριά; Καλπάζω ως εκεί! |
| Cataphract_ATKW1.wav | Knight_ATKW1.wav | Attack variant; meaning unverified | Trample them without mercy! | [shouting, commanding, explosive, fierce] Ποδοπατήστε τους χωρίς έλεος! |
| Cataphract_ATKW2.wav | Knight_ATKW2.wav | Attack variant; meaning unverified | God is with us! | [shouting, fervent, forceful, rallying] Μεθ’ ημών ο Θεός! |
| Cataphract_ATKW3.wav | Knight_ATKW3.wav | Attack variant; meaning unverified | For the emperor! Charge! | [shouting, aggressive, proud, vehement] Για τον βασιλέα! Έφοδος! |
| Cataphract_ATKW4.wav | Knight_ATKW4.wav | Attack variant; meaning unverified | I'll trample them all! | [shouting, ferocious, menacing, forceful] Θα τους ποδοπατήσω όλους! |
| Cataphract_Disband1.wav | Knight_Disband1.wav | Dismissal; inferred | You dismiss me, lord? | [disappointed, uncertain, questioning, respectful] Με απολύετε, άρχοντά μου; |
| Cataphract_Moat1.wav | Knight_Moat1.wav | Moat work; inferred, carrier event unverified | I'll help as ordered! | [loud, dutiful, hearty, resolute] Θα βοηθήσω όπως διατάξατε! |
| Cataphract_Moat2.wav | Knight_Moat2.wav | Moat work; inferred, carrier event unverified | A shovel... for me? | [loud, incredulous, proud, reluctant] Φτυάρι... για μένα, άρχοντα; |
| Cataphract_Moat3.wav | Knight_Moat3.wav | Moat work; inferred, carrier event unverified | Very well! Let's finish! | [loud, grudging, vigorous, determined] Ας είναι! Να τελειώνουμε! |
| Cataphract_Recruit1.wav | No native recruit WAV | Proposed exact-unit recruitment callback | At your service, my lord! | [loud, proud, courteous, confident] Σας υπηρετώ, άρχοντά μου! |

## Recording scope

20 prompts: every installed Knight troop filename, plus one custom
recruitment response. Native suffix capitalization is preserved. M5 uses long-distance
wording, but its exact long-move trigger remains unverified for this carrier;
M4 is a general movement acknowledgement. No victory, pain, death or extra wall
bark is added. Native carrier events and future exact-unit routing are separate
from script review; custom recordings must leave stock troops' speech intact.

The moat prompts are retained for inventory completeness. Confirm that the
mounted carrier can queue them before spending recording credits on those slots.

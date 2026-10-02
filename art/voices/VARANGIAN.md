# Varangian — voice rewrite R2

**Author-review draft, 2026-10-01.** Full energy/flavor pass for the troop rerecording.
All spoken dialogue is Greek; English meanings are review aids. Copy only the
**Greek recording prompt** cell, one line per recording. Bracketed English cues
are nonspoken performance directions. This script creates no audio and installs
no runtime changes. Earlier scripts/takes remain available through Git history
and the existing audio baseline; historical recorded takes may no longer match.

Carrier: Swordsman; 19 native recording names plus recruitment. He cannot dig or fill moats, so all three moat responses remain refusals. Recruitment stays a short guard acknowledgement.

Varangians fight on foot and do not ride horses. Keep combat dialogue appropriate
to infantry using either an axe or a sword; avoid cavalry or trampling imagery.

## Voice and delivery

A seasoned imperial guardsman with a strong, consistent Norse accent in every Greek line. Project with chesty confidence and a brisk, dependable manner; attack orders become fierce, full-throated war cries. Keep the accent serious, without comic imitation. All three axe/sword loadouts share this voice set, so the words stay weapon-neutral.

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
| Varangian_s1.wav | Sword_s1.wav | Selection; inferred | The guard is ready! | [Norse accent; loud, confident, hearty, resolute] Η φρουρά είναι έτοιμη! |
| Varangian_s2.wav | Sword_s2.wav | Selection; inferred | Your orders, general? | [Norse accent; loud, eager, attentive, respectful] Οι διαταγές σας, στρατηγέ; |
| Varangian_s3.wav | Sword_s3.wav | Selection; inferred | The guard awaits your orders! | [Norse accent; loud, proud, alert, resolute] Η φρουρά περιμένει τις διαταγές σας! |
| Varangian_s4.wav | Sword_s4.wav | Selection; inferred | Give the order, general! | [Norse accent; loud, brisk, attentive, eager] Διατάξτε, στρατηγέ! |
| Varangian_s5.wav | Sword_s5.wav | Selection; inferred | Give the word! I'll see it done! | [Norse accent; loud, confident, eager, dutiful] Δώστε το σύνθημα! Θα φροντίσω να γίνει! |
| Varangian_s6.wav | Sword_s6.wav | Selection; inferred | Faithful to my oath, at your command! | [Norse accent; loud, solemn, proud, attentive] Πιστός στον όρκο μου, στις διαταγές σας! |
| Varangian_m1.wav | Sword_m1.wav | Move; inferred | We march! | [Norse accent; loud, rhythmic, vigorous, disciplined] Βαδίζουμε! |
| Varangian_m2.wav | Sword_m2.wav | Move; inferred | Straight there, general! | [Norse accent; loud, brisk, confident, responsive] Κατευθείαν εκεί, στρατηγέ! |
| Varangian_m3.wav | Sword_m3.wav | Move; inferred | Moving, general! | [Norse accent; loud, hearty, energetic, eager] Προχωρούμε, στρατηγέ! |
| Varangian_m4.wav | Sword_m4.wav | Move branch; exact meaning unverified | As ordered! I'm on my way! | [Norse accent; loud, prompt, dutiful, resolute] Όπως διατάξατε! Ξεκινάω! |
| Varangian_m5.wav | Sword_m5.wav | Likely long move; verify | Far away? We've seen worse! | [Norse accent; loud, hearty, confident, undaunted] Μακριά; Έχουμε δει και χειρότερα! |
| Varangian_ATKW1.wav | Sword_ATKW1.wav | Attack variant; meaning unverified | At them! Break their bones! | [Norse accent; shouting, aggressive, explosive, ferocious] Πάνω τους! Σπάστε τους τα κόκαλα! |
| Varangian_ATKW2.wav | Sword_ATKW2.wav | Attack variant; meaning unverified | Crush the wretches! | [Norse accent; shouting, furious, forceful, merciless] Συντρίψτε τους άθλιους! |
| Varangian_ATKW3.wav | Sword_ATKW3.wav | Attack variant; meaning unverified | For the emperor! No mercy! | [Norse accent; shouting, fervent, fierce, rallying] Για τον βασιλέα! Χωρίς έλεος! |
| Varangian_ATKW4.wav | Sword_ATKW4.wav | Attack variant; meaning unverified | Break their line! Bring them down! | [Norse accent; shouting, commanding, vehement, aggressive] Σπάστε τη γραμμή τους! Ρίξτε τους κάτω! |
| Varangian_Disband1.wav | Sword_Disband1.wav | Dismissal; inferred | Are you sure? | [Norse accent; disappointed, uncertain, questioning, respectful] Είστε σίγουρος; |
| Varangian_Moat1.wav | Sword_Moat1.wav | Moat order; he refuses (cannot dig, author 2026-09-26) | I haven't got a spade! | [Norse accent; loud, gruff, incredulous, blunt] Δεν έχω φτυάρι! |
| Varangian_Moat2.wav | Sword_Moat2.wav | Moat order; he refuses (cannot dig, author 2026-09-26) | Dig? With what? | [Norse accent; loud, incredulous, gruff, questioning] Να σκάψω; Με τι; |
| Varangian_Moat3.wav | Sword_Moat3.wav | Moat order; he refuses (cannot dig, author 2026-09-26) | I'm not thirsty! | [Norse accent; loud, dry, gruff, deadpan] Δεν διψάω! |
| Varangian_Recruit1.wav | No native recruit WAV | Proposed exact-unit recruitment callback | The guard reports! | [Norse accent; loud, proud, crisp, resolute] Η φρουρά παρουσιάζεται! |

## Recording scope

20 prompts: every installed Sword troop filename, plus one custom
recruitment response. Native suffix capitalization is preserved. M5 uses long-distance
wording, but its exact long-move trigger remains unverified for this carrier;
M4 is a general movement acknowledgement. No victory, pain, death or extra wall
bark is added. Native carrier events and future exact-unit routing are separate
from script review; custom recordings must leave stock troops' speech intact.

Keep the established Norse accent on work refusals and dismissal as well as
battle cries; the softer disband direction does not remove the accent.

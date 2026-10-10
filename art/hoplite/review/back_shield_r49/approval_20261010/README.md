# Equipped Hoplite approved; current installation audit

On 2026-10-10 the author approved the R49 close preview: "It's good, did we
ever wire things up proper in-game". This settles the Hoplite's equipped
back-shield appearance and preserves the already approved R47 digging motion.
The exact scene and review commit are pinned in AUTHOR_APPROVAL.json. R49's
original manifest retains the verdict that existed when that preview was made;
this newer receipt supersedes its pending Hoplite appearance verdict.

Read-only inspection of the actual game confirms its private 120-frame dig
atlas still declares Hoplite_B4_Dig_Phases. Its colour page, mask and frame
table hashes match its installed manifest. The newer approved motion has not
been exported or installed. Existing code routes the Hoplite's native dig/fill
slots, but that does not prove the new motion's game timing or reverse fill.
Those need the new sprite package and the author's in-game check. No game or
runtime files were written, and no receiver-unit work was performed.

# F-03: Fire Siphoner attack sound spam

Opened 2026-10-07 after the author's in-game rejection. **Open / deferred.
All custom Fire Siphoner attack sounds withdrawn. No replacement fix authorized.**
The author requests documentation and removal, not a new throttle or sound design.

## Failure and evidence

Runtime 0.1.46 added native macebasic group 185 after every exact Siphoner melee
damage callback that reduced the victim's HP, including kills. The producer
remained present in the installed 0.1.48. The author reports a cacophony because
it plays at every rapid damage interval. The inspected session log ends with
`Fire Siphoner mace accents: hits=1340, kills=4.` Those are added sound requests,
not 1,344 distinct visible weapon strikes. No wall-clock rate is inferred from
that counter because this log excerpt does not establish an elapsed interval.

This repeats the failure already documented in `runtime/combat-audio/README.md`:
the retired per-damage producer saturated the 20-channel sound mix and displaced
native cues. Its replacement 0.2.0 swaps the game's own sound requests without
adding requests. Embedding the new producer in ByzantineUnits bypassed that
established policy. Exact identity, genuine HP loss and native sound-file checks
proved neither strike association nor acceptable playback frequency. The source
checks rewarded the erroneous per-damage design instead of rejecting it.

The native general unit update calls `FUN_180195170` separately from the unit's
animation updater. With a valid enemy in contact, that routine calls
`FUN_180199110` to deduct melee damage repeatedly; no displayed weapon-contact
frame is required. The Fire Thrower's phase-four call to `FUN_180196D30` was
misidentified as damage: its body selects and queues hurt vocals and does not
deduct HP. The prior claim that faster bash animation increases melee DPS is
retracted. The retained two-update cadence is a visual change only.

Native reference: the pinned FBCB9319 decompile under the Ranger prototype's
`vendor/runtime-research/Serpens66/_inspect/CrusaderDE-Native-Baseline/`:
general caller around line 218766, contact damage around line 229897,
hurt-audio function around line 230618, damage routine around line 232218.

## Required removal

Remove the complete producer from `FireSiphonerMelee`: melee damage subscription,
pre/post contact stack, sound delegate/native manager binding, group-185 playback,
hit/kill counters and diagnostics. Retain only the already-requested exact-unit
visual phase timing. Do not add a cooldown, probability, kill-only cue, replacement
clip or alternative combat-audio implementation. Preserve native sounds, Greek
voices, other units/audio plugins, flame damage/range/resistance, current art and
the Sentinel changes installed by the other chat.

0.1.49 is the scoped removal release. Its install receipt determines whether it
is actually deployed. Offline verification must show the compiled Siphoner class
has no damage-event subscription, playback API or native sound binding, and that
every unrelated compiled method/type and installed asset remains unchanged.
No game launch is part of this work; next-session listening remains author QA.

**Installed 2026-10-07 at 17:18 America/Chicago**, source `496e1e5e`, with 404
offline checks and zero warnings. Compiled inspection confirms the sound producer
is absent and preserves 801 unrelated compiled methods / 167 type layouts.
All unrelated installed assets and other plugins/configs were verified unchanged.
See [removal receipt](release-receipts/fire-siphoner-0.1.49/install.json) and
[compiled audit](release-receipts/fire-siphoner-0.1.49/compiled-scope.json).
No new sound implementation or live game test occurred; the issue stays deferred.

## Process correction and future reopening

The repository entry-point `AGENTS.md` now makes both this issue and the existing
combat-audio guide prerequisites, even when sound code lives inside a unit plugin.
Do not infer audible strikes from simulation damage callbacks. Inspect the callee
and trace its actual effect; an animation-linked sound call is not a damage call.
Keep animation cadence, damage cadence, audio cadence and direct evidence distinct.
An offline preservation check proves scope, not sound quality or acceptable rate.

If the author later reopens this issue, future proposals must account for existing
native triggers and sound-channel capacity, preserve one owner per audible cue,
and report request counts for duels and crowds before live acceptance. These are
requirements for a later proposal, not work being implemented in this removal.

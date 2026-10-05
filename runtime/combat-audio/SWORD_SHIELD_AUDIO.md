# Sword and axe against shield contacts — 2026-10-04

Version 0.1.4 is installed from 3d531c6d and extends the sword rule to axes.
Receipt/DLL hashes verified; rollback: `backups/20261004-203036-503/`.
Live event activation, audible balance and acceptance remain pending. The seven
author-supplied Downloads WAVs are documented by `out/ShieldHits.json` with source
hashes, crops, gains and packed PCM hashes. The builder preserves the originals,
isolates one strike per clip, converts to 48 kHz mono PCM16, matches active RMS
without exceeding -4 dBFS and applies edge fades. Durations are 0.190–0.420 seconds.
Source/derived audio stays local; redistribution rights were not recorded.

The Script Extender melee Pre/Post event observes real HP loss, with original
function skipping, alive attacker, actual melee state/target, live global IDs,
fatal damage and duplicate swing guards. Only a sword or axe attacker and shielded
defender qualify. The default private 50% chance adds a short contact while native
blade cues continue. This is additional material feedback, not a block mechanic
or a replacement of native kill sounds. `SwordShieldHitPercent = 0` disables it.

Exact tagged gear overrides carrier defaults. Vanguard and sword/shield Varangian
are sword attackers. Both axe Varangian loadouts and the Sentinel's beaked axe
also trigger contacts. Hoplite's spear, Border Rider's spear and Cataphract's
mace/lance are excluded. Shielded mod units
remain shield targets, including the axe Varangians' carried/worn shields. Current
installed Border Rider art is shield-free; future equipment changes require this
table to be updated. Native sword carriers are Swordsman, Lord, Assassin, Horse
Archer, Arabian Swordsman, Eunuch and Skirmisher; native shield targets are Maceman,
Swordsman, Knight, Arabian Swordsman, Skirmisher and Demolisher while its shield
health remains positive. A native Lord's shield is not assumed across appearances.

The optional units/preview owners are read through their existing live-identity
methods; those plugins are not rebuilt. Owner signature or lookup failures disable
custom contacts safely. Missing/unready ambiguous owners fail closed. Save/load
and reused native IDs are rechecked by the owners and the event's live global IDs.

Unity-main-thread playback uses the existing 20-channel SFX manager at volume .38
with target-position pan. It skips muted, full-channel, offscreen or stale/dead
targets and limits the pending queue to 96 contacts, eight dispatched per frame.
A global seven-clip shuffle uses every clip per bag and prevents adjacent repeats.
This does not promise a cue for every hit in a crowded or offscreen fight.
Multiplayer and batch mode bypass the route. Native RNG, damage and attack timing
are untouched. The final audio observer records custom dispatches separately.

Offline checks passed: seven distinct manifest-matching PCMs, single-strike
source processing, malformed-bank fallback, fades/peak bounds, 10,000 full shuffle
bags, 8,100 stock weapon/shield matchups, 270 axe/native defender matchups,
exact mod sword/axe loadouts, fatal/no-damage/global-ID
exclusions, and installed identity-owner metadata. Those checks establish the
candidate's rules and resources; actual in-game event/playback evidence is pending.

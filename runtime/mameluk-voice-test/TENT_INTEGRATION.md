# Arabian tent candidate, December 8, 2026

**In development. The live game still has the 0.1.0.1 editor voice test.**

The captured play-session log identifies the installed DLL as `85858369…`. It
loaded the 20-clip bank and bound the voice bridge. The editor button attached,
but the session recorded zero Mameluk identities, custom routes, and native
passthrough decisions. That build identifies units created with its own editor
button. It has no way to identify a recruit from an ordinary tent. The log does
not establish the outcome of a particular editor click or the user's audio mix.
The preserved December 4 S1 rig log does reproduce an editor failure. Both
placements created a unit, but the custom unit did not gain an exact identity.
The new creation path tags units that are still initializing, as well as already
live units, while the dialogue still requires a live local unit. S1 now allows
native creation to settle. The old log lacks the create-state value, so this
remains a candidate fix to verify on the rig.

## Candidate behavior

- Copies the Bedouin row's 69-unit horizontal pitch. The Arabian tent's seven
  portraits, purchase targets and rally controls move together. The eighth slot
  is a Mameluk with a mounted portrait from the source art. Only the local
  player's Arabian tent changes.
- Uses a provisional 240-gold price. The SDK checks gold and peasant availability
  and reports the exact paid reservation. Only its global unit ID is added to the
  Mameluk save data. The regular Horse Archer and Border Rider keep their routes.
- Adds the VA recruitment line after payment. The 19 selection/order lines use
  the existing Preview voice bridge through APIShared. The actor's 20 recorded
  clips are unchanged. Playback is still unverified in a real game.
- The two armour and two weapon choices use separate no-repeat pools. A reload
  preserves loadouts and both pools. The previous identity payload is readable;
  the old plugin cannot read newly saved loadouts, so preserve older saves for
  any rollback. The mounted melee-priority controller can read the exact unit.
  Health, attack and defensive balance are still at the carrier's values.

## Export and verification

`export_bank.py` replays the hash-pinned private scenes and accepts `--only`
for bounded actions. Run it with the repository, private design checkout,
preserved art, Blender executable and an owned `_work` directory. It exports one
track at a time, writes checksums for completed frames and packs eight directions
into palette-mask and colour atlases. Interrupted runs resume only from matching
source, recipe and frame checksums. Raw files are removed after atlas readback.

The relaxed and attentive scale/saber idles are packed, with 512 exact frame
readbacks, team coverage and geometric ground shadows. The source-only riding
bow and lamellar lance melee pilots ran successfully. The first attentive
attempt stopped at the 5 GiB available RAM floor. Its retry completed with the
same guard and the new checkpoint format. Each complete idle export took about
15 minutes with one Blender thread and peaked at about 2.6 GiB.
Solid chestnut pilots passed with both armour types, and the lamellar pilot
resumed all eight frames from matching checkpoints in six seconds. Final banks need the five
solid coats and the approved armour finishes. No bay coat is planned. The current
moving-bow export couples the gait to shot phase. It still needs independently
routed gait and shooting layers from the R116 proof before gameplay promotion.

The newer candidate compiles, and its 588 offline checks cover recording routes,
save/load, appearance pools and frame direction. All 20 decoded recordings match
the private masters. The installed XAML and Preview/SDK metadata contracts pass
on the live and rig stacks. Candidate ABI checks passed on SE 2.14.6 and 2.15.2;
these checks do not exercise the live click, native reservation, renderer or audio.
The isolated S1 diagnostic was temporarily installed after preflight passed.
The runner's final admission measured 9.38 GiB available RAM against a 9.50 GiB
requirement and stopped before launching. Its verdict is FAIL because there is
no APIShared launch-state snapshot when no process starts. The first rollback
invocation used an unsupported argument. The receipt-only rollback then
restored both rig files with matching hashes. Whole-rig ABI rechecked 35
assemblies with the same 34 warnings. The live installation was untouched.

## Release gates

The release script refuses incomplete atlases before producing an installable
bundle. Finish the sprite export, move the mounted bow to independent clocks,
review the in-game balance, and resolve the downloaded helmet wrap's missing
licence evidence before a distributable build. The original wrap and costume
remain in the private source scenes. No files have been written to either game
installation for this candidate. Promotion to the live install also needs the
author's named approval for the staged Script Extender 2.15.2 / APIShared 0.84.0
cohort. Build from a commit, use the scoped install transaction, then verify
G0 startup and the actual recruitment path. `check_log.py --paid` requires the
eight controls, exact paid ID, actual clip readback, custom sprite assignment and
a routed line. Silent checks cannot establish what the user hears in play.

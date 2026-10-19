# Vanguard ammunition and depot route (not installed)

The author wants a sword-and-shield Vanguard that spawns with **zero**
javelins, carries at most **three**, and can refill only at a Munitions Depot.
It may hold fire. A Vanguard stationed on a wall or tower returns to a depot
when empty and then resumes its post; a field Vanguard does not abandon its
orders automatically. Byzantine AI must build a depot and arm its Vanguards
before deploying them. These rules apply only to a saved, exact-global-ID
`byzantine:vanguard`, never to ordinary Bedouin Skirmishers.

The native Skirmisher has a javelin **cooldown, not an ammo count**. The field
at `GameUnit + 0x44C` is `UInt32` (`N00000206` in the current Script Extender
interop). The installed binary sets it to 400 after a throw and decrements it
on ordinary updates; zero means a javelin is ready and selects the armed
sprite family. The attack spawns a projectile at throw phase 20. See
`art/hoplite/CARRIER_SKIRMISHER.md`, especially the state 4–6 and cooldown
tables. A visual-only 3/2/1/0 sprite change cannot enforce three throws.

## Instance state and transitions

Persist `(unit global ID, owner, ammo 0..3, hold-fire flag, depot/post order,
last accepted projectile global ID)` under the unit plugin's save key. Do
not use a reusable unit-array slot as the identity. A newly tagged editor or
paid Garrison Vanguard begins at zero. Refill is a single transaction when
the exact unit reaches a verified, same-owner Depot: set ammo to three and
update the held-weapon art. Death or identity mismatch removes the record.

The authored source art already defines four equipment presentations in
`art/vanguard/gear/kits.py`: one held javelin plus two spares at 3, one spare
at 2, just the held javelin at 1, and sword only at 0. It defines the throw
release at phase 20. These Blender poses are not automatically four runtime
atlases: each count needs a complete matching private sprite family, and the
exact Vanguard draw route must switch families from the saved count without
touching ordinary Skirmishers. A last-shot throw should finish its animation
before the visible kit changes to sword.

Use the native cooldown to control whether the **exact** Vanguard can enter a
throw, but trace the post-Skirmisher-update ordering before writing it. With
zero ammo or hold fire, keep the cooldown positive so the native AI chooses
the empty-hand/sword family. With ammunition, allow native aiming and release;
after a successful exact-source `OnProjectileSpawn(Post)` of a javelin,
decrement once. When the last projectile spawns, force the empty kit before
another attack. `OnProjectileSpawn(Pre)` may cancel a no-ammo/hold-fire
projectile as a final safety guard; it must not be the main cadence mechanism,
because cancelling there can leave a visible throw with no projectile. The
native 400-update rearm interval may be too slow for three-shot volleys;
measure and tune the exact Vanguard rearm after the basic count works.

Projectile attribution needs projectile global ID plus saved source global ID,
because a source slot can be reused in flight. Apply the live Skirmisher
javelin damage column by default; first-test cavalry overrides are in
`runtime/BYZANTINE_BALANCE_CANDIDATE.md`. When acquiring a target of its own,
prefer in-range cavalry, especially Horse Archers, over otherwise equal
targets; a manual player target retains priority. Vanguards retain native
Skirmisher digging/filling, following the author's 2026-09-29 reversal of
the old refusal rule; see [MoatRule](../units/src/MoatRule.cs) and
[U-VAN-06](../../PROJECT_WORK_ITEMS.json). This ammo route adds no moat
restriction or refusal audio.

The installed extender exposes projectile spawn and hit events, unit move and
AI-state events, but no general ranged **target-selection** event. Its Hunter
query event applies to Hunters, not Vanguards. Cavalry preference therefore
needs a verified Skirmisher acquisition hook or a narrow shared detour; it
must not retarget an explicit player attack order. Likewise, the native AI
events cover some build/economy decisions, but do not constitute a ready-made
custom Depot construction or Vanguard rearm planner.

## Depot and commands

The Depot is a distinct, castle-zone building, with unlimited javelin supply
per the author's design in `DESIGN.md`. It needs a saved exact building ID,
same-owner proximity/arrival check and its own art/UI. Auto-refill records a
wall/tower post only when a Vanguard is stationed there, travels to a valid
owned depot when empty, and returns to the post unless the player issues a
new order. A destroyed Depot or unreachable path cancels the trip safely and
does not invent ammunition. The hold-fire control belongs on the Vanguard's
native-style command bar and suppresses automatic throws without discarding
the three-round count. Mixed selections must leave ordinary Skirmisher
commands intact.

An AI recruitment plan must check that its Depot exists, route a newly
recruited Vanguard there, wait for three rounds, and only then assign its
attack or wall-defense order. AI buy/build hooks must preserve ordinary AI
behavior for native troops.

## Required QA before activation

Trace the exact cooldown and projectile-spawn sequence for one armed and one
empty Vanguard, then test 0/1/2/3 shots, hold-fire toggles, interrupted
throws, missed projectiles, save/load mid-throw and mid-refill, unit slot
reuse, Depot destruction, mixed groups, walls/towers, AI waves, and ordinary
Skirmisher controls. Keep the feature off if any action creates an uncounted
projectile, a free refill, or an empty visible throw.

# Mounted lance/bow hybrid combat

Date: 2026-10-07. Owner: Sol, Border Rider gameplay-design chat.
State: author-directed behavior contract. A shared executable source prototype
now exists in [runtime/mounted-hybrid](../../runtime/mounted-hybrid/README.md);
it is uninstalled and disabled by default. Engine integration and author live
acceptance remain pending; proposed safeguards below are not all verified.
Applies to Border Rider and Mameluk/Mameluke. The Mameluk remains a separate
Arabian addition, outside the eight Byzantine units.

## Purpose and author direction

Mounted melee cavalry with supporting bow fire, without a weapon-mode toggle.
Border Rider should shoot more slowly than an Arabian Horse Archer and fight
like a Bedouin Camel Lancer. Mameluk should emphasize heavier melee cavalry.
Use independent stats on the same behavior controller.

Author: "When given an attack order on something they CAN hit in melee, they
melee it. If it's an enemy on a wall, they shoot it. If it's a structure like
a farm, they melee it."

Author: "When moving they shoot the bow, until an enemy they can melee is
within a certain radius." Defensive/aggressive autonomous acquisition should
also prefer reachable melee. "They prioritize melee when possible, and shoot
just as a passive reflex." Author explicitly requests this design for Mameluk
too.

This supersedes the earlier suggestion that every ordered charge continues
shooting until a final charge window. It does not require a charge-damage
bonus, limited arrows, an extra manual switch, or altered stock Horse Archers.

## Player-facing rules

| Situation | Required decision |
|---|---|
| Attack an enemy reachable on horseback | Commit to melee pursuit immediately; ready the melee weapon and suppress bow fire during pursuit and combat. Distance alone does not make this a ranged order. |
| Attack an enemy on a wall or otherwise inaccessible to mounted melee | Shoot if the native ranged attack is valid. Do not charge the wall or climb it. |
| Attack a reachable farm or other building | Use native movement to a valid contact position and the melee building attack. |
| Defensive/aggressive stance acquires a reachable enemy within its engagement radius | Automatically pursue and melee, subject to that stance's pursuit rules. |
| Standing without a melee engagement | Use ordinary valid ranged acquisition. A reachable enemy entering the melee-engagement radius takes priority. |
| Moving to a destination | Shoot opportunistically without changing course; automatically engage a reachable nearby enemy within the melee-engagement radius. |
| Enemy already in contact | Fight in melee; do not try to draw and shoot the bow between strikes. |
| Target cannot be attacked in either way | Preserve native invalid-order feedback; do not invent a melee or bow attack. |

No separate ranged/melee button is needed. A bow opportunity never cancels an
explicit reachable melee target. An explicit inaccessible target stays the
ordered ranged target; nearby threats may receive native contact self-defense,
but must not silently replace that order with an unrelated pursuit.

## Proposed automatic decisions

Three internal states, with no player-facing toggle:

1. **Ranged-ready:** stationary or moving bow behavior. Ordinary ranged
   validity/range/cadence still apply. An explicit reachable attack or automatic
   nearby reachable threat changes to melee pursuit.
2. **Melee pursuit:** follow the selected target with the native mounted
   navigation system. Bow shots are inhibited. The melee weapon stays out even
   if the target moves away slightly. Enter melee contact through the native
   contact decision, not a raw distance check.
3. **Melee contact:** native unit/building melee and damage timing. Target loss,
   loss of melee access, stance pursuit limit or a replacement player order
   ends this engagement. Resume the appropriate underlying order.

Author correction, 2026-10-08: ranged/melee equipment changes are instantaneous.
No draw, stow, catch, swap or blending animation is required. This supersedes
the earlier spear-draw request and paused R132 transition draft. Equipment
changes must not add attacks, delay native hits, duplicate arrows or introduce
a new gameplay cooldown.

## Reachability and commitment

"Can melee" means a legal mounted contact position and navigable route on the
relevant ground network. It does not mean within striking distance right now.
Wall height, sealed access, impassable water and valid building contact matter.
Do not equate geometric proximity or a shared height with actual accessibility.

Use the native eligibility/navigation results where possible. The available
queries and their cost need investigation; this document establishes no API.
Cache or stagger automatic reachability work rather than running a full path
search against every candidate every simulation tick. Distinguish genuinely
inaccessible targets from temporarily crowded routes; a transient blockage
must not produce repeated bow/lance switching.

Lock a melee engagement through short range changes and temporary occlusion.
Use a smaller acquisition radius and larger abandonment radius, plus stance
leashes, to avoid oscillation. The radii, grace interval and stuck timeout are
not selected yet. They must use simulation updates and native spatial units,
with bounded diagnostic output for tuning.

If an ordered target genuinely becomes inaccessible (for example it reaches
a wall), fall back to ranged if a shot is legal. If neither is valid, follow
native blocked/invalid behavior. Do not cheat navigation, reach or visibility.

## Orders and stances: proposed safeguards

An explicit attack has priority over opportunistic bow acquisition. Preserve
the native rules for visibility, target death, invalid targets and command
replacement; never keep chasing a recycled unit ID.

For an automatic melee interruption during a move, retain the actual move or
formation destination, then resume it when combat ends. Resume only if that
same underlying command is still current. Stop, retreat, a new destination,
ownership change, death and invalidation cancel stale continuation.

Defensive units use a short pursuit leash and return to their prior post;
aggressive units use the ordinary broader chase rules. Stand-ground units do
not acquire a new pursuit: they shoot at distance and melee at contact.
These stance/return details are proposed refinements to verify against native
orders. Do not label arbitrary custom distances as the game's stock rules.

## Visual and animation consequences

- Melee pursuit, contact, and building attack: bow in the horse-mounted case;
  melee weapon equipped. The approaching unit must look like a lancer.
- Ranged-ready riding/idle/shooting: bow-equipped art as appropriate; melee
  weapon slung/stowed. No simultaneous firing and thrusting.
- Switch directly between the approved bow-in-hand and lance-in-hand equipment
  states. Keep the empty case visible during bow use and the bow cased during
  lance use. A lance-ready idle/riding pose is still needed for melee pursuit;
  this is an equipment state, not a draw animation.
- Preserve existing source approvals. R132 remains unapproved diagnostic
  history, not a final equipment transition. R130 attacks and R131 equipment
  states are not approval of new routing or transitions.

The Horse Archer carrier already has riding shots and unit/building melee, but
does not provide this behavior contract or a separate equipment-transition
block. See [carrier measurements](../../art/hoplite/CARRIER_HORSE_ARCHER.md)
and [historical visual entry proposal](../../art/border_rider/MELEE_ENTRY_ROUTE.md).
Those documents are evidence of measured native behavior, not proof that the
new controller works. Actual gameplay decisions must govern art selection;
changing displayed weapons alone would leave unwanted shooting active.

## Implementation boundary and next work

One shared policy with exact, live custom-unit identity adapters and per-unit
stats. Never modify all type-74 Horse Archers, all Knights, or global carrier
tables to implement this. Discover both units' actual production routes first;
do not assume the Mameluk uses the same carrier or runtime as Border Rider.

First trace the native command, autonomous target acquisition, pursuit,
moving-shot release, melee entry and building attack paths. Identify whether
the extender exposes the needed decisions; otherwise specify bounded,
binary-pinned hooks. Do not approximate the design with repeated forced
orders from a render-frame timer.

Preserve shot accounting at transition boundaries: an arrow already released
remains valid; an inhibited unreleased shot must not spawn a ghost arrow or
fire on returning to bow mode. Record native timing before choosing the safe
interruption point. Store/clear controller state with exact global identity;
save/load must restore actual commands and coherent equipment state without
replaying attacks. Unsupported builds, missing dependencies, multiplayer and
hook conflicts must leave stock behavior intact and report the limitation.

## Acceptance matrix for the first playable prototype

| Test | Required observation |
|---|---|
| Ordered ground target outside automatic radius | Lance-out pursuit, no approach arrows, normal melee on arrival. |
| Ordered enemy on inaccessible wall | Valid bow fire; no wall charge or ladder attempt. |
| Ordered reachable farm | Native building melee, with the bow cased. |
| Move past a distant enemy | Moving shots without route change. |
| Move past a reachable nearby enemy | Automatic lance engagement, then resume destination unless superseded. |
| Nearby inaccessible enemy during movement | Ranged behavior; no futile melee detour. |
| Defensive/aggressive acquisition | Melee preference with their respective pursuit/return rules. |
| Stand-ground | No pursuit; bow at distance and melee on contact. |
| Target crosses acquisition boundary or briefly blocks | No rapid weapon/state oscillation. |
| Target becomes genuinely inaccessible | Valid ranged fallback or native failure, without navigation cheats. |
| Shot interrupted, contact repeated, target killed | No extra/missing gameplay hits from cosmetic transitions or duplicate projectiles. |
| New order, retreat, ownership change, death or recycled identity | No stale chase, continuation, or state inherited by another unit. |
| Save/load, pause and speed changes | Coherent commands/state; no wall-clock progression or attack replay. |
| Border Rider beside Mameluk and stock carriers | Same hybrid rules with independent balance; stock units unchanged. |

Deliver this small gameplay prototype with approved equipment states and
instantaneous swaps. Native/offline tests support engineering checks;
the author must verify the installed behavior in game. Tracking: U-BOR-05 and
X-MAMELUKE-02 remain open.

# Military Orders and Native Replacements

Confirmed author direction, 2026-10-08. This plan supersedes the older idea that
both order variants use the same mounted weapon. It records scope, not implemented
stats or approved new actions. These remain separate from the eight Garrison units.

## Current Approval

"Ok, good enough!" approves the shown R34 dismount at source commit 40d327f0.
Exact scene and two GIF hashes are in ../dismount_r34/AUTHOR_APPROVAL_2026-10-08.json.
R33 mounting remains approved. Both approvals cover the shown lance/shield setup,
not all alternate loadouts, new mounted actions, sprites or gameplay.

## Four Deliverables

| Deliverable | On Foot | Mounted | Cloak/Mantle | Gameplay |
|---|---|---|---|---|
| Military-order longsword role | Two-handed longsword | Lance + shield | Yes | Foot melee damage bonus; no foot defensive bonus |
| Military-order shield role | One-handed sword + shield | Sword + shield | Yes | Foot defensive bonus, particularly against ranged attacks; no foot melee bonus |
| Regular Swordsman replacement | Same sword/shield action set as order shield role | None required | No | Unchanged native Swordsman stats and behavior |
| Regular Knight replacement | None required | Lance/shield or sword/shield, 50/50 | No | Unchanged native Knight stats and behavior; no mount/dismount actions required |

The order roles are random alternatives. Exact order-role probability was not
specified in this message; do not silently copy the regular Knight's 50/50 rule.
Their mounted damage/durability are identical. Neither receives its foot bonus
while mounted, and both move at full native Knight speed when mounted.
Exact foot bonus values and baseline order-unit stats remain to be chosen.
The earlier double-Swordsman editor test is not the regular replacement baseline.

## Identity and Reuse

- A soldier keeps its selected role across mount/dismount/save/load. Do not reroll
  into a different weapon or foot specialization on every state change.
- Preserve existing cross/pattern/team-color/metal-finish choices, three shield
  shapes and horse coats. Cosmetic selection is separate from combat role.
- Use the same purchased character model for all four deliverables. The regular
  replacements omit only cloak/mantle, retaining the appropriate equipment.
- The foot sword/shield variant needs the smaller one-handed sword/sheath and its
  own right-hand sword/left-hand shield attachment and animation review. Do not
  relabel the existing two-handed sword choreography as one-handed combat.
- Reuse the approved sword/shield skeletal action set for the regular Swordsman;
  render without cloak/mantle rather than authoring an unrelated motion set.
- Share horse gait/body movement where appropriate between mounted weapon sets,
  but review their different hand, weapon, shield and cloth contacts separately.
- R33/R34 transfer choreography may supply body timing, but sword/shield mounting
  needs reviewed equipment handoffs. Its approval is not inherited automatically.
- Native replacement weapon variety must be cosmetic: 50/50 mounted weapon choice
  cannot change native Knight damage, durability, movement or attack cadence.

## Work Items

| ID | Work | Current State |
|---|---|---|
| X-ORDERS-01 | Existing two-handed art/actions and shown mount/dismount | R33/R34 shown transfers 3D-approved; whole work item remains open |
| X-ORDERS-02 | Presentation/recruitment/config/runtime integration | Open; no new implementation in this turn |
| X-ORDERS-03 | On-foot one-handed sword/shield set with cloak/mantle | Open, not yet authored/reviewed |
| X-ORDERS-04 | Mounted lance/shield action set | Open, beyond the approved transfers |
| X-ORDERS-05 | Mounted sword/shield action set and order-role transfers | Open, not yet authored/reviewed |
| X-ORDERS-06 | Persistent random roles, foot bonuses, mounted parity/speed | Open; exact foot bonus amounts undecided |
| X-ORDERS-07 | Regular Swordsman sword/shield replacement without cloak/mantle | Open; native stats protected |
| X-ORDERS-08 | Regular Knight replacement, 50/50 mounted weapons, no cloak/mantle | Open; native stats protected |

## Recommended Sequence

1. On-foot sword/shield equipment fit and ready idle from four angles. Establish
   the sword grip, shield straps/forearm position, smaller sheath and silhouette
   before attack authoring. The author selected this route and explicitly wants
   cloak/mantle included in the first delivered review. Final clothed motions
   use deterministic bakes; the regular Swordsman simply omits those garments.
2. Review one complete foot attack through recovery, then the remaining required
   attacks, idles, locomotion, hit/death/victory and transitions. Audit actual
   native action coverage before assuming the regular Swordsman bank is complete.
3. Derive the cloakless regular Swordsman from that reviewed set.
4. Author shared mounted gait/idle support and the lance/shield combat set, then
   the mounted sword/shield set and its distinct transfers. Review one action at
   a time; preserve R33/R34 source scenes.
5. Derive cloakless native Knight variants, then complete render/runtime/balance
   work. Separate order-role bonuses from unchanged native replacement stats.

The author selected foot sword/shield next: "go ahead and do it with the
mantle+cloak, because if we get that right, it's easy to simply remove it for
the Swordsman." This scope record itself changes no pose, geometry, physics,
animation, stat, game config or installation; actual art starts separately.

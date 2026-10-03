# Fire Siphoner — first assembled animation QA

Use the Fire Siphoner tile on the Byzantine editor troop page, or recruit it
through the existing Garrison integration. A stock Arabian Fire Thrower placed
nearby is the identity-isolation comparison. No test launch is automated.

1. Place and turn several Fire Siphoners. The placement ghost uses their actual
   relaxed pose. Alert and relaxed idles use all eight facing directions.
2. Let one rest. It carries the device low/pointed down and occasionally inspects
   it, then returns to rest. Pause the simulation: the idle must stop advancing.
3. Walk around obstacles. The approved carry/walk stays at default speed. The
   reserve run is used only when base movement speed is increased above 2.
4. Attack a nearby target. The native combat passes alternate the diagonal and
   vertical bashes without changing weapons or unit graphics halfway through.
   Assess native impact sound/damage timing separately; it is not live-verified.
5. Ranged attack a ground target and a target on a wall/tower. Middle/high aiming
   must keep the device in both hands. Low aiming is available for a target lower
   than the shooter. The existing carrier still releases its native fire pot at
   phase 19: the new separate flame stream is not implemented in this assembly.
6. Use the developer Cheer control while idle. The Fire Siphoner performs its
   approved cheer, then returns; ordinary supported troops remain comparisons.
7. Kill one by arrows and another in melee. Confirm the two accepted falls,
   small embedded arrow, natural device drops, plume motion and terminal blood.
   Deaths use source frames 1–90, omitting the review-only extra corpse pause.
8. Verify deep team colors on padding/shoulders and helmet plume, the approved
   dark lower sleeves/gloves, gold armor and visible native-style ground shadow.
9. Save/reload. The Fire Siphoner keeps its identity. A stock Fire Thrower stays
   stock and does not gain the new art, private actions or Greek voice pack.

All checks above need author review in the game. Offline checks verify registry
coverage, masks, attachment coordinates, routing, API compatibility and preserved
files. They do not prove live combat timing or gameplay balance.

This is the first native-state assembly. The approved additional carry/run/idle
join clips remain in the final art source; the firing raise/hold/return joins are
the ones currently mapped to native phases. Review state-switch timing in-game
before extending that graph. This assembly renders the saved black-beard option.
The requested independent 50/50 clean-shaven/black-beard shuffle bag is still an
unwired follow-up, preserved in `carry_candidate/r16/VARIANT_HANDOFF.md`; it is
not silently treated as done. Existing Greek voices stay installed, while new
device sound effects and a separate flame stream remain outstanding.

For a separate effect: read `units/FireSiphoner/siphon_attachments.json` using
the final displayed sprite slot (available in the sprite name), not the native
request slot. Apply the unit renderer's transform to `offset_sprite_units`.
Disable/clear the effect on cancellation, death, identity loss and renderer reuse.
The attachment table contains no flame artwork and performs no gameplay writes.

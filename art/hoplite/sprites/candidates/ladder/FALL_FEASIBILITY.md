# Hoplite ladder-destruction fall: art feasibility gate

**Status:** no separate fall atlas rendered or installed. The reviewed climb atlas
remains art-only. A direct export of `Shared_Ladder_Fall` would have the wrong
length for the Pikeman carrier and would create visible kit discontinuity.

## Native contract

The Pikeman handler uses state **112** for the same clean backward-death group
as states 114–116. That group is **24 phases × eight facings = 192 images** at
native slots **602–793**, not the eight-phase Archer/Skirmisher ladder fall.
`art/hoplite/CARRIER_PIKEMAN.md` records phases 1–23 once, phase 24 held,
roughly 69 updates for the fall and 180 corpse updates at the measured game
speed. It also records that normal deaths use this same image group. The
private ladder fall, if made, therefore needs **192 private slots, 0–191**, with
`slot = 8 × (phase − 1) + facing`, selected only for a live exact-tagged Hoplite
in state 112. Replacing slots 602–793 in the ordinary Pikeman atlas would
alter every Pikeman death and ordinary Hoplite melee death.

The installed DLL's 83-entry table at RVA `0x32D670` is exactly phases 1–23
then phase 24 repeated 60 times. The Pikeman state-112 branch computes its
sprite slot but has **no per-frame ladder-height drop**. A private atlas alone
may therefore show the corpse at the height where the ladder broke. The
runtime must prove that common ladder cleanup supplies a height change or
provide an exact-Hoplite fall-height route. Archer/Skirmisher state-112
height behavior cannot be assumed for Pikemen.

`art/shared_motions/data/ladder.json` contains `Shared_Ladder_Fall` with **eight
poses**, authored for Archer/Skirmisher state 112: the first three leave the
ladder, then five settle onto the ground. `art/shared_motions/README.md` says
those carriers show 1–7 once and hold pose 8. Their exporter also turns the
fall by four facings, so the authored facing is not directly the Pikeman's
requested facing. Repeating each pose three times would be visibly stepped;
blind interpolation across all 24 native phases would stretch a short fall
to the Pikeman's longer death timing. Neither proves the shield and body
movement at impact.

## Kit continuity

The approved B4 Hoplite climb shows the full oval shield on the back and the
spear absent in every phase. The existing 24-phase B3 clean backward death
begins with the ordinary combat kit, then releases it. Mapping state 112 to
that ordinary death would make the spear appear and move the shield from back
to forearm on the first frame. The shared eight-pose fall itself has no
Hoplite-specific shield release or 24-phase prop trajectory. A private action
must keep the shield on the back at entry, let it detach and land without
body/ground intersections, and keep the spear absent throughout. It must
finish in a corpse pose compatible with state 110/fade. The existing B4
climb's baked ground shadow also needs review during the fall and on a live
ladder before reuse.

## Minimum coherent next step

Build a new 24-phase Hoplite fall from the shared eight-pose body motion and
the approved 24-phase backward-death settlement, with authored timing around
the impact. Validate the first pose against all eight climb facings, the
four-facing fall turn, shield release/landing, ground contact, native pivot,
team mask, and the final corpse/fade seam. Only then render a 192-frame private
contact sheet and atlas. The runtime must first prove that its exact-Hoplite
state-112 sprite guard can select those private slots while all native
Pikeman and other Hoplite deaths keep their existing images. Until that
proof, no eight-pose art is a safe drop-in for state 112.

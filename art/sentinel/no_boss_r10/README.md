# Sentinel shield without central boss R10

Request: remove the central steel bump from the accepted team-painted shield.
R9 team finish accepted by "Good!"; boss removal pending review.
Baseline ../team_shield_r9/Sentinel_Team_Shield_R9.blend, SHA256
eda9ae00489f5cddb710534a3081fc9251ec86d0a1de0d887e319f0e094eefa3.
Allowed: remove the separate central boss/base-ring mesh and close any exposed
center opening with an actual board patch using existing team paint. Protect the
rim, original surrounding board/UV/shape, mount, rear grip, Sentinel pose/body,
fingers, rest rig, other materials and all actions. Inspect selected boss and board
inner boundary before edit; show saved red/blue front/back/side/three-quarter and
matched close before/after. No runtime, sprites or motion recertification.

## Result and reproduction

Selected separate boss object `Sentinel_Alt_Round_R8_VikingShieldMiddle_Circle.008`:
219 vertices / 386 faces, identified in green source proof before removal.
Removing it exposed the board's actual center opening; simply hiding it would
leave the rear bar and torso visible through the shield. The outward opening has
32 inner boundary vertices at source radius 0.11899 m (about 7.62 cm after uniform
fit scale). A connected cap adds one 32-vertex half-radius ring and one center
vertex, with 32 quad joins and 32 center triangles. Existing boundary coordinates
are exact. A parabolic fit to the original human-authored board's front profile
supplies center depth; half-radius interpolation preserves its shallow curve.
No flat overlay or hidden steel object remains in the saved candidate.

The original rear opening and grip are retained; the new front cap blocks the
through-hole in visible outward views. This does not claim the donor board is a
watertight solid; its existing outer boundaries are still covered by the rim.
The new surface uses the exact existing team paint. Face mask and updated
`team_region.json` cover 178 painted polygons, including all 64 new cap faces.

`audit.json`: 16 fresh-saved checks pass. Original board vertices, original faces,
UV-loop prefix and rigid mount exact; all other meshes/materials, rest rig,
pose/fingers and action keys unchanged. All 32 former front-inner boundary edges
now have two incident faces. Cap faces point outward and have the paint material
and team flag. Cap intersection counts against rear grip, body, chest, arms,
helmet leather, quiver and strap are all zero in standing frame 1. R9 finish is
accepted; boss-removal result pending author review. Motion remains unverified.

Run `run.ps1 probe.py`, `run.ps1 build.py`, `run.ps1 audit.py`, and separately
`run.ps1 review.py -Extra red` / `-Extra blue`, then Python `compose.py` with Pillow.
The R10 review dresses via the R6 helper and lists existing shield parts only;
the old R8 loadout list still names the now-removed boss, so it cannot be used
directly. No shared renderer/runtime/helper was changed.

Repeatable lesson: inspect what a rigid boss covers before removing it. A named
separate metal mesh can cover a real boundary opening. Close the actual selected
board boundary with connected faces, preserve its surrounding source vertices/UVs,
and verify painted flags cover the new topology; hiding the object alone is not
a complete visible removal.

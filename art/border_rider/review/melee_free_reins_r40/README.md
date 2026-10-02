# Border Rider melee — free reins, R40

Author correction: "He shouldn't have the reigns in his hands."
This changes only the reins attachment. The reins remain attached to the bit
and drape over the front of the saddle as a joined loop. Their anchor follows
the horse torso, never the rider's palm or lance. Original saddle/harness,
body poses, hands, lance grip, shield, stowed bow and materials are preserved.

- [Game camera](border_rider_lance_game_r40.gif)
- [Side view](border_rider_lance_side_r40.gif)
- [Front view](border_rider_lance_front_r40.gif)
- [Three-camera key poses](lance_keyframes_r40.jpg)

Existing 18-phase two-thrust cycle, 1.8 seconds from static Horse Archer carrier
data. Real Cycles renders with sprite lights/materials; no game launch or install.
Author review pending. R39 remains preserved as the rejected rein attachment.

Checks compare all 18 poses/arm/seat/grip diagnostics exactly against R39,
preserve source mesh/material fingerprints and both finger-local poses, and
check the new reins against the actual horse triangles. All sampled horse
crossings are zero; nearest rein centerline to either palm is at least 18.3 cm.
Palm distance is a scoped attachment diagnostic, not full hand-surface clearance
or continuous collision certification. Retained shield strap/forearm contacts,
stowed-bow clearance, transitions, all eight facings and anatomical melee quality
remain subject to the R39 review limits. This is a horse-fixed drape, not a new
dynamic rein simulation.

Preservation-check refinement: the procedural UV-sphere shield/cap can have
different ordered polygon signatures after a fresh build. Those three objects
are checked against fresh original-builder surfaces by canonical local face
coordinates and material indices, plus unchanged within-run hashes. Imported
body, hands, horse and remaining kit still require exact R39 geometry digests.
The recorded comparison does not substitute a numerical pass for visual review.

Process correction: the old harness helper always targeted the right-hand
socket. Selecting an empty `f['reins']` array only removed the legacy reins;
it did not affect the newer harness object. R40 explicitly replaces that actual
visible object, checks its endpoints and requires distance from both palms.
Do not call the old hand-targeted helper for an armed/free-hand state without
replacing its result. The shared production helper remains unchanged.

Reproduce:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/melee_free_reins_r40.py -Tag br_melee_r40_full
python art/border_rider/candidates/shared_mount/compose_free_reins_r40.py
```

See `manifest.json` for inputs, checks and unchanged model fingerprints. Asset
provenance and timing remain those of R39; no new assets were downloaded.

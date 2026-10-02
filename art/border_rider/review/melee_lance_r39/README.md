# Border Rider lance melee — R39 review

**Rein attachment rejected:** R39 sends the reins into the lance hand.
Use [R40 free-rein review](../melee_free_reins_r40/README.md) for the current
attachment correction; R39 is preserved for comparison.

Current shared horse, textured rider, team-coloured cloth and arm-mounted round
shield. Existing two-thrust action; bow stowed at the original left-hip anchor.
This is a review candidate, not deployed art or a new approved combat animation.

- [Game camera](border_rider_lance_game_r39.gif)
- [Side](border_rider_lance_side_r39.gif)
- [Front](border_rider_lance_front_r39.gif)
- [Windup and thrust stills, three cameras](lance_keyframes_r39.jpg)

18 phases at 100 ms each: 1.8 seconds, with thrusts at phases 8 and 17.
Timing follows the existing Horse Archer static melee table; no live-game trace.
All frames are actual headless Cycles renders with the sprite lighting/materials.
The horse is standing; this is not a moving charge or bow-to-lance transition.

The original meshes/materials and both baked finger-local poses are protected.
The current left shield-arm local profile follows the torso; the old reins-hand
solve is discarded. The lance follows the calibrated right palm socket throughout.
Actual grip appearance remains an author-review question, not certified by socket distance.

Checks cover all 18 sampled poses: evaluated original left fist, right palm socket,
seat attachment, spear/horse and source body triangles outside a 12 cm grip region,
and shield contact diagnostics. Source-body checks do not cover every visible
armour triangle. Shield's retained strap/forearm contacts are recorded, not
silently treated as zero. Wrist diagnostic reaches about 25 degrees in windup;
this is a candidate, not a relaxed-grip-limit pass or anatomical certification.
Continuous/intermediate contacts, stowed-bow clearance, all eight facings,
entry/exit transitions and sprite-layer routing still require later checks.

Reproduce from repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/melee_lance_r39.py -Tag br_melee_r39_full
python art/border_rider/candidates/shared_mount/compose_melee_r39.py
```

Sources and exact input hashes are recorded in `manifest.json`. Original CC0
Quaternius baked humanoid/horse are preservation sources; the existing local AI
melee is being reviewed, not presented as a human-authored animation benchmark.
The current Warrior outfit, recurve bow and Kenchoo horse retain their existing
source/licence records. No asset downloads or generation were performed here.

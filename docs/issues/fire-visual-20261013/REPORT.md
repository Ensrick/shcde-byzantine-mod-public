# Fire Siphoner flame: spread (F-08) and tile-shaped cutout (F-09), offline diagnosis

2026-10-13, Claude (SHCDE Expansion). Rows F-08 and F-09 (author, 2026-10-11, on units 0.1.68). Installed Units `178aedb3` has Fire code identical to the 0.1.68 build `C86D8818` the author reported on.

Method: read-only. One investigator decompiled the installed DLLs (ilspycmd, by SHA-256) and read both preserved author logs (19:06 `21519866`, 20:43 `0ADBC14B`, `_work/critical-20261012/evidence-*`). An independent verifier re-checked every citation; its corrections are folded in. Decompile line numbers refer to ilspycmd output of the installed bytes and are reproducible from them. Nothing was installed, built or launched. **Diagnosis only: nothing is fixed.** Full structured result: [evidence.json](evidence.json).

## Summary

The visible stream is drawn by the mod, and the game adds a few native ground fires. ByzantineUnits (installed 178aedb3) has Fire code identical to the 0.1.68 build C86D8818 the author reported on. It keeps a pool of 40 SpriteRenderers per shooter and shows up to 30 at once while a stream is active. Each one is a single native body_fire frame (GM 118), stretched across the axis to the full projected width of the damage fan (up to about 46 fine units, 5.8 tiles) but only 0.44 to 0.98 world units long. Particles run out to Stop, the traced reach (56 fine = 7 tiles in every logged shot), not to the target. Separately, the native fire-creation function at RVA 0x9C120 is called for at most 2 ground fires per enabled 143-tick window, on hash-chosen centreline tiles 1 to 7 tiles out. The 20:43 session logged 11 streams and 9 successful ground-fire calls. Every flame sprite takes the shooter's own sortingOrder+1: the row base +9, or +43 when layerDelay is set. The game draws each tile row's ground, cliff sides (chevrons) and building/wall/rock tile images at -20000+49*row, and units at +8. So everything in rows nearer the camera than the shooter is drawn over the stream and cuts it along tile outlines. From the code this is the top-ranked F-09 cause; the repo's own AuraRing is cut per row for the same reason. The in-game pixels are [unverified]. F-08 most likely comes from the stretched full-fan-width frames (medium); the author has to say which part he means.

## Mechanism

Units decompiled from installed 178aedb3 (verify-fire-cutout/decomp-units2). It is byte-identical in output to the investigator's fire-f08-f09/decomp-units. Assembly-CSharp bc8b6a39 is in verify-fire-cutout/decomp-game, also identical to the investigator's. The archived 0.1.68 (C86D8818, plugins_archive/abi-migration-20261012-014615) was decompiled to verify-fire-cutout/decomp-c86. FireSiphonerFlames, FireSiphonerCombat, FireStreamRule, FireAimRule, FlamePlan, FlameProfile, UnitPlacement, FireDamageHook and AuraRing have no differences. UnitSprites differs at :8-9, :652-663, :980-995 and :1053-1054 (heraldry SpriteArtwork.Resolve, DeferredArt, StandingPreview); none writes sortingOrder.

1) Release. FireSiphonerCombat.cs:303-352 runs in the Pre phase of SE OnProjectileSpawn. It suppresses the grenade (:340-341) and builds a Burst whose direction SetGunAim replaces with the 8-way facing (:328-329, :654-659; FireAimRule.cs:7-12). It sets Stop=Trace (:336), which walks the terrain+building collision height every fine unit from 4 to 56 (:354-377), and calls flames.CaptureRelease (:337). Stop is re-traced every 4-tick pulse (:444).

2) Mod-drawn stream. FireSiphonerFlames.cs:85-92 creates a pool of 40 SpriteRenderers. The profile (:271-283; FlameProfile.cs:9,13,15) emits one particle per tick with a 30-tick life. While active, EmittedTicks is int.MaxValue (FireSiphonerCombat.cs:54; Flames :357-361), so up to 30 are alive. Each particle moves Axis*age/30 (FlamePlan.cs:19-29, Speed 1.333 at 40 Hz). Axis is the art socket direction with the projected 56-fine length (Flames :381-396; FireAimRule.cs:19-31). Spread is 0 when guided (:414). Particles are hidden only beyond Stop (:416-436), and the whole emitter hides if the shooter renderer is disabled or at alpha 0 (:405-408). Target distance is fetched at :382 but not used for drawing; the variable is overwritten at :492. Each particle is SetBodySprite(GM 118, frame 1-32) (:437; Enums.cs:4242; spriteLoader.cs:395). Native SetBodySprite resets the sprite, material and colour (alpha 1) on every call (SpriteMapping.cs:296-307; spriteLoader.cs:639-652), so the alpha multiply at :454-456 does not accumulate. Width is ProjectedWidth = 2*Width(along) times the on-screen perpendicular projection of the cross vector (Flames :444; FireAimRule.cs:33-41), with Width = min(2+tan22.5*along, sqrt(56^2-along^2)) (FireStreamRule.cs:70-74). In fine units, 2*Width is 4 at the nozzle, about 27 at 28 fine, peaks at about 46 near 51 fine, and is 0 at 56. Length is (28 to 64 px)/64 (:446). x and y scale are set independently (:445-450), so each frame is scaled non-uniformly. The particle's visual centre lands on the computed point whatever the sprite pivot, because the scaled bounds centre is subtracted (:447-448).

3) Depth. Flames :451-453 copies the shooter's layer and sortingLayerID and sets sortingOrder = shooter+1; z comes from the nozzle (:448). The shooter renderer is the chimp SpriteRenderer. SE raises it through its addUpdateChimp IL hook (shcde-script-extender v2.14.1 GameMap_AddUpdateChimpILHooks.cs:29-35; GameMap.cs:1859-1863), it is registered at UnitSprites.cs:301-309, and TryGetFireVisual returns it (:210-232). The installed Units, Preview and TeamHeraldry code never changes its sortingOrder.

Native order:
- terrain row tilemaps: -20000+49*row (TilemapManager.cs:209), using the same URP 2D Sprite-Unlit-Default material as body_fire (TilemapManager.cs:210; spriteLoader.cs:515-521, :568-570)
- units: -20000+49*row+8, +34 and row+layerDelay when layerDelay>0 (GameMap.cs:1849-1863, :2392, :2564)
- projectiles: +15 (:2959, :2984)
- orgs: +4+column%4 (:3312, :3336)
- wall fill-ins: +2 (:3526, :3540)

The row index falls as x+y rises (GameMap.cs:759-791). Painter order needs higher rows nearer the camera; the isometric Grid layout itself is [unverified]. Tile images are lifted by tile height (gameTile.cs:164). Chevrons are drawn where a neighbour is lower (gameTile.cs:121-147). Building, wall, castle, rock and similar tile images taller than 32 px sit in the same row tilemaps (GameMap.cs:959, :1000-1023; Enums.cs:4133-4273). No game code sets sortingLayer, and globalgamemanagers shows one sorting layer, 'Default' (byte scan near offset 8028, not a full Unity parse). So every flame pixel over a nearer row is drawn under that row's ground, chevrons, tall tiles and units. The flame is drawn over everything in farther rows.

4) Native ground fire. IgniteReachedGround (FireSiphonerCombat.cs:669-709) is called from :546 once per 4-tick pulse, only while Active. It walks only the centreline in 4-fine steps from max(8, Tail) to min(Stop, Front) (FireStreamRule.cs:46-54) and checks each tile once per 143-tick window. Only alternate windows are enabled (:65-68). Each check needs a 20% hash roll (:130-135); at most 2 successes per window. The tile needs collision height <= tile height and a ray height 0-35 above the tile. The call is ignite(player, fineX, fineY, tileHeight, 1, 0) at RVA 639264 = 0x9C120 (:116, :202, :205, :702). SE v2.14.1 names it c_game_spawn_fire_internal(playerSourceId, worldTileX, worldTileY, heightElevation, spreadRadius, a6) (src/SHCDESE.BepInEx/Detours/BulkProjectileDetours.cs:350-356). Nonzero returns count as 'successful ground-fire calls' (:561). How the game draws these fires was not traced [unverified].

Derived geometry: investigator's calc/geom.py, re-run with the same output. It uses the code formulas, the logged rays and the embedded FireSockets nozzle offsets (rows 538/540/541). The shooter transform origin as ground point and a renderer scale of 1 are [unverified]. Horizontal slot 541: the far slabs are 1.9-2.0 world units tall at ages 25-27 and dip about 0.15 below the shooter origin, about 1% of the particle extent. Down-screen slots 540/538: about 67-73% of each particle's vertical extent lies below the origin. That is a crude proxy for 'over nearer rows', because the row boundary is a zigzag within about 0.25 of the tile centre.

## Hypotheses

| Confidence | Claim | For | Against |
|---|---|---|---|
| high | F-09: the tile-shaped cutout is row sorting. All 40 flame sprites use the shooter's sortingOrder+1, but they lie over up to about 7 rows. Ground tiles, tiles raised by height, chevrons, building/wall/rock tile images and units in rows nearer the camera are drawn after the stream and cover it along their tile outlines. | FireSiphonerFlames.cs:451-453 against TilemapManager.cs:209 and GameMap.cs:1849-1863. Same material and a single sorting layer (spriteLoader.cs:515-521, :568-570; TilemapManager.cs:210; globalgamemanagers near offset 8028). Height lift and chevrons: gameTile.cs:121-147, :164. Tall tile images: GameMap.cs:1000-1023 with Enums.cs:4133-4273. Intermittency follows facing and terrain. Derived: horizontal far slabs dip only slightly below the origin; down-screen shots have about 70% of their extent below it. The repo's AuraRing already cuts its ring per row for this reason (AuraRing.cs:144-148, :346; runtime/units/README.md:286-288). | There is no log or screenshot of the reported instance: the 10-11 session (log 0C3C9C94) has only a startup receipt, with release/contact/approach false (runtime/units/review-evidence/fire-planner-0.1.68/session-startup.json). Ground-tile opacity, trimmed body_fire margins and the shooter pivot are [unverified]. On flat ground the model predicts that down-screen streams lose most of their lower part on every shot, which the author has not described in those words. All 8 fire_visual notes in 20:43 were down-screen streams. |
| medium | F-08: the 'spread out' look comes from tying the visual width to the damage fan. Each particle is one body_fire frame stretched to the full fan width (tan 22.5 deg plus a 2-fine margin, circular 7-tile cap), so the 45 deg sector is painted by up to 30 overlapping wide, short slabs. | Flames.cs:443-450; FireStreamRule.cs:70-74; FireAimRule.cs:33-41. Derived widths are 1.9-2.0 world units for horizontal and 2.4-2.6 for the axis facings at 47-50 fine, against lengths of 0.91-0.94. History: the author asked for a spread (runtime/units/FIRE_STREAM_FAN_2026-10-07.md:3-10, then 0.5 to 4 tiles). The tan22.5 sector width came with the 2026-10-08 correction installed as 0.1.55 (FIRE_ATTACK_REACH_2026-10-08.md:37-44, :91-103). | The author's sentence does not say which aspect looks strange, and the look cannot be checked offline. fan_radius_far=0.00 in the logs is Width(56) from the circular cap (Flames.cs:492), not the peak width. |
| low | F-08: the stream is drawn to Stop, not to the target, so it continues past the enemy by about 56 minus the target distance. | Flames.cs:416-436 uses only Stop; distance is not used for drawing (:382, :492). stop_fine=56.00 in all 9 logged fire_visual lines. fire_target_miss at 2043:5450 shows a target at along 21.21, with about 35 fine of stream beyond it. | Damage also reaches to Stop (FireStreamRule.cs:117), so the visual length matches the damage reach by design. After an approach, the planned destination is 48 fine from the target (FireStreamRule.cs:100-102, called at FireSiphonerRange.cs:220; 5 fire_approach lines in 20:43). For those shots the overshoot is at most about 8 fine, and the actual stopping point is [unverified]. |
| low | F-08: separate native ground fires appear at hash-chosen tiles along the centreline (1 to 7 tiles out), so fire looks scattered along the strip. | FireSiphonerCombat.cs:669-709. 9 successful ground-fire calls over 11 streams (2043:5913). | There are few of them: at most 2 per 286 ticks per shooter, and only while the stream is active. The stream itself is the continuous part. |
| low | F-09 variant: the shooter's native layerDelay (row+layerDelay, +34) moves its sort, and with it the flame's cut line, so cutouts come and go with the native draw state. | GameMap.cs:1808-1857, :1644-1656, :2564 (nextBaseSortLayer when interpolating). | The shooter stands still while firing (KeepFiring allows 2 fine, FireSiphonerCombat.cs:612). There is no evidence that layerDelay is ever nonzero for a Fire Thrower [unverified]. |
| low | F-09: native ground-fire objects or tile changes from ignite calls are drawn in nearer rows over the stream. | Ignite calls exist (9 in 20:43) and are intermittent. | They would add native fire over the stream rather than cut a hole in it. The native fire draw path was not traced [unverified]. |
| low | F-09: sort ties at -20000+49R+9 with the second renderers of the shooter's row are resolved by z. | GameMap.cs:1679 (z = 200+y+id fraction), :2285-2289 (sprRenderer2 at +9). | A tie would flip whole objects, not cut tile shapes. |

## Log evidence

The installed 178aedb3 loads as 'Byzantine units 0.1.71' (:918 in both logs) but logs the inlined literal '0.1.68' (:972 in both). docs/issues/placement-freeze-20261012/REPORT.md:10,24 confirm that both sessions ran 178aedb3.

Session 19:06 (evidence-1906/LogOutput.log, 21519866):
- :646 SE prepares c_game_spawn_fire_internal_hook at 0x7FF85137C120, which ends in the mod's RVA 0x9C120
- :957 visual armed; :962 fire_planner route; :963 combat ready ('7-tile flame strip ... half the original ground-fire windows')
- :1287-1310 seven editor-placed Siphoners
- :1630 grenade replaced by stream, global 11, reach 56.0
- :1631 first stream drawn, slot 533, with the static note 'Stream combat/occlusion require author QA'
- :1632 fire_visual slot=541 ray_x=-4.9497 ray_y=0.0000 stop_fine=56.00 fan_radius_near=2 fan_radius_far=0.00 particles=2. It is logged on the first guided frame of a release (Flames.cs:349, :464-466), so particles=2 is elapsed 1 tick, not the steady count. Slots 533 and 541 share one nozzle socket.
- :1637-1649 six fire_contact lines, two on own Siphoners (:1637 hp_removed=83 via siphoner_resistance; :1642 hp_before=0)
- No fire_approach and no totals line before quit (19:11:14)

Session 20:43 (evidence-2043/LogOutput.log, 0ADBC14B):
- :3975-3976 first replacement and first draw (slot 540, same static occlusion note)
- fire_approach x5 (:3959, :3995, :4052, :4107, :4377), all native_plan=1 requested_route=1 command_preserved=4
- fire_visual x8, the cap per map generation (:3977, :4004, :4034, :4064, :4083, :4116, :4288, :4391): slots 540/538, rays (-3.5,-1.75) and (3.5,-1.75), all with a down-screen component, all stop 56.00 and far radius 0.00
- fire_stream_stop x3, reason identity/order/position_changed (:3988 age 160, :4072 age 111, :4402 age 117)
- fire_target_miss :5450 (along 21.21, across 11.31 > Width 10.79, so outside the fan)
- Totals: :4009 streams=2, ground-fire 2; :4096 5/5; :4183 6/7; :4363 7/9; :4466 8/9; :5452 9/9. Final :5913: streams=11, damaging contacts=164, HP=134742, contacts without HP loss=182, successful ground-fire calls=9, intended checks 261, misses 64, hits 81.

The only occlusion text in either log is that static first-draw note. No line measures sorting, rows or occlusion.

The author's F-08/F-09 session (10-11, log 0C3C9C94, plugin C86D8818) is not preserved here. Its receipt records only startup (runtime/units/review-evidence/fire-planner-0.1.68/session-startup.json). Report text: ISSUES.md:526-527.

## Diagnostic to add (CONVENTIONS section 9)

In FireSiphonerFlames.Draw, after particle placement, add the lines below through the plugin's ManualLogSource at Info. Each carries plugin, InformationalVersion, the DLL SHA-256 computed at load, sim tick and UTC (CONVENTIONS.md section 9).

(a) First draw of each emitter, capped at 16 per map, then one line saying the cap was reached:
BZSTAT schema=1 kind=sight subject=fire_visual src_global=<g> slot=<s> facing=<f> shooter_tile=<tx,ty> shooter_row=<R> shooter_order=<O> row_base=<-20000+49R> extra=<O-row_base-8> flame_order=<O+1> nozzle_wu=<x,y> ray_wu=<x,y> peak_fan_fine=<max 2*Width> stop_fine=<s> target_dist_fine=<d>

(b) Every 400 ticks while any emitter is active, plus a final line when they stop:
BZSTAT schema=1 kind=counter subject=fire_visual emitters=<e> particles_drawn=<p> over_nearer_rows=<k> deepest_screen_row=<Rmax> nearer_raised_tiles=<n> nearer_building_tiles=<b> nearer_units=<u>
- A particle's screen rows come from MainControls.instance.grid.WorldToCell on its quad corners, then GameMap.instance.getMapTile(...).row.
- over_nearer_rows counts particles whose lowest corner row is > R.
- The raised and building counts take tiles in (R, Rmax] under the quads with GameMapTile.height above the shooter tile's height, or buildingHeight > 0.

(c) In IgniteReachedGround, per window (capped):
BZSTAT schema=1 kind=counter subject=fire_ignite src_global=<g> window=<w> enabled=<0|1> tiles_checked=<n> rolls_passed=<m> calls=<c> successes=<s> tiles=<x,y;...>

The leading hypothesis is supported if over_nearer_rows>0 (and nearer_raised/building>0 for notches) in the shots the author flags, and 0 for up-screen facings. The fix cannot change these geometric counts, so they stay a reliable signal before and after it.

## Fix direction

The visual fix belongs in FireSiphonerFlames.Draw (installed decompile :437-458). Do not port HEAD runtime/units/src/FireSiphonerFlames.cs:247-248: that tree is 0.1.50-era (runtime/units/ByzantineUnits.csproj:11). Until the rebaseline (docs/issues/rebaseline-20261012/PLAN.md), the Units source is IL-delta. So this lands either after L8 in the folded tree or as a scoped IL graft in the manner of fire-graft-0.1.68. The troop-DDS transform is also pinned to 178aedb3 (PLAN.md:23), so this collides with it.

F-09:
- Give each particle the sortingOrder of the tile row it lies over (game tile under X+Dx*along, Y+Dy*along, via mapGameTileToTilemapCoord and getMapTile.row), following AuraRing (-20000+49*row+k, AuraRing.cs:144-148, :346). Native projectiles use k=+15 in their own row (GameMap.cs:2959, :2984).
- Replace each wide slab with several narrower sprites across the fan, each sorted by its own row, because one sprite carries only one order.
- Optionally hide sub-sprites over tiles higher than the ray. Only the centreline is height-clipped today (Stop).

F-08 (author decision, since he asked for the spread):
- Decouple the drawn width from the damage width. Keep FireStreamRule.Width for Hits, and draw a narrower core and/or a few laterally offset particles at uniform scale, so the body_fire frame keeps its aspect.
- Optionally end the visual at min(Stop, target distance plus a margin), using the Distance already passed through RenderStop/TryGetAim.
- Fix the fire_visual log so it reports the peak fan width instead of Width(56)=0.

## Question for the author

For F-08, which part looks strange: the sideways width of the flame (it fans out to about 6 tiles wide, and each fire image is stretched sideways), the flame running on past the target to its full reach, or the separate ground fires along the line? For F-09, when you saw the tile-shaped cutout, was the Siphoner firing toward the bottom of the screen, or across higher ground, a wall or a building nearer the camera?

## What a windowless run can check

A windowless batchmode run (CONVENTIONS.md section 10) with the BZSTAT lines above can measure the geometry without pixels. Use an editor map with one Siphoner and enemies in all 8 directions, some on raised tiles and behind a wall. The checks:
- the shooter row, its sortingOrder and flame_order
- per facing, the count of particles over nearer rows, and the raised, building and unit occluders there
- ignite windows and tiles
A gate can then require over_nearer_rows>0 for down-screen and side facings and =0 for up-screen ones.

It cannot measure pixels. Whether the cameras render into a RenderTexture in batchmode, for a pixel diff, is [unverified]. Ground-tile opacity and the visual verdict stay with the author.

A no-game check is also possible: run the installed FlamePlan/FireAimRule formulas with the logged tile basis and the embedded FireSockets offsets (calc/geom.py) for all 8 facings, and report each facing's share of particle extent below the shooter origin. Today that gives about 1% for horizontal slot 541 and 67-73% for down-screen slots 540/538. It assumes the shooter transform origin is its ground point and the renderer scale is 1 [unverified].

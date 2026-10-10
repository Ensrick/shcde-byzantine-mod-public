# R47 accepted-motion polish and loaded dirt

Author approves R46 motion as suitable: exact quote and source pins in `R46_AUTHOR_APPROVAL.json`. This authorizes preserving the body/shovel shape and grips while smoothing/faster timing and adding a visible dirt dump. It does not approve new R47 timing/effects, costume intersections or game integration. R46 remains immutable at commit9674419d7aaa57cddcf18a4d11ceae665bd03149.

Same spatial parameter path and exact body/tool phase keys retained. Phase travel uses cubic instead of the original quintic easing, shortening the nearly-stationary tails; cycle3.2seconds versus4.8. Hand-to-tool orientation and world elbow guides are smoothed from actual accepted saved R46 poses with a9-sample Gaussian window, then reconstructed on the native fixed-length elbow circle and guarded before every key. Full fingers and underhand LEFT/overhand RIGHT roles stay protected. Original anatomical limits and240degree/s temporal review bound remain unchanged.

First60fps saved audit found7 half-frame foot-matrix errors slightly above20micrometers despite exact planted full keys. `out/saved_check_a.json` and `out/check_saved_a.log` preserve that refusal. Correct by increasing native bake density to120fps, including equivalent continuity dt; no plant/anatomical tolerance was expanded. All seconds-based timing and original phase shapes remain unchanged. Dense source bank carries its true fps for receiver sampling; final review rendering is30fps.

New native14 irregular dark loam grains sit in the actual correctly oriented blade cup, then release with measured blade velocity plus small separating crumb spread, fall under9.81m/s2 gravity, tumble and stop above ground. Each grain resets while hidden near recovery, including exact loop endpoints. Visible load, flight, release separation, floor stop and loop state are audited separately. The original character/prop geometry and soil object remain unchanged; only separate grain geometry is added.

Scope: complete loaded shovel stroke/dump/recovery for native review. Exact new phase feel, outfit/grasp surfaces, reverse fill, sprite adaptation and game acceptance remain open. No game writes.

## Dirt corrections

Native pixels of the first dump showed dirt falling through the blade rather than clearing its rim. The exact failed scene is `out/failed_dirt_drop.blend`; recipe `dirt_drop_a.py` and old native key images remain available. An enhanced saved-scene check found 683 center-through-blade violations (`out/effects_drop_red.json`). The corrected grains receive an explicitly authored sideways/upward release impulse, crossing the side lip before falling. This change touches only dirt; accepted body/tool poses and grips remain unchanged. The blade footprint/center test and pixel review supplement each other; neither certifies full grain/triangle contact physics.

The first edge-release bake had three pre-release attachment errors at a half-frame (`out/effects_release_b_red.json`, about3.3mm). Fractional release seconds made linear animation interpolation start mixing in the flight impulse before release. Releases now fall exactly on native120fps keys; no attachment tolerance was widened. Final checks run against the saved file, including half-frame interpolation.

Only verified owned superseded draft render pixels and encoded montage scratch are removed. Failure scenes, key images, audit receipts, accepted R46 and current native images are retained. `out/draft_pixels_cleanup.json` and `cleanup_receipt.json` document reclamation.

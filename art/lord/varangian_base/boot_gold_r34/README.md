# Lord boot splint gold R34

One native material correction on the R33 purple-cloth candidate. The visible boots still used original steel slot0 while gold slot1 belonged to hidden original arms. Identify actual evaluated faces and effective slots, not material names alone.

The boot mesh mixes leather and metal in the same source atlas. Copy only `varangian_armour_bg`; give visible object slot0 the private material `Lord_R34_Gold_Boot_Splints`. Keep slot1, source DATA, all original shaders, images and geometry exact. Six new color nodes reproduce the forearm gold core: native `meshId1-tex0` UV Y<0.4199999869 multiplied by raw original metal texture, then mix original albedo with original albedo multiplied by `(2,1.35,.28)`. This makes leather and upper steel fittings remain original. Retain original metallic, roughness and tangent normal routes; do not transplant the forearm shader's separate leather or patina treatment.

Independent source atlas inspection found1,006 lower-atlas metallic center samples and280 upper metallic samples; the earlier proposed raw-metal-only mask was narrowed before editing. Center samples identify scope, not exact raster coverage or collision clearance.

Use the existing checked headless runner with exact scene hash. `capture_source.py` freezes all current R33 native fields and pins its already verified241-phase motion evidence. `build.py` verifies source before editing and saves one compressed candidate. `audit_saved.py` reopens it, tests negative coordinate/cloth/skin/grip mutations, and compares actual full241-phase geometry/normals/rig/mace to R33. `render.py` makes three complete60-frame walks and64-sample stills at production lights/tint; `render_details.py` produces matched boot close-ups and rear. `package_video.py` verifies all decoded video frames and creates complete review sheets. Inspect every frame before running `prune_intermediates.py` on only owned new PNG walk caches.

Keep one new native; reuse existing approved R32 backup, retain R33 source and previous previews. Use MP4, no duplicate new ZIP/GIF. All-action cape checks, sprite export, installation and author palette approval remain separate. No game or desktop operation. Exact plan/evidence live alongside this guide.

Shared-ledger preflight uses `prepare_commit_v2.py`: reads are byte-roundtrip checked, and the existing row tool appends only owned rows without transcoding unrelated non-UTF8 bytes. The frozen original strict recipe and failed-preflight evidence are retained.

# Sentinel R66 staged game integration

Author, 2026-10-07: "Excellent, wire up what animations you can now" approves
R65 deeper team material fields and authorizes the staged action export. The
earlier request explicitly allows a visible stationary dig/fill placeholder;
the final shared Hoplite motion can replace those slots independently later.

Every action uses its approved source. Walk is R48 with the accepted R61 outward
arm curve and belt axe. Sprint is R45. Level shooting is R27 with the R29 bow law;
direct high/low draws are R31. Idles are R38/R39, axe attacks R51/R53, celebration
R54 fit2, climb R56 and deaths R57 (corrected early axe release). Disease copies
melee without blood. No stab, new fire death or authored ladder fall is added.

Seven shield banks use the latest R64 approved registry and R65 material recipe.
The native team palette is unchanged. A saved global ID selects the bank, with
Chi-Rho for the editor ghost; ordinary Archers never enter the Sentinel route.
Alert/rest share native slots, so R39 has a small private bank. R31 angled draws
also have private banks selected by exact tagged-unit target height. Native
celebration's end/idle slot collisions retain the existing SlotRemap contract.

`slots.py` is the explicit zero-based carrier mapping. Movement includes normal
and alternate frames; the native six/three-phase axe tables sample the complete
approved sources, with recovery present. Their timing and the angled draw/aim
join remain subject to the author's game test. Carrier holes use visible aliases.
Dig/fill is dressed R39 standing with the belt axe hidden, never an invisible
unit or the rejected Hoplite motion.

`render.py` runs headless Blender/Cycles at the existing production camera,
pixel scale, lighting, samples and fixed ground pivot. It renders neutral beauty,
exact tint masks and geometry shadows. It switches masks once per pass and poses
once per phase before turning all facings. Later patterns reuse the same verified
poses/shadows because the donor board geometry is exact. All original native
sources stay unchanged. `batch.ps1` finishes the independent actions using the
shared read-only shadow/mask finisher, without sharpening, saturation or grading.

`combine.py` prepares explicit banked finished manifests and aliases. The shared
atlas packer checks every saved crop, mask and pivot by round trip. Identical
color/mask rectangles share texture space while retaining every slot and pivot. Build outputs
and logs live under `D:/CodexArtReviews/sentinel_game_ready_r66`. The scoped
runtime installer builds from a commit, preserves the pinned installed
Medium/Garrison source snapshot, verifies all unrelated compiled methods, and
backs up only the replaced runtime/atlas. Other troops, voices, icons and config
must remain byte-identical. It never launches or controls the game.

Status: INSTALLED 0.1.47 from b69042fe. All 154 action groups / 12,705 rendered
frames audited; 15,064 native/private slots on five atlas pages passed saved-pixel
round trip. All 401 production offline checks passed before and after installation;
780 unrelated compiled methods / 164 types preserved. See export_receipt.json
and install_receipt.json. Author in-game acceptance remains pending; final
Hoplite dig/fill replaces only the stationary placeholder later.

Cross-bank cached poses detach the checkpoint action before application. Each
variant render asserts the actual evaluated rig against the approved cached pose;
the full audit requires this evidence. Comparing cached matrices alone did not
catch the standing-action override; affected banks were regenerated before install.

The production mask-pixel contract counts saved page pixels, not repeated slots.
Both counts are recorded after texture sharing. The isolated verifier includes
the three committed Cataphract gold recipes so unrelated atlas provenance checks
run in the build snapshot too. No checks are skipped.

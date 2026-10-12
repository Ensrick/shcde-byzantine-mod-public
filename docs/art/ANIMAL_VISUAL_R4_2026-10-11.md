# Animal facing and definition R4 — proposed correction

Author rejects all-action facing and definition in installed LandscapeAnimals0.2.1.
Native camera handedness and100PPU instead of64 are reproduced defects.
Failed source/log/DLL/config/art preserved; original approved models and actions
remain unchanged. Separate old-source failures and candidate14-check pass;
independent107-frame pilot review passes. This is not live acceptance.

Companion source e8e4a5f0bc; full bake underway, no new installation.
See ../shcde-landscape-themes/docs/engineering/L28_ANIMALS_021_VISUAL_FAILURE_REVIEW.md
and docs/ANIMAL_SPRITE_PIPELINE.md for the exact production-path audit and recipe.
Downloads/Byzantine Animal Facing Review R4/index.html is the equal-scale pilot.

C-LAND-03 and companion L-28 remain OPEN. Next gates: complete all native
actions/facings/alternates, atlas roundtrip, committed-source build and lifecycle
checks, author preview review, guarded install, then author in-game verdict.
No game launch or desktop control. Boar remains disabled, not a camel reskin.

2026-10-12 complete offline result: companion fcd6daf575.4504 finished frames,
46 native action banks,all8 facings; exact7792 native sprite keys in11 atlases
roundtrip RGBA/pivots.64PPU produces1.5625 times the old100PPU size without
model/per-pose scaling. Source8 scene hashes unchanged; all alpha/bounds pass.
Existing Animal Review App now opens corrected sprites;208 original files and
3D previews remain. Headless UI verifies368 loops/704 endpoints and controls
with zero page errors. Code14/lifecycle21/kernel34/bindings43 and build pass
offline. Source/export/install/native author acceptance still open;NOT INSTALLED.
The author explicitly wants all corrected previews before installation.
Use Downloads/Byzantine Animal Review App/index.html and companion
art/animals/visual_r4/verification.json. C-LAND-03/L-28 remain OPEN.

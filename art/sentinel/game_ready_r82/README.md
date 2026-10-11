# Sentinel R82 approved belt axe sprite replacement

Author: “Looks good, let's get the corrected digging animation in-game.”

Frozen R81 v3, all seven shields, 64 native poses and eight directions. Existing compiled runtime and all other animations, audio and config are protected by exact hashes. Fill reads this bank backwards. The production renderer tests the evaluated belt pivot after each actual source-time/facing assignment. Deployment and author live acceptance are separate states.

Rendered source commit: `efa6e02361baf1976ad9c9d1766bf63b5b2df380`.

Final bank has3584 corrected entries; all62832 non-dig entries and25 existing texture pairs are preserved. All final crops/masks round-trip. Eight transaction fixtures and compiled selector tests pass; whole-install ABI baseline passes. See engineering_review.json for coverage and limits. This receipt is RENDERED; installation receipt and author live acceptance remain separate.

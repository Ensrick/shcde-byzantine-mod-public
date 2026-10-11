# Sentinel R82 approved belt axe sprite replacement

Author: “Looks good, let's get the corrected digging animation in-game.”

Frozen R81 v3, all seven shields, 64 native poses and eight directions. Existing compiled runtime and all other animations, audio and config are protected by exact hashes. Fill reads this bank backwards. The production renderer tests the evaluated belt pivot after each actual source-time/facing assignment. Deployment and author live acceptance are separate states.

Rendered source commit: `efa6e02361baf1976ad9c9d1766bf63b5b2df380`.

Final bank has3584 corrected entries; all62832 non-dig entries and25 existing texture pairs are preserved. All final crops/masks round-trip. Eight transaction fixtures and compiled selector tests pass; whole-install ABI baseline passes. See engineering_review.json for coverage and limits. This receipt is RENDERED; installation receipt and author live acceptance remain separate.
INSTALLED art package0.1.66.1 from `9e20520264a7682a84cd65ac5201e996fd3c6852` at 2026-10-10T20:23:38.487567-05:00. The0.1.66 runtime DLL is byte-identical; all other art/audio/config files protected. Whole-install ABI PASS; author in-game acceptance remains pending. Rollback uses the exact predecessor backup recorded in install_receipt.json.


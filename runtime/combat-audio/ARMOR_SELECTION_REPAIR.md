# Varangian stacked-group armor repair — 2026-10-04

State: INSTALLED from bb2cbdf8, units 0.1.44; live acceptance pending.
The latest log shows successful custom armor dispatch on some
orders, plus tagged-group rejection and native fallback on others. The group
validator incorrectly tested all 32 bits of GameUnit.N0000019A at offset 0x29C.
The native selector at RVA 0x18D460 tests only the low word. The high word at
0x29E links the next unit sharing a tile; it does not invalidate a live selection.

The source correction narrows the anchor and group-member checks to ushort. An
isolated Unicorn harness executes the actual pinned native selector through 60
tile-link, low-flag, hover and ownership cases, preserving all unit memory.
Native living hovered local units are accepted with any high-word link; low-word
flags, unselected units and other owners retain their native exclusion.

The installed units baseline is 0.1.43, SHA256
0aa02f09499cfc93d2829fe4f3d648603fdc64115bfa4e2bf001d9e9051ad8d3.
It includes newer Medium/Garrison work than the main tree's version metadata.
To preserve it exactly, the committed armor-patch recipe inserts two conv.u2
instructions into TryArmorOrderGroup and bumps metadata to 0.1.44. Mono.Cecil
then reopens the candidate and verifies all 769 other compiled methods unchanged.
The input DLL is preserved in the install backup; recipe plus pinned input make
the patch reproducible. This is a binary repair from the committed recipe, not a
claim that the whole 0.1.43 baseline came from that commit.

`install.ps1 -FixArmorSelection` builds the recipe from a clean git export,
requires the known units receipt and DLL/info hashes, backs up both DLLs and
receipts, and updates only the audio DLL plus units DLL/version info. Installed
art, voices, armor pack, spear sounds, combat configuration and all other plugin
files are checked unchanged by SHA256. Failure restores both owned components.
Native Swordsmen and mixed selections retain existing behavior. Audio acceptance
and verification of the repaired group path remain pending user testing.
Prior DLLs and receipts are in `backups/20261004-172520-544/`. Packs, combat config,
art and protected files matched pre-install hashes; local receipts record details.

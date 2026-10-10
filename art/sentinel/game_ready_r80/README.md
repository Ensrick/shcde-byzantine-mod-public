# Sentinel R80 game digging

The author approved the complete R79 Sentinel digging preview and requested game delivery on October 10. See [approval.json](approval.json). The original shield is seated against the back; bow/string stay hidden. The accepted R47 body, shovel, dirt and recovery are frozen.

Seven approved shield paints and eight facings receive 64 actual poses, refreshed at 40 simulation updates per second. Native Archer dig/fill owners124/125 (aliases12/13) use slots1048..1175:16 carrier phases held four updates, a64-update/1.6-second work pass. Dig follows the dense bank forward and fill reverses it. Source frames1..385 are sampled across the complete pass, including recovery. Gameplay counters and native sound requests remain unchanged.

The new bank begins29952 with2048 pattern stride inside the unused R72 melee-bank tails. No old sprite entry, atlas page, maximum-slot setting or other action is overwritten. The total is3584 new entries. The installed85% scale and native team palette remain.

## Scoped runtime delivery

`Helper.csproj` compiles the cosmetic selector against the exact installed Units baseline. `Tool.cs` replaces only the existing `SentinelMeleeAnimation.ArtSlot` body and changes the BepInPlugin display version from0.1.60.2 to0.1.60.3. Assembly identity, fields, other methods, properties, dependencies and resources are checked. Actual painting and tick-refresh callers already invoke this selector and are preserved.

The shared working runtime sources are stale and contain other owners' edits. A broad rebuild would regress the installed R78 shooting/stats and later audio quarantine, so the installed compiled baseline is the authority. The patch preserves both paired melee cycles, other unit logic, 10% hurt filters, Greek dialogue and the reopened bow-only sounds. No axe/sword/pitch/page sounds are reactivated.

Offline checks exercise the actual compiled selector, all patterns/facings, forward/reverse loops, aliases, late-entry alignment, rewind, fallback and exit. The old installed selector must fail the new dig contract; the candidate must pass. Existing melee results are compared directly against the installed selector.

Generated raw frames, atlas pages, binaries and rollback copies remain in the external review workspace. Small hashes/coverage/build/install receipts are committed here. Deployment requires committed source, fresh official dependency currency/complete bundle validation, closed game, single-writer lock, exact baseline hashes, whole-install ABI and automatic rollback. No game launch or desktop interaction. In-game acceptance stays pending until the author's verdict.

## Frozen delivery candidate

Built from958b21f1e8ea. All3584 new frames,66416 total atlas entries; existing62832 rows and25 page pairs retained exactly. Final PNG crops/masks roundtrip. Adds0.188GiB decoded textures (2.876GiB total Sentinel atlas). Full64-pose/eight-facing body sheets and allseven-paint/eight-color representatives inspected. Source3.2-second motion is sampled into the native1.6-second work pass. Current compiled selector passes209664 calls,430080 paired old/new melee comparisons and1032192 composed shield/melee/ranged calls; five corrupted scope candidates rejected. Whole26-assembly candidate ABI passes with five existing shared-site warnings. See [candidate_receipt.json](candidate_receipt.json). In-game acceptance remains pending.

Rollback: run the committed `rollback.py --out <external review workspace>` with the game closed. It refuses files changed by a newer owner, restores exact recorded backups, archives added pages, and requires whole-install ABI. Nothing is deleted.

## Installed for author review

October10: Units plugin0.1.60.3 installed from958b21f1e8ea with candidate receipt commit5a3ac1233bde. Ten scoped files; 4432 other plugin/config files unchanged. Installed compiled scope/selector checks pass. Whole26-assembly ABI:0 broken/0 errors, five existing warnings. The official dependency bundle remains current and byte-exact. The game was closed for the guarded installation and was not launched. Actual moat work and native visual acceptance remain for the author. See [install_receipt.json](install_receipt.json) and [post_install_checks.json](post_install_checks.json).

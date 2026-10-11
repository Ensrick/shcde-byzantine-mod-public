# Shared shield and standard artwork colors

Author decision, 2026-10-11: **gold shield/standard artwork becomes white for
the displayed yellow team**. Every other displayed team keeps gold. Existing
white flower/crescent/stripe artwork stays white. Armor, helmets, rims, bosses,
metal trim, poles and standard fittings retain their original materials.

First rollout: Hoplite, Sentinel, Vanguard (both shield shapes), Icon Bearer.
Every other unit adopts the rule at its next authorized in-game art update.
No change to a unit's motion, timings, scaling, shield mount or voice bank.

## Current stage

Source candidates and matched Cycles reviews:
[art/team_heraldry/yellow_r1](../../art/team_heraldry/yellow_r1/README.md).
The semantic adapter targets artwork sockets, not a global RGB/hue replacement.
The source material policy and standalone palette selector are implemented.
**Full paired atlases, production draw integration, deployment and live QA are
pending. This directory does not activate a game feature by itself.**

2026-10-11 author clarification: "Get those in-game before I approve, and we'll
use this from now on if it looks good in-game". Test export and installation
are explicitly authorized before the usual source-verdict gate. R3 materials
and the shared standard remain provisional; see
[game_r4](../../art/team_heraldry/game_r4/README.md). No test installation has
yet occurred at this preparation stage.

## Export and runtime contract

1. Apply the current unit's approved appearance/brightness/equipment adapters.
   Export the normal artwork and `yellow_white` artwork separately. Use the
   same source action, native pose sample, lighting and geometry for each.
   `art/team_heraldry/yellow_r1/materials.py` changes only the semantic paint
   sockets. Restore it before selecting another pattern or a normal bank.
2. Retain the normal atlas's frame table, page dimensions, crop rectangles,
   pivots, PPU and masks exactly in the white companion. Repack color into the
   same rectangles; do not independently crop or renumber the white images.
   `pair_white_atlas.py` verifies frame/table/page/mask correspondence and reuses
   the normal alpha, retaining only white 3D RGB. It refuses dense or excessive
   outline changes. One thin-edge source-alpha difference is recorded in the
   Icon Bearer review instead of being mislabeled an exact raw match.
   Existing white patterns can reuse their normal frames. Preserve mask R
   (team tint), G (feet cutaway), alpha and transparent pattern boundaries.
3. At load, verify complete normal/white frame pairing and source/page hashes.
   Do not activate a partly exported unit or silently substitute gold for a
   missing white frame. Separate bank/shape names must remain distinct even
   where Unity texture names collide.
4. After the native `SpriteMapping.SetBodySprite` call resolves team remapping,
   choose the matching frame using **SpriteRenderer.color RGB**, with
   `TeamArtworkPolicy.Choose`. Palette yellow is `(1,.823,.137)`, not owner4.
   Preserve native renderer color/alpha and the existing chop material/mask.
   Re-evaluate on each draw/refresh so pooled renderers and team changes do not
   keep a previous appearance. No replacement of stock-unit art or shaders.
5. Integration sites: Preview final Hoplite `SpriteSwap` assignment; Units
   final Sentinel/Vanguard/Icon Bearer assignment; Icon Bearer private
   attack/Cheer final assignment. Include every selected bank, digging/filling,
   stowed shields, death/drop frames, ladder art and stock-compatible aliases.
   Build from the **actual installed provenance**, not stale shared source.
6. Record the committed source, complete dependency gate, install lock,
   rollback, readback and whole-game ABI checks. The author reviews the new
   source appearance before the expensive full sprite bake, then accepts the
   installed result separately. Do not credit source review as installation.

`dotnet run --project runtime/team-heraldry/tests/PolicyChecks.csproj` exercises
all eight native colors, owner-independent remapping, rounded RGB values,
changing displayed teams and missing companions. These are selection tests,
not evidence that the current game plugins already use this helper.

`tests/matte_checks.py` verifies the prepared page-pairing path, exact RGB/normal
alpha/table/mask retention, and rejection of a different shape, dense outline
change, excessive alpha difference or changed team mask. Six offline checks
pass on synthetic fixtures outside the game. Full production bank coverage
remains part of the pending export/integration gate.

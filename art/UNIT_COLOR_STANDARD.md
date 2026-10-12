# Unit team color standard

Author, 2026-10-11: use the game's Archer and Spearman team parts as the color
reference; correct overly bright/dark unit materials and dark kite previews;
document a reusable standard. Gold shield and standard artwork becomes white
on displayed yellow. The earlier clarification excludes equipment metal,
armor trim and standard fittings from that artwork rule.

The native palette, tint equation and white-on-yellow scope are confirmed.
The R3 material calibration is a **provisional in-game standing color test**.
Preserve existing motion/geometry
approvals; approval of a color sheet does not establish live acceptance.

Author clarification, 2026-10-11: "Get those in-game before I approve, and we'll
use this from now on if it looks good in-game". R4 test export/installation is
authorized before the usual source gate. The look and standard remain
provisional until that in-game verdict; the earlier praise is not final approval.

The standing/idle test is INSTALLED2026-10-12 from `b2764241ce0b` for Hoplite,
Sentinel, Vanguard kite/triangular and Icon Bearer, covering current appearances
and eight directions. Idles hold their first approved pose for this color review;
other actions retain their existing art. See
[standing test receipt](team_heraldry/game_r4/standing_test/install_receipt.json).
The complete paired action bake and adoption of the standard remain OPEN.

## Native color behavior

Use the resolved `SpriteRenderer.color` after native palette remapping. Player
owner numbers are not color identities. Apply the native shader equation in
the encoded PNG RGB domain used by the game's Gamma rendering:

`outputRGB = spriteRGB * ((1-maskR) + maskR*resolvedTeamRGB)`

Use these extracted native RGB values; do not change them to compensate for a
material that is too dark or bright.

| Displayed color | R | G | B |
|---|---:|---:|---:|
| Red | .800 | .109 | .219 |
| Blue | .058 | .572 | .831 |
| Orange | .945 | .478 | .121 |
| Yellow | 1.000 | .823 | .137 |
| Purple | .654 | .156 | .764 |
| Black | .435 | .435 | .435 |
| Light blue | .274 | .992 | .984 |
| Green | .301 | .831 | .129 |

The authoritative extraction is
[native_palette.json](sentinel/review/team_depth_r65/native_palette.json).
Black uses the game's gray multiplier; painted pixels retain their baked
light/shadow. A palette swatch is not the brightness of every shaded pixel.

## Source material and mask rules

Render team-eligible material branches neutral, preserving their appropriate
texture and shading. Use neutral grayscale for these branches so brown/blue
source albedo does not distort the player hue. Adjust source albedo or an
explicit source branch gain, rather than grading finished sprites.

New solid team fields use full mask red; retain antialiasing at boundaries.
Fixed artwork and equipment use mask red zero. Weakening mask red introduces
a pale untinted contribution and washes out team colors; it is not a
brightness control. Existing approved banks with another mask contract must
be migrated deliberately at their authorized export, never silently mixed
with a differently packed companion.

Keep field and artwork branches separate. Paint should retain suitable grain
without inheriting the entire darkness of the leather beneath it. Do not
brighten a metal rim/boss, armor or skin to repair the painted field. Do not
flatten all shadows to a constant brightness.

The Sentinel R3 candidate uses a bounded ambient contribution on its painted
team field: 45% of the original shaded surface plus 55% neutral ambient at
linear .30, with field albedo .18. This reduces the plate's angular brightness
swing while retaining directional shading. The artwork-excluding team signal
limits the change to paint. It is a source shader for baked RGB; equipment and
artwork retain their original shading. Review every direction before adopting
this recipe elsewhere; these values are not a universal material preset.

Use the production sprite camera and lighting rig for native projection
proofs. Saved studio lights can give a misleading comparison. For this roster
the existing shared rig is `hoplite-b` in
[sprite_config.json](hoplite/sprites/sprite_config.json); call its actual
`setup_render` and `setup_lights` helpers. Close before/after views must also
share the same frame, camera, lights, exposure and view transform. Label a
studio diagnostic separately if one is useful.

## Reference calibration and screening

The current game extraction in
[color_standard_r3](team_heraldry/color_standard_r3/README.md) contains the stock
Archer and Spearman, eight native directions each, with their exact matching
masks. It is read-only and records the current `resources.assets` hash. Its
16 color/mask pairs match the prior extraction pixel for pixel.

Measure opaque, strongly marked pixels (`alpha>=250`, `maskR>=230`), using the
actual fractional mask in the shader. Measure shield, garment and banner
regions separately using named source materials/object coverage. Do not let
a large banner or bright clothing conceal a dark shield in a pooled average.
Raw diagnostic channels may identify these regions; they are not the final
game mask's cutaway channel.

Use the actual production tint mask as the sole authority for Red and alpha.
An auxiliary colored region render may differ in Red; retain it as evidence
and bind only its G/B labels to the actual mask's exact Red/alpha. R3 records
this operation and the raw differences in `region_binding.json`. Do not use
the diagnostic render to tint previews or silently replace production masks.

The extracted neutral team medians are Archer **131**, Spearman **118** and
pooled **128** on the 0–255 scale. Pooled 10th/90th percentiles are **51/190.5**.
These describe actual shaded pixels, not a universal flat material color.

R3's machine-readable screening guide is
[standard.json](team_heraldry/color_standard_r3/standard.json): a canonical
visible-region median within 10% of the measured pooled reference, plus an
eight-facing aggregate within 20%. These tolerances are engineering guidance,
not an author-approved artistic law or automatic acceptance. The author's
requested change direction is checked separately. Assess shape differences
under matched lighting; review the images even when numeric checks pass.

## Gold artwork on yellow

Keep normal gold and yellow-white source appearances. White substitutes for
the explicitly identified gold artwork on **shield and standard artwork only**.
Other displayed colors retain gold; existing white flower/crescent artwork
stays white. Preserve blue compass facets when whitening its gold edge.
Equipment metal, armor trim, finials, crossbars and fittings retain gold.

The semantic material adapter and production selection contract are documented
in [yellow_r1](team_heraldry/yellow_r1/README.md) and
[runtime/team-heraldry](../runtime/team-heraldry/README.md). The selector must
run after native displayed color resolution, including later team changes.
Its standalone checks do not establish that installed plugins call it.

Pair every current action/variant bank with the same frame tables, pivots,
scales, mask regions and normal matte. Use the actual white 3D render RGB;
never identify gold by guessing from a finished sprite's hue. Preserve
the original normal alpha, with strict refusal of dense/excessive silhouette
changes. Keep transparent-edge exceptions visible in the evidence.

## Review and delivery

1. Claim the scope and freeze the current source/provenance; preserve other
   owners' pending material candidates.
2. Render matched before/after views through the current source provider.
   Show all eight team colors and inspect all eight native facings, with the
   stock references beside them.
3. Run the region-specific color, mask/matte and geometry/material protection
   checks. Record the actual coverage and any limits.
4. Obtain the author's source verdict before the full paired sprite bake,
   following [ART_PROCESS.md](ART_PROCESS.md).
5. Integrate/export from the latest frozen approved unit sources. Current R3
   recipes do not activate the runtime selector or replace installed atlases.
6. Deploy committed bytes with the repository's shared-install guards,
   rollback and ABI check. Record installed state separately; acceptance
   requires the author's verdict on that version in game.

Apply this standard to other units at their next authorized art update. The
immediate R3 scope is Hoplite shield, Sentinel shield, Icon Bearer cloth/banner
and the Vanguard shield shapes; Vanguard clothing and its owner's proposed
R140/R141 materials are preserved.

# All native team colors: heraldry review

Author, 2026-10-11: the Sentinel shield looks darker than its outfit and the
Vanguard kite and triangular shields differ in brightness. Show every team
color before approving the white-on-yellow artwork and full export.

**Stage: source review requested; brightness unchanged; author verdict pending.
No sprite atlas export, runtime activation or game installation.**

The five sheets are saved in `C:/CodexArtReviews/team_heraldry_colors_r2`:

- `Sentinel_all_colors.png`
- `Vanguard_kite_all_colors.png`
- `Vanguard_triangular_all_colors.png`
- `Hoplite_all_colors.png`
- `Icon_Bearer_all_colors.png`

Each shows red, blue, orange, yellow, purple, black, light blue and green. The
large view shows the source shield/standard; the small equipped-model view is
a native source projection enlarged by an integer factor without smoothing.
Shield examples all use Chi-Rho so their team fields can be compared without
different artwork coverage. Icon Bearer uses the current eagle standard.
These are source previews, not game screenshots or finished sprite atlases.

The original matched neutral beauty/mask renders in
[yellow_r1](../yellow_r1/README.md) are reused without changing them. The tint
is the native encoded-RGB multiply:

`spriteRGB * ((1-maskR) + maskR * resolvedDisplayedTeamRGB)`.

Native palette values come from the R65 extracted
[palette](../../sentinel/review/team_depth_r65/native_palette.json).
Displayed yellow alone uses the white-artwork source. The other seven colors
use normal gold. Equipment metal, armor trim and standard fittings retain
their existing materials. No camera, lighting, geometry or animation edits.

The existing source material choices explain the visible differences:

- Sentinel R65 team shield albedo is `0.16` linear, while its team cloth depth
  multiplier is `0.72`. These are different material controls, not directly
  comparable quantities. The resulting shield field is visibly darker than
  its surrounding clothing in these matched images.
- Vanguard uses the R132/R134 kite paint with its existing leather-grain
  multiplication. That multiplication also darkens fixed gold/white artwork.
  The R138 triangular paint surface is brighter. Both isolated shield reviews
  face the same native key light, use the same orthographic scale and share
  camera angles; their source materials differ.
- Vanguard's separately proposed R140/R141 material changes belong to its
  owner and are not silently substituted into this comparison.

`receipt.json` records all input/output hashes, native palette, and check
coverage: ten matched source pairs, eight colors per pair, exact normal alpha
and unchanged unmasked artwork in all eighty composed views. All ten selected
pairs have exact raw alpha. This uses Icon Bearer native facing3; it does not
resolve or erase the separately recorded facing5 thin-edge alpha discrepancy
in the original R1 review.

Reproduce with the bundled Python:

```powershell
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' art/team_heraldry/colors_r2/compose.py
```

The author has requested further review, not approved either brightness
changes or full export. Preserve existing unit animation/model approvals.

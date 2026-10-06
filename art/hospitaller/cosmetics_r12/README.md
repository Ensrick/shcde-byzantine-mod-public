# R12: Cross, Pattern and Cosmetic Choices

State: **PROPOSED**. Static review assets, not a game-menu implementation, atlas,
installation or approved riding kit. Baseline: R11 commit
`485f6fd4801dec94dff81e722c627c1145bf9330`. The author's positive black/layout
feedback and requested red/shield changes are in `DESIGN.md`; this round has no verdict.

## Appearance

Red had no separate extra darkening. R4's deep cloth uses neutral sRGB 0.26 for
every colored team, then the game's RGB tint. This candidate compares 0.32 for
colored portions on every pattern. The original 0.13 black scene and comparison
renders are untouched. Red RGB stays `(0.8, 0.109, 0.219)` and blue stays
`(0.058, 0.572, 0.831)` from the extracted native renderer palette. The brightness
choice is provisional, not a change to the installed infantry or mounted sprites.

`catalog.json` separates cross, pattern, shield, metal and optional ornaments.
Hospitaller, Templar and Jerusalem each support white-on-team, team-on-white,
and counterchanged quartering: nine cloth combinations. Tabard, shield, pennon
and flank cloth follow the selected pattern; cloak and mantle remain solid.
The quartered option has a solid team cloak/mantle and white shoulder cross.
Normalized glyph foreground spans preserve physical print size. Barding
crosses remain four equal 0.36 m prints on the retained R10 panel coordinates.

The legacy object named `heater shield` is actually a kite. This round keeps it
as `kite`, adds a shorter flat-topped heater using the original handle, and
derives the long triangular Cataphract kite from the recorded sheffrator donor.
Its central front boss and studs are removed; the new paint branch excludes the
donor's old boss AO/normal imprint. Shield paint coordinates are centered on
the board, not its off-center grip. Equal-weight mixed shields are a suggested
distribution, not an implemented spawn randomizer.

Gold/steel finish affects the existing helm face cross, five neck clasps, and
14 optional diamond ornaments on the actual bridle neck strap. The helmet's
shell, original UV sampling, metal maps and rig remain unchanged. The author's
mounted Templar figurine reference supplies the ornament idea, not a texture.

## Reproduce

Run headless Blender with `--python-exit-code 1 --python SCRIPT -- ARGS`:

- `inspect_scene.py SOURCE CAT_SHIELD REPORT`: actual mesh, UV, node and input inventory.
- `build.py SOURCE JERUSALEM CAT_SHIELD PALETTE OUT 0.32`: packed option bank;
  fresh output directory required. `0.26` is also accepted for an isolated comparison.
- `verify.py SOURCE CANDIDATE REPORT`: fresh-open preservation, all 108 choices,
  nonempty hand/board probes and 12 flank-print surface/kit probes.
- `render.py CANDIDATE OUT matrix`: 18 paired Cycles views, nine patterns/two angles.
- `render.py CANDIDATE OUT details`: 15 pairs, three shields/front/back/mounted
  and two finishes/helm/neck/mounted. Inherited sprite lights and Standard/None
  exposure 0; 32 samples; transparent RGBA; no Workbench media. An optional
  fourth argument `CPU` avoids shared GPU-memory contention without changing lights.
- `render.py CANDIDATE OUT riders`: nine closer tabard/mantle views;
  lance and shield hidden for fabric inspection, not an alternate combat pose.

Run Python `compose.py CANDIDATE_DIR R11_DIR PALETTE DOWNLOADS FONT` for red/blue
native pixel tint and five review sheets. `--tint-only` skips sheet composition.
`test_options.py` checks independent axes, counterchanged coverage including
antialiased glyph values, unknown-pattern rejection and dye values.
Private root paths are caller arguments. Licensed blends, textures, large probe
reports and media remain outside tracked files. `manifest.json` freezes hashes
and logical locations; report schemas distinguish actual measurements from gaps.

## Scope and Lessons

All 76 source mesh fingerprints, source world transforms and rig matrices are
unchanged. Nine cloth/kit copies and 16 unrelated visible objects have zero
evaluated drift. The new heater and Cataphract board have zero sampled static
hand crossings after outward adjustments of 10 mm and 190 mm respectively.
Only the heater's board-mount ends extend; its gripping section and all rider
fingers stay fixed. The Cataphract leather strap fit is not certified by a
board-only clearance test. The unchanged kite still has 20 measured hand/board
crossings: a retained checkpoint defect, not a passing grip.

No result here certifies mounted anatomy, body/garment/prop contacts, strap
enclosure, stirrup/boot fit, ground clearance, gait, cloth bake, game-scale metal,
carrier frames or runtime selection. These need the riding animation review.
The future menu/config should persist each cosmetic axis independently and
must not change combat stats; no runtime, game files or Steam were touched.

Repeatable corrections from this round:

- Blender discards unused materials on save. Option-bank materials need fake
  users; all choices must be tested after reopening, not only in the build process.
- Construction-only views change visibility. Restore baseline visibility before
  every job, then apply the chosen option, or the next mounted view loses its rider.
- A saved blend is not necessarily self-contained. R11 still referenced 23
  external image datablocks. Hash their files and pack every file image in R12;
  verify zero unpacked images after reopening.
- Mesh materials do not define connected board geometry. Move the whole board
  component, including its differently shaded back, or a clearance edit tears it.
- A full-shield crossing count includes intended grip/handle contact. Report
  that separately from the board test; neither establishes grip enclosure.
- Compose only completed render sets. Require the render receipt and expected
  pair count; never silently accept a partial directory while rendering continues.

## Provenance

Reused private rider, original cross masks and horse/tack inputs from R11;
Jerusalem glyph from R10; original Cataphract shield from its prepared mesh library.
Human source: sheffrator, "Medieval mace, shield and helmet.", CC BY 4.0,
already recorded in `CREDITS.md` and `tools/release/third_party_models.json`.
The horse remains Kenchoo CC BY-NC-SA, tack Naminoff CC BY, and the purchased
rider's redistribution rights remain unresolved. This is not an all-CC0 or
release-cleared asset bank. No new download or image generation was used.

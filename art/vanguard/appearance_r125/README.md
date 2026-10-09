# Vanguard R125 appearance, movement candidate and source preservation

2026-10-09. **Review staged; not installed.** The actual installed Vanguard remains
ByzantineUnits 0.1.60/R124. The author liked the current model in-game but reported
missing painted shield/team color, excess blue steel and default running. These
reports supersede any implication that the whole unit was accepted.

## Review

- `review/all_painted_shields.png`: all 14 existing painted patterns on the current
  kite shield, preserving its leather grain, boss, straps, grip and geometry.
- `review/armor_and_team_review.png`: original versus reduced-blue steel and red,
  blue and green team previews. Palette previews approximate the game; live proof
  is still needed.
- `review/turnaround.png`: front/side/back, unchanged current approved stance.

The scale armor saturation is reduced to 0.4; helmet blue is moved 75% toward
the same-luminance grey. Existing normal/roughness/wear maps and material lighting
are retained. Team regions use neutral textures and the current 0.94 mask weight.
Emblems are fixed paint; shield leather and existing cloth regions take team color.
No hand, skeleton, mount, action, body or shield geometry was edited.

## Team-mask failure and correction

The historical R122 renderer, reused in R123, clears each mesh material collection
before inserting mask materials. Blender silently resets every polygon's
`material_index` to zero. On this kite, slot zero is the metal boss, not the
team-colored leather. Body material assignments are damaged too. The source team
flags were already present; the export destroyed their assignments.

`material_adapter.apply_mask()` replaces each slot in place once per unique mesh
datablock. `restore_mask()` also preserves indices. **Never clear the slots.**
For painted shields, the team's mask is computed in the 3D shader from one minus
the paint alpha; no sprite pixels are hand-painted or post-masked.

The same-pose pixel probe counted 1,449 team pixels with the failing exporter,
12,329 with preserved assignments and 7,980 with fixed emblems excluded. All 12
currently exported source scenes passed the geometry/rig/original UV/material
preservation and mask round-trip checks (`evidence/source_checks.json`). These
are saved-pose input checks, not new action approval or full-motion acceptance.
Failed mask and first Chi-Rho projection evidence remains under
`C:/CodexArtReviews/vanguard-r125/failures`; it was not silently overwritten.

## Reproduce from source

Blender 4.4; headless only, `--factory-startup` to bypass user's unrelated startup
add-on. Source scenes and their SHA-256 hashes are recorded in
`scene_inventory.json` and `evidence/source_checks.json`. All are retained at the
recorded D: paths. The R49 source supplies missing packed neutral images, pinned
by `art/vanguard/animation_review/approved_guard_thrust_r49/manifest.json`.

`artwork_manifest.json` uses repository-relative paths with SHA-256 pins. All
selected bitmap inputs are frozen in `artwork/`, including the author's original
Chi-Rho PNG. No dependency on the Downloads copy remains. `motif_geometry.json`
retains the original donor paint polygons/board projection and source hashes.
`extract_motifs.py` and `prepare_artwork.py` record how artwork was derived;
regenerating existing motifs is unnecessary for a new render.

From the repository root, render the same bounded review:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --factory-startup -b -t 2 --python-exit-code 1 --python art/vanguard/appearance_r125/render_review.py
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' art/vanguard/appearance_r125/compose_review.py
```

The review uses the current R105 approved equipped rest, original Hoplite sprite
lighting and fixed orthographic cameras. CUDA is required by this review script.
Outputs go to `C:/CodexArtReviews/vanguard-r125`; no live game files are written.
The 41.4 MB derived material library there is reproducible and does not duplicate
14 complete body scenes. The recipe plus source scenes and artwork are canonical.

For a production export, open each approved action source, call `install()` with
one frozen pattern and `set_pattern()` (needed for Chi-Rho's shader key), then
`set_team(None)` before the neutral render. Use `apply_mask()`/`restore_mask()` for
the mask render with Raw/None view transform. Preserve each existing action's
sample times, facing, slots, scale, shadow and equipment count. **Do not reuse the
historical destructive mask pass.** Full sprite export follows author 3D review
per `art/ART_PROCESS.md`; no approval is inferred from these checks.

All patterns still need atlas/variant wiring. The author's variant rule is a
random first pick, then random remaining options without repetition until every
option has appeared, restarting the pool afterward. Keep that independent from
equipment/ammunition states. No shield variant allocator is installed by R125.

## Movement candidate

The native Skirmisher carrier selects a running bank for ordinary movement,
even at the Vanguard's slower delay. The existing exact-ID balance profile targets
Crossbowman delay 2; native delay values decrease as speed increases.

`VanguardMovement.cs` selects walking when the live unit delay is at least the
live Crossbowman delay, sprinting when it is lower, preserving facing, phase and
sword/javelin kit. Missing banks and private nonmovement slots retain fallback.
It does not modify native physics, stock carrier stats or balance tables. Actual
Crossbowman pace and stat-editor integration remain game QA items.

`prepare_movement_candidate.py` creates a compile-only copy of the exact installed
0.1.60 source on C:, adding the helper and exact-ID API bridge in both sprite paths.
It refuses to proceed if the installed DLL changed. It does not install the DLL,
edit shared runtime sources or claim a new release version.

- 428,542 selector checks pass; baseline normal sprint fails the intended visual
  behavior, candidate normal walk passes. Attacks/Cheer/idles are unaffected.
- Candidate compiled with zero warnings/errors against current local game API.
- Compiled scope: 844 unrelated method bodies and 176 existing type layouts
  preserved. Only `UnitSprites.RemapChanged` and `SetBodySpriteHook` may change;
  added helper/bridge and two verified static-constructor lambda ordinal renames
  are explicit. Dependency references are unchanged.
- Official Script Extender currency checked read-only: local and latest 2.14.1.
  This is not a whole-install ABI or coexistence certification.

Run selector checks with `dotnet run --project
art/vanguard/appearance_r125/checks/Checks.csproj -c Release`. For compiled scope,
run `scope-check/Checks.csproj` with `GameDir` and arguments preserved baseline
DLL, candidate DLL, report path and game directory. Integration must rebase onto
the then-current committed release and use normal ABI/lock/receipt/rollback gates.

## Cleanup completed

Removed **3,888,937,526 bytes (3.89 GB / 3.62 GiB)**:

- 577 staging files, 2,430,605,416 bytes: each hash/size matched a retained copy and
  was rechecked immediately before deletion. 20 unmatched staging files stayed.
- 21 obsolete ignored `Vanguard_Actions.blend.bak.v1` through `.v21`,
  1,458,332,110 bytes. Main scene and latest `.bak.v22` retained with unchanged
  hashes. Repository reference search found no consumers of these backup paths.

Native PowerShell removed checked individual files; no recursive deletion was
used. Main/current scenes, all approved action-specific scenes, textures, render
recipes, review evidence, current build and rollback remain. Exact receipts and
retained source hashes are in `evidence/`. No further cleanup or game launch was
performed. Other chats' independent cleanup is not credited to this task.

## Next concrete steps

1. Author reviews the three appearance sheets; correct shaders if requested.
2. Rebase movement candidate onto the current release; reserve a release version.
3. Render/pack approved material changes with the corrected 3D mask across current
   actions, wire shield pattern allocation, validate complete production atlas.
4. Complete whole-install ABI and isolation checks, install while the game is
   closed with lock/rollback/receipt; author tests team colors and walking/sprint.
5. Current climb/throw/death exports and blocked digging remain separate unfinished
   work. This correction does not complete every Vanguard requirement.

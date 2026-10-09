# R11: repair the Lord cloak's open shoulder seam

State: PROPOSED; author review pending. U-LORD-02 and U-LORD-03 stay open.

Author report: “There's a hole in the cloak now, I hate to restart, because it
looks pretty good, but it's not functional”. This rejects the R10 cloak preview,
not the previously approved third-attack body/head motion. Historical R10 receipts
remain unchanged. R10 baseline was committed at d8b76d58.

## Contract and evidence

| Requirement | Check | Acceptance boundary |
|---|---|---|
| Close the visible opening | Matched original/candidate rear Cycles renders; actual shell ray test through the missing connection | Author must review the complete corrected clip |
| Preserve motion the author likes | Original cape and mantle base positions frozen at all 181 source samples; body/actions/rig semantic comparison | No new cloth solve or body animation |
| Preserve original equipment and texture inputs | Original meshes, UVs, materials, packed images and rest rig compared on reopening | New seam gets new geometry and UVs only |
| Make a connected garment | Shared hem/top vertices, two incident faces per joined edge, consistent winding, no nonmanifold edges | An overlapping floating patch is insufficient |
| No new bridge/body crossing | 361 half-frame base-surface tests | Does not establish continuous collision, full thick-shell clearance or self-contact |
| Keep this review separate | New external candidate; old source hash frozen | No game, sprites, export, install or desktop action |

Observed: background is visible beneath the rear shoulder drape at source frame
22 (native review frame 704). The fitted mantle and moving back cape are separate
surfaces. Their boundaries do not coincide. There is no sewn connecting geometry.
Root-cause confidence is high for this visible opening: the missing strip is
reproduced with unchanged shaders/camera, and connecting the actual boundaries
closes that same opening. This does not diagnose every earlier cloth problem.

The old contact gate measured cape/body intersections and preservation. It did
not measure garment continuity. Its passing result was insufficient to call the
cloak functional. This round adds topology and actual-shell aperture regression.

## Narrow correction

`build_join.py` retains the actual 34-vertex rear mantle hem and 33-vertex cape
top edge. A 65-triangle zipper joins them using shared vertices. Both original
surfaces and their UV/material assignments are replayed together. Original
mantle 3 mm and cape 2 mm thicknesses remain via a thickness vertex group.
Source objects remain intact, hidden only in the separate candidate.

The hanging panel still uses R10's native-cloth-derived motion, including its
explicit final 0.6-second loop correction. The mantle is fitted/skinned and
baked for this action. This is not a new live cloth simulation or an all-action
cloak. Both are sampled at 60 fps; between samples the combined replay is linear.
The shell's normals around the join can differ from the old separate shells.

## Preserved failed probes

- Inspection v1 tried to read boundary edges after Solidify closed the shell.
  It failed before a candidate existed. Correct inspection reads the base mesh.
- Sewn v1 incorrectly assumed three nearby centre vertices were coincident.
  The preflight rejected the weld. V2 retains all original vertices exactly;
  the largest centre offset is 0.428 mm. No tolerance was weakened.
- Audit v2 initially imported a nonexistent preservation module, then an empty
  launcher argument was rejected. Neither changed a scene. The actual helper is
  `compare_preservation`, and the launcher needs a nonempty mode.
- Sewn v2 filled the opening visually but oriented each new face independently.
  Eight shared bridge edges had inconsistent winding. V2 is preserved and not
  selected. V3 uses consistent zipper winding, with a strict topology gate.

Failed inputs/scripts/logs are retained locally beneath the R11 backup and the
existing ignored review-log folder. Original R10 source SHA256:
`f6420041b06fcb0e221ae0dedd7a33a2b93a2f1666f62f3c52a324bc0a295670`.

## Reproduction and review

Use `art/lord/animation_review/run_review.ps1` with the frozen R10 scene and
`build_join.py`; pass a fresh external output directory as Mode and a fresh Tag.
Never reuse an existing candidate directory. Reopen its saved scene with
`audit_join_strict.py` and a nonempty `audit` Mode. Inspect the actual JSON and
exit status; an output file alone is not a passing gate.

Use the unchanged R10 `render_cycles_clean.py` twice, with Mode `game_rear OUT`
and `quarter OUT`. These render all 181 samples through the atlas Cycles lights,
materials and team tint, at 16 samples with OpenImageDenoise. Keep a copy of the
candidate report beside `cycles_game_rear` and `cycles_quarter`, then use R10's
`package_cycles_action.py`, `encode_action.py`, `verify_action_transport.py` and
`check_transport_pixels.py`. The contact-page helper tiles all samples for review.

The selected hashes, checks and review coverage belong in `PROPOSED_REVIEW.json`.
Review is a single-agent self-audit, not independent review or author acceptance.
Rollback is the untouched R10 source. No installed version has changed.

Local dependency caveat: `compare_preservation.py` is an existing project helper
currently untracked, outside this session's ownership. Its snapshot is preserved
beside the selected scene as `compare_preservation_used.py`, SHA256
`623a86390b87fd41f494dd30ae9d4d33b37140a0ccf4247e47e0361ccaf7f3eb`.
To reproduce the numeric audit on a fresh clone, provide that unchanged helper
as `art/reference_workflow/checks/compare_preservation.py`, along with the frozen
external source/candidate assets. This round does not commit another chat's helper
or claim the whole art pipeline can be reconstructed from this commit alone.

## Technical results and self-audit

Selected scene: local R11 backup `sewn_v3/Lord_Right_Diagonal_Seam_R11.blend`.
SHA256 `45cdd4437288d5b2bf4f7d46d889dadbc04450a1780f5f587a7b7d5cc5468fca`.
Saved/reopened original geometry/UV/material/image/action/rest-rig comparison:
no changes to original assets. Body/weapon error: zero across 361 half frames.
Declared combined replay error: 0.181 micrometres. Minimum bridge triangle area:
4.710 square millimetres, positive throughout the sampled action.

The five matched poses have 82 rear rays that miss both original cloak sections;
all 82 hit the corrected garment. Shared join edges are sewn, nonmanifold edges
zero, inconsistent windings zero. New seam/body crossings are zero at all 361
half frames, both for its base surface and its actual 130 Solidify front/back
triangles. The latter excludes the two short sidewall edges and is not a full
unchanged-mantle or continuous-time clearance claim.

Self-audit by Sol (ChatGPT Codex), 2026-10-08:

| Finding | Severity / confidence | Resolution / remaining gap |
|---|---|---|
| Separate garment surfaces leave visible aperture | High / reproduced in saved baseline | Connected shared-vertex geometry; matched aperture regression passes |
| Existing body-contact check missed garment continuity | High / directly observed test scope | Added topology and actual-shell ray regression |
| Independently oriented patch faces produce reversed neighbours | Medium / topology measurement | V2 rejected; consistent V3 winding passes saved-scene check |
| Joined shell changes normals at seam | Low / expected | Review complete action and matched close-ups; author verdict pending |
| Only third attack is covered | Open scope boundary / certain | Keep all-action cloak and missing actions issues open |

Acceptance checks for the author: the opening stays closed through the windup,
strike and recovery; the repaired shoulder area looks like connected fabric;
the existing body action and cape motion remain acceptable. This is a review
candidate, not permission to render game sprites or promote all Lord actions.

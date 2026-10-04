# Border Rider R66 — smooth draw arm and recovery

Author request, 2026-10-03: “Yes, I think that will work! The arm drawing the
bow and arrow is doing some spastic movements, can you smooth out the animation?”
The shown R65 bow profile is accepted. This new right-arm action is pending
author review; nothing has been exported or installed.

## Contract and sources

One stationary shooting cycle, including retrieval, nocking, full draw, release
and return to rest. Change only the connected right shoulder/elbow/wrist chain
and its dependent arrow/nock targets. Preserve the accepted R63 left arm and
outward shield, whole-body/horse poses outside the right-arm subtree, original
fists/digit local poses, source mesh/UV/material data, R64 pointed arrowhead and
R65 bow/string recipe. The peak draw target remains within 1.10 micrometres of
the old target. Playback retains the original 39-entry table at 50 ms per entry.

The original shot is a local procedural action from `shoot_directions_r36.py`
and `build_actions.py`, not a human-authored animation donor. Installed UAL1/2
have no Bow/Ranged-name matches; KayKit's Ranged clips are candidates, not
auditioned mounted-bow donors. We preserve this existing action for a scoped
correction rather than replace it with an unrelated clip. The source assets and
adapter hashes are recorded in `review_receipt.json`; Quaternius supplies the
body/rig/fist, private warrior and recurve-bow sources retain their existing
provenance. No private model or source texture is included in this review commit.

Human reference: [World Archery Level 2 coaching manual](https://extranet.worldarchery.sport/documents/index.php/Coaches/Accreditation/Coaching_Levels/Coaching_Manual_Level2.pdf),
PDF pages 203–204 (Recurve Bow Shooting Form 16–17). The release/follow-through
photographs and coaching directions were inspected: continue the established
draw line, maintain the trunk and avoid abrupt collapse. This is an unmounted
modern technique reference, not a motion donor or proof of historically exact
mounted technique. Its PDF and locally rendered pages stay in ignored
`_reference/`; they are not redistributed with the mod.

## Correction

`inspect_draw_arm_r66.py` reproduces the rejected source measurements. Its
framewise right-arm search allowed sudden elbow-plane changes despite similar
hand locations: upper/lower/hand world rotations jumped up to 119.3/114.1/98.4
degrees per native step. The retrieval wrist folded 55.4 degrees by the actual
fist/forearm longitudinal axes. Recovery also returned to the quiver before
rest, introducing another unnecessary detour.

`draw_arm_r66.py` uses a small sequence of connected arm checkpoints and eased
short-arc quaternion interpolation in local joint space. It removes the sideways
retrieval checkpoint and returns directly from follow-through to rest. Retrieval
reuses the relaxed wrist; draw/release reuse the nocking wrist instead of the
independently rolled source wrist. A complete two-bone fit restores the actual
palm targets after wrist changes, using the source's measured elbow hinge plane.
Fingers and mesh coordinates are never posed or edited. The held arrow extracts
tip-down and turns continuously onto the bow's shooting axis; once nocked,
both arrow and string follow the actual right palm. The R65 fixed-length bow
solve then runs unchanged. This is a local deterministic motion edit, not a
general-purpose anatomy solver.

An initial native probe retained a sideways retrieval checkpoint; it was removed.
A first complete replay found the independently rolling arrow crossing the shield
at phase 8. The final replay fixes that join and has no sampled shield contacts.
Ignored probe files are superseded; use `review_receipt.json` and `_frames/` only.

## Reviewed and measured

All 32 native phases were rendered with production materials in Blender Cycles
OptiX from front, right, rear quarter and game-angle cameras (128 native PNGs).
All four phase sheets were inspected, including the retrieval neighborhood,
draw, release and the entire recovery. GIFs replay actual native frames; no
generated or blended raster inbetweens. These are four cameras on one relative
aim, not four different target headings or the full 8×8 aiming bank.

- Maximum world step is now 42.7/43.1/43.1 degrees for upper/lower/hand. During
  the pull, all three stay at or below 21.2 degrees per native step. Reduced
  steps support the smoothing claim; they do not by themselves prove good motion.
- Actual fist/forearm bend reaches 34.3 degrees during retrieval and 7.5 at full
  draw. This is not a clinical wrist-range certification.
- Source-calibrated elbow-plane error is zero at displayed precision. Connected
  limb-length error is below 0.80 micrometres. No independent hand translations.
- Protected body/left-arm/horse bone matrices differ by less than 0.96 micrometres
  in matrix elements (floating-point FK replay); original fist coordinate error
  stays below 2.47 micrometres. Six protected source/arm/horse/shield geometry
  fingerprints and existing node-material signatures are unchanged.
- Fixed-string length error stays below 0.029 micrometres. Full draw has zero
  outer reverse turn on both limbs and retains the accepted single-arc profile.
- All 32 shield-vs-bow/string/arrow/upper-garment/horse surface-pair checks are zero.
  This is sampled shield clearance, not a continuous full-body collision proof.

Still pending: author approval; independent relative-aim and moving-shot coverage;
mantle integration; sprite baking and installation. The current cycle remains
1.95 seconds; smoothing has not changed recruitment stats or firing cadence.

## Reproduce and integrate later

From the repository root on Windows, run headlessly:

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_draw_arm_r66.py `
  -Tag br_r66_review -TimeoutSec 900
```

Then run `compose_draw_arm_r66.py` with the bundled Python runtime (Pillow).
It verifies native frame hashes before making media. To consume the correction,
use `draw_arm_r66.setup()` and `apply(state, index, approved_R63_rows)`; `apply`
returns the corrected complete frame plus its checks and updates native display
geometry. Right-arm basis matrices are also recorded for each phase in the
receipt. Do not copy only the hand or old nock matrices into another action.
No native animated `.blend` or game atlas is claimed as a deliverable here.

# R63 — sabre using approved Cataphract mace actions

Author direction, 2026-10-08: “The Cataphract has good melee attacks with the
mace, we can use the same animations for the Saber.” Native Mameluke review
only. No sprites, runtime, installation or desktop/game launch.

Inputs:

- Original native guarded Mameluke R42 ruddy/gold scene, SHA-256
  `3b1bed2fff23489a4a84f8f170de594da59de4ed63fa76466a1e2cf4160a5dcc`.
- Author-approved Cataphract R55b full two-overhand action and R56e overhand +
  uppercut. Actual `melee.py` functions and `keys.json` are used, without
  executing the donor solver or writing its files. This is an author-approved
  locally AI-authored source, not a human-reference animation benchmark.
- Native guard inventory proves identical Cataphract/Mameluke right-arm setup
  and common bone rest matrices within 0.000001. Common baseline poses match
  except the Mameluke's deliberately refitted left shield arm. The R62 shooting
  assembly is a different simplified rig and is not the correct melee source.

`melee.py` extracts the original complete body, seat, horse clock, guarded arm
and interpolation functions using Python AST. It replays the original keys.
The original R19 shield-arm controls and all original finger bases remain.
R56's approved attack profile is applied only to its uppercut action; no new
limits or hand deformation are introduced.

The original sabre is drawn using the approved pre-stow world fitting recorded
in R42's manifest, expressed relative to the native right hand. Its original
blade mesh, curvature, scale and roll remain. The stowed-only blade mask is
disabled, not deleted. Bow and quiver remain stowed, lance hidden. R60's 60 mm
closer case placement is retained; the stowed bow moves with its case. R56's
under-saddle coverage is updated against the actual native standing horse.
Original horse panels use their native armature, never a gallop cloth cache
played on a standing horse.

Run from the shared repository, one owned headless Blender process at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Script C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r63/melee.py `
  -Tag codex_mameluke_r63_overhand_review -TimeoutSec 1800 `
  -ScriptArgs action=overhand,mode=review,views=right+front_right
```

Use `action=uppercut` for the second complete combination. Probe mode accepts
`frames=10+28+46+64` and optional `views=right+front_right+rear_right`. Review
mode checks every one of 72 native frames and renders every second frame;
playback lasts the original 1.8 seconds, with both recovery sections retained.

Actual native Cycles previews and saved scenes live in
`D:/CodexArt/shcde-mameluke-design/design_r63/`. Private licensed recurve-bow
geometry is injected for rendering and stripped before saving using the original
R38 scoped cleanup (the generic helper also targets unrelated inherited helmets).
An absent
private dependency fails the runner; it is not silently substituted.

Checks record bounded native right-arm failures, exact hand-relative grip,
unchanged original fingers and left controls, original limb lengths, finite
sabre geometry, and actual sabre surface intersections against rider armour,
helmet, shield, horse and barding. These are finite surface checks, not a
continuous-time containment proof or a universal anatomical certification.
All source meshes and original source scene hashes are protected.

`bake.py` captures the same complete procedural action, keys the native rider
controls/body/seat and horse, and preserves the sword's hand-relative fitting.
Only the appended coverage mesh receives sample shape keys; original geometry
and fingers do not. It writes a separate `Playable.blend`, reopens that actual
file and compares all 73 samples, including the repeated loop endpoint, against
the procedural source. Check `*_bake_receipt.json` for the actual verdict before
using those files. `Native.blend` is the unbaked fitting checkpoint, not a
playback-ready action. Licensed bow geometry remains render-time only.

`compose.py --action overhand` (or `uppercut`) creates a native side/front-quarter
GIF retaining the original 1.8-second timing and a labelled key-pose sheet.
It performs alpha compositing and layout, never repainting the unit.

Author review remains pending. Inspect complete multi-angle native actions
before sprite baking. Startup failures and narrow corrections are preserved
separately in `FAILURE_REVIEW.md`; no failed attempt is labelled approved.

The initial uppercut is a retained contact baseline: its knuckle guard crosses
the Mameluke's lamellar at frames 41/42. `fit_probe.py` locates the actual
intersecting saber faces and compares bounded rigid rolls; it does not pose the
arm or alter the weapon mesh. `clearance.py` builds separate R63b outputs with
the saber rolled -20 degrees about its existing grip/length axis for this
uppercut combination only. Overhand remains the original fitting. Source body,
fingers, wrist, keys, timing and native limits stay exactly the same. Check
`uppercut_review_checks_b.json` and the new native previews for the result;
never substitute the original contacting uppercut silently.

For the corrected complete native review use `clearance.py` with
`action=uppercut,mode=review,views=right+front_right`. Bake it using
`bake.py` with `action=uppercut,candidate=clearance`; assemble the untouched
native frames with `compose.py --action uppercut --candidate clearance`.
Its outputs are in `D:/CodexArt/shcde-mameluke-design/design_r63b/`.
`bake_original_overhand.py` preserves the exact script used for the first
verified overhand scene; the newer bake dispatcher retains that default path.

Final technical result: R63 overhand and corrected R63b uppercut each pass all
72 sampled native checks, with no recorded guarded-arm failure or checked saber
surface crossing. Both playable scenes are saved and actually reopened, then
compared against all 73 source samples (72-frame cycle plus repeated endpoint).
See `overhand_bake_receipt.json` and `uppercut_bake_receipt_b.json`; the originals
and contacting uppercut baseline remain separate historical evidence. Native
side/front-quarter complete loops and key-pose sheets were visually self-reviewed.
These two Mameluke combinations remain PROPOSED for author review, not approved
or deployed. Other loadouts/finishes/facings and runtime delivery remain open.

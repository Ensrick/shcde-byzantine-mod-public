# Icon Bearer R12: cloth response correction

Author report: "The banner and cloak seem a tad too resistant to motion".
R11 is frozen at commit 05fe28205ff24ce42bd0f6f9241458c2a8eb4155 and scene
54f4ddfd6061cd4c763017af6a93b5299cf755d5a4358d06602df0d7cec8f1c0.
It is a source preview; no game release or live failure is attributed to it.

Observed: the three banners deform only31–35mm RMS relative to their pole
through the previous9x delivery clock. Cape native air damping is10 throughout.
Hypothesis: globally slowed driving inputs and strong cape drag suppress the
visible inertial response. This is not established by a parameter name alone.

R12 preserves the original complete65-bone body/grasp/fastening path from the
protected R4 checkpoint. Delivery is simulated3x slower than original, early
recovery9x, and final recovery48x. Fast review inverts this map into the accepted
original phase timing; active85–121.75 has no added standing tail. Native cape
air is3 during delivery and smoothly rises to10 during recovery. Noiseless
cape Wind5 ramps up for delivery and fades out by source115. All three banners
get a fresh bake with their original sewn edges, soft.20 goals, actual weighted
pendants, air4, Wind65 and collisions; their driving speed changes.

| Requirement | Evidence / rejection condition |
|---|---|
| More natural fabric response | Same38 phases/cameras, before-after media and anchor-relative diagnostics; author verdict required |
| Controlled recovery without attack delay | Actual recovered pose121.75; original conservative settling guard retained, no tail in fast review |
| Body/grips/model/colors unchanged |181 mapped quarter-source matrices, saved equipped audit, protected32 meshes/rest/fingers |
| Native simulation only | Fresh isolated scene/caches, executed input recipe, actual sewn-pin/effective-input checks; no reuse/filter/blend |
| No unintended runtime changes | No export, install, game launch, desktop input or runtime edits |

Use headless Blender4.4 through the existing runner. Run retime_body.py, then
bake_cloth.py on its INPUT with --cape-air=3 --settle-drag --settle-cape-only
--cape-sleeve-colliders --cape-scabbard-collider --ground-collider. Old recipes
are hash-pinned and only narrowly transformed in this separate candidate.
Current output and complete review evidence will be recorded in CURRENT.json.

## R12 regression and R13 corrective trial

R12 (957a977d61ebd75abcb5bf8c1d17781291b5be67f8ede3de714a1a7b5a667521)
produces more cloth motion but fails the equipped-body gate:4 and18 triangle
crossings with the rendered tunic/body at native248/249. The actual contact
probe locates free cloth, not fully sewn neckline vertices. Original materials,
grips and other equipped surfaces pass. The complete R12 scene/caches remain on
the review drive; original checks and media are frozen under trial_r12/.

The inherited collection already contains an actual-body collider. Do not call
it a missing-body problem or assume its name proves correspondence. R13 adds a
fresh current-body mesh copy with culling and normal-based collision disabled,
only to its isolated cape collection. Original normal-based collision was
enabled; actual geometry/settings correspondence is checked after reopening.
The complete native cape is rebaked, while the independent R12 banner caches,
print and weighted pendants remain byte-exact. This is a hypothesis until the
same equipped-contact check succeeds on the saved candidate.

R13 fails again, including33 native-surface crossings at247.5 and38 at247.75.
The collider correspondence diagnosis finds0mm geometry difference between both
body colliders and the rendered current body at8 sampled poses. Their geometry
was neither missing nor stale. Changing normal-based collision did not cure it;
the diagnostic is frozen under trial_r13/ along with the RED contact sweep.

## R14 temporal sampling trial

R14 retains the livelier R12 physical driving motion, pins and force envelopes.
The cape is freshly simulated at60Hz, with native collision quality12 instead
of8. Every driver key and handle maps as new=1+2*(old-1), and the scene doubles
its FPS, preserving physical time and the original intended attack speed.
Independent R12 banners retain their original30Hz native coordinates verbatim
on absolute shape keys at equivalent physical times. Their weighted pendant
and conforming print actions are retimed together; no new banner filtering,
projection, forced recovery or cape/body reshaping is introduced. The duplicate
R13 body collider is discarded. This tests finer native sampling, including
between-frame clipping, not a claim that higher FPS is inherently a fix.

Reopen the saved scene and check the same physical failure neighborhood at
quarter-native intervals before running the full equipped contact sweep.
Render at all38 original phases with the same4 production cameras. Source
video uses actual native FPS; fast playback uses the original30Hz source clock.
No holding tail is appended, and the original settling guard is unchanged.

The saved-scene audit now rejects cape/body and cloth/helmet crossings explicitly;
the inherited checker computed these values but only blocked blade contacts.
Reviewing the endpoint or38 images alone misses the2 native-frame regression.
Keep the full integer contact sweep and inspect fractional poses near a failure.
No positive numerical result substitutes for complete visual author review.

## Reproduce and review this round

R14 was rejected: the finer60Hz cape still crosses the body (up to31 triangle
crossings in the original physical neighborhood), including integer native
frames. See `trial_r14/hotspot_audit.json`; its exact scene is
`c088a3539d9a782423a671b3c9481ec3b276d813ee375a4dfbc36c705a324bfd`.
Finer sampling did not make the faster cape driver safe. Do not continue increasing
FPS or collision quality without another diagnosis.

The unchanged slower R11 cape passes all49 quarter-native samples in the same
original source99..100.333 phase range (`baseline_hotspot_audit.json`). R15
therefore restores that exact body/cape clock and changes only native delivery
air damping10 ->7, smoothly returning to10 by source115. Original wind5,
mass, stiffness, collision settings, geometry,195 sewn targets and body checkpoint
remain intact. Independent livelier R12 banners are imported from R14's verbatim
frozen displays, with their weighted pendant/print actions mapped by original
source phase onto the R11 clock. Their coordinate data is not filtered or blended.
Original material/image IDs are reused, and a dependency guard rejects any appended
extra rig, character, parent/constraint or live cloth modifier. R15 replaces the
R14 sampling hypothesis; it still requires a saved contact and visual review.

The exact R12/R13/R14 executed recipes and complete native caches are retained
under their separate `D:/CodexArtReviews/icon_bearer_varangian_cut_response_r*`
folders. Each new bake refuses an existing output folder. Protected source
hashes are checked before copying; failed caches are never renamed as passing.
The source drive is this workstation's review-artifact store, not a game path.
Use another review root by consistently relocating the referenced source files
and verifying their pinned hashes before adjusting recipe locators.

R15's closer check finds10 draw-shell crossings, but its actual native cloth
surface has zero crossings at all8 inspected contact poses. Collider geometry
matches the current body exactly. The2mm centered Solidify shell extends inward
at those poses; a read-only49-quarter-pose test finds centered offset0 has10,
inward offset-1 has12 and outward offset+1 haszero (`draw_shell_diagnosis.json`).
R16 therefore keeps every R15 native cache position and the2mm thickness, and
places only that existing drawing shell outward from the native contact surface.
No coordinate filtering/projection, body reshaping or forced settling is used.
The whole action and equipment still require the unchanged contact gate.

R16's full equipped check clears the body, arms, helmet and blade but finds six
cape/scabbard triangle intersections at one native pose (frame503). A74-pose
thickness diagnostic shows they also exist in the native cloth, so reducing
draw thickness cannot fix them. The actual scabbard collider matches the model
within0.00019mm across25 quarter-frame poses. Contact vertices are neither sewn
nor excluded from collision. R17 therefore changes only that collider's native
outer clearance from3mm to8mm, and native cloth collision iterations8 to16.
It rebakes the cape, retains the2mm outward shell, and preserves the independent
banner result. It does not move or reshape the body, sword or sheath. R16's
failed receipts/checks remain in `trial_r16/` and its separate source folder.

For the current proposal, run `bake_cape_r17.py` through `art/varangian/gear/run_blender.ps1` and wait for
its successful completion. On its saved `*_LOCAL.blend`, run these owned scripts
sequentially through the same headless runner:

1. R17 writes its original-clock body/cape receipts here after successful
   completion. `normalize_receipt.py` is for historical R14 only; do not run
   its60Hz metadata correction on R17's unchanged30Hz source clock.
2. `check_hotspot.py`: require the original failure neighborhood clear before
   proceeding. `check_equipment_hotspot.py`: require the25-pose scabbard
   neighborhood clear. `audit.py`: complete equipped integer contacts, quarter-frame
   original rig/grip/finger/rest checks, explicit cape/body and helmet gates.
3. `audit_native_inputs.py`: all cache hashes/headers, verbatim native keys,
   sewn pins/effective cape input envelope, protected materials/images/body.
   `verify_banner_timing.py`: actual banner/print geometry and pendant matrices
   at equivalent original source phases. `inspect_response.py`: anchor-relative fabric
   motion. `measure_settle.py --folder=...`: original actual recovery guard.
4. `render.py --out=.../frames --step=9 --settle=0`: all38 phases,4 production
   cameras. Repeat with `--banner-close --out=.../banner_close` for the banner.
5. `package.py --frames=.../frames --out=.../media --baseline=...r11/frames`;
   `package_banner.py --candidate=.../banner_close --baseline=...r12/baseline_banner_close
   --out=.../media`. The baseline close folder contains verified R11 pixels.
6. Inspect every full action sheet, delivery neighborhood and actual recovery
   join. Record what was viewed and what remains author review. Then
   `finalize_review.py`, `record_review.py --dry-run`, and the scoped row commit.

No source-case scripts install assets. The native source video is a
diagnostic; the intended-speed GIF/video and future sprite exporter invert the
source phase map exactly once. Do not divide all frames by one global factor:
the clock is piecewise. Historical R14 uses doubled native frame units at60Hz;
current R17 restores R11's30Hz cape/body clock and independently aligns the
R12 banner results by source phase. The failed R14 sampling trial is preserved,
not the current route to reproduce.

Diagnostic rule for this correction: do not substitute a narrower contact
selector, larger acceptance threshold or shorter preview for a failing result.
Separate native cloth from the drawing shell first, confirm actual collider
geometry and pin/exclusion weights, then change the underlying native input.
All rejected source folders remain intact. `run_checks.ps1 -Blend <saved scene>`
runs the source checks in order and stops on failure; it neither renders nor
installs. The original settling guard is recorded independently and stays open
if red. Numerical contact checks and a complete visual review are both required.

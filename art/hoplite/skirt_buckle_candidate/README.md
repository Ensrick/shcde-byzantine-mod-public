# Skirt strip removal and narrower buckle - 2026-10-01

Author requests removal of the fake armor strip beneath the skirt, a less wide
buckle, and an uninterrupted buckle above the skirt break. Appearance verdict
pending. Original torso, shoulder covers and previous motion approvals retained.

Frozen source: `../shoulder_cover_candidate/hoplite_shoulder_cover.blend`,
commit `dee7f64`. Exact SHA is in `edit_contract.json` and `manifest.json`.
Removed `Byzantine_Mail_Front_Slit_Liner` (24 vertices / 14 faces). This separate
panel extended in front of the buckle as well as below the skirt; removing it
resolves the visible dark division through the frame without altering the actual
skirt split. Narrowed all 88 buckle vertices by 25% about its existing center:
104 to 78 mm. Rounded frame/pin, topology, height/depth, placement, material and
skin weights preserved; no replacement armor strip or added belt.

Fresh reopened-file audit checks all other meshes and rig pose exactly, remaining
object transforms/parents, modifiers, UVs, face assignments, rig rest bones,
material node inputs/links and packed texture hashes. Buckle X transform error
below 1e-7 m; Y/Z exact. Existing action file hashes match. Deleting the panel
also drops its now-unused `mail` material from saved-file users; helmet mail
geometry and materials stay unchanged. No animation edit or atlas/install.

Review: `../review/skirt_buckle_2026-10-01/`. Atlas-path Cycles stills from four
angles, same-pose before/after waist and skirt details, and fully equipped close
and game-camera runs, each all 16 phases / 900 ms. Sleeve recipe, metal helmet,
saved black beard and red team tint retained. Encoded frames inspected. The
waist frame reads continuously in this coverage; this is not an all-motion or
continuous collision guarantee. New appearance awaits the author's verdict.

Headless Blender 4.4, two threads, BelowNormal. Build from frozen source using
`build.py`; reopen candidate with `audit.py`. `render.ps1` modes selection/fit/
run/game and `package.py` reproduce the review. Source, recipe, action, frame and
output hashes are recorded. Selection diagnostic identifies both actual objects
before editing. The prior shoulder-fitting audit remains historical and is not
rerun or widened into a new clearance claim here.

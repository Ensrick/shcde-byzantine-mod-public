# Border Rider R11: shaped saddle and matching blanket

Author: "Can you round and shape the saddle better? color that blanket beneath
the saddle the same as pattern as is on his pants".

Preservation baseline: R10 (`93c408d`), with R9 sleeves, R8 wrist/grip, R6
right arm and matte armor, original Warrior maps, fitted R5 quiver and shared
horse. The legacy left case remains retired. No rider pose or source body mesh
change is part of this round; source scenes stay untouched.

`saddle_r11.py::rebuild` identifies disconnected tack components and requires
eight old blanket boxes and five leather saddle boxes (seat, front/rear bows,
two flaps). It replaces those with a continuous curved cloth shell, a rounded
seat plan with a shallow dish, rounded raised front/rear bows and shaped leather
flaps. It keeps the same central seat height and tack object/bone mount. Original
stirrup irons and straps retain exact vertex coordinates and material slots.

The blanket copies the **existing Warrior_Trousers shader** and samples an
interior green/gold lattice UV patch from the original color, normal and RMAO
maps. It adds no generated or painted image. Mirrored repeats keep the sampled
patch bounded; the original trousers' UVs and material graph are unchanged.
The saddle receives a separate matte brown leather shader with subtle procedural
surface grain. Other materials are preserved.

The replacement mesh has an integer face attribute `R11_role`:
0 preserved stirrups/straps, 1 blanket, 2 seat, 3 front bow, 4 rear bow,
5 left flap, 6 right flap. Each selection must be nonempty. These roles make
later local edits possible without guessing which vertices belong to what.
Rebuild from R10 once; do not apply it twice or rebuild an already-edited tack.

Rider source geometry and animation remain fixed. The existing skirt drape may
respond to the replacement tack; that is a contact response, not a new authored
animation. Review several static angles before rendering the whole idle.
Sampled tack/outfit and tack/horse triangle counts are recorded separately from
visual review; they cannot certify continuous clearance, fit or biomechanics.
Shooting and gaits on the revised tack still need their own action reviews.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/saddle_r11.py -Tag border_saddle_r11_proof
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/saddle_r11.py -ScriptArgs loop -Tag border_saddle_r11_loop
python art/border_rider/candidates/shared_mount/compose_saddle_r11.py
```

Outputs: `art/border_rider/review/saddle_r11/`. Author review pending.
No sprite export or game installation.

## Fit refinement

The first circular-barrel cloth candidate retained contact with the actual
horse body. The blanket now fits outward to the rest horse's nearest surface.
`R11_cloth_side` labels its inner/outer vertices separately: minimum offsets are
5 mm inside-facing and 23 mm outside-facing. Both surfaces must not be projected
to the same clearance, which would collapse the pad thickness. The measured
largest rest-fit displacement is recorded rather than assumed negligible.
Seat height, leather components and preserved stirrup vertices are not moved
by this blanket fit.

The contact report separates every `R11_role`. Contacts under the seated rider
and in the horse/seat interface are not blanket-wide clearance approval. Review
the exposed cloth and saddle silhouette in the close-ups; hidden interfaces
and each future gait still need fit review. Original rider material graphs and
all source file hashes are verified after the run.

## Current result and limits

Matched before/after views and all 32 idle phases were rendered from two cameras.
The 56 original stirrup/strap vertices are exact and the central seat top remains
1.424407 m. All rider material graphs and frozen source hashes match; original
map hashes are checked again by the package compositor. Four close-up angles,
the whole rider and phase keyframes were inspected before delivery. Playback
retains the 71-entry/150-ms carrier table (10.65 seconds).

The fitted blanket moved 324 vertices, at most 121.2 mm, demonstrating how far
the circular placeholder differed from this horse. Contact counts are **not a
full-fit pass**: maxima by role remain 87 blanket/horse and 108 seat/horse pairs;
the front/rear bows and flaps have zero horse pairs. Outfit contacts include
blanket 537, seat 240, each flap 101, and preserved straps/stirrups 142 maxima.
These counts sum across sampled triangle intersections, not penetration volumes;
roles have different triangulation, and per-role maxima are not simultaneous.
The seated/covered interfaces remain for future fit refinement. Do not describe
these previews as a collision-free or game-ready saddle. Author review pending.

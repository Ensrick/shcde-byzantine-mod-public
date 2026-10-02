# Sentinel shield additions and reductions R12

Requests, 2026-10-02:
1. "I like them all" — all six R11 designs accepted, none excluded.
2. Add ring of diamonds from Downloads/Screenshot 2026-10-02 133101.png.
3. "make the cross and the disks smaller" — reduce design 5 bar thickness and
   discs to 75%; arms retain full reach per the subsequent intersecting ring request.
4. "make the moon and star smaller with a white ring around the border" —
   reduce design 3 motifs uniformly to 75%; replace dark blue ring with white.

5. Subsequent request: gold rings on both crosses, matching and intersecting
   with the arms, as in Downloads/images5.jpg.

The 75% factors and 24 evenly spaced diamonds are local review choices,
not author-approved measurements. Reference is partially obscured: reconstruct
pale gold radial diamonds only, preserving the accepted steel rim/team field.
Do not import the depicted portrait or change unit pose/gear.

Source assembly: ../no_boss_r10/Sentinel_No_Boss_R10.blend SHA256
78a6e4b95642d48ae519bd94e1667a0b503f2214ea8491e45a622698ab0d4044.
Source motifs: exact native-vector JSON from accepted R11. The R11 selection
proof verified 178 paint faces and 122 front vertices; R12 probe rechecks them.
Allowed: paint artwork and a dedicated planar pattern UV/shader copied from R10.
Protect board/cap/rim/grip/mount, original UVs, all other materials, rig/actions,
source stance/fingers and team face flags. No Hoplite source changes.

Builds/renders are isolated headless Blender processes; two CPU threads,
BelowNormal, Cycles OptiX atlas lighting. `run.ps1 probe.py`, then `build.py -Extra
<key>` and `review.py -Extra @(<key>,<red|blue>)`. `audit.py` compares all four
saved clean variants with R10. Dressing is applied in memory only. Python
`prepare.py` rebuilds native artwork; `compose.py` makes review sheets and registry.
Static color/layout review only; no sprite export, installation or runtime selection.

Implemented lesson: shrinking an entire motif preserves disc/cross relationships
and symbol aspect; border rings need separate radius controls so shrinking the
center does not pull the border away from the rim. Approval records preserve R11
accepted versions while revised designs 3/4/5 and new design 7 await review.
The new ring request replaces the initial proposed whole-cross shrink with
thinner full-reach bars; the reference requires arms connected to the border.
The discs and Bs use the same equal-gap center calculation as R11, with the
new ring's inner circle as the boundary. Glyph shapes and directions are retained.

`native.py` produces one game-camera/size still per variant/color, for proof only.
`compose.py` freezes hashes and constructs all seven current options, reusing
unchanged approved R11 1/2/6. `finalize.py` records the six R11 approvals separately
from frozen pre-approval manifests and updates CURRENT_REVIEW. Changed layouts
await review. Later approval does not alter historical render-input hashes.

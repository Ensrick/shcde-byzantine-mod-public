# Unified Cloth R4

Author verdict, 2026-10-05: "That's good." The shown R4 starting-ready
appearance is now 3D-APPROVED against commit 1f32c3b0 and the reviewed media
hashes in ../APPROVALS.md. The PROPOSED history below records its build evidence;
full-action export, installation and live acceptance are still pending.

PROPOSED, 2026-10-05. Author: "Fix both" (black too grey and tabard/cape/mantle
mismatch), and show the untouched original in the bottom row for comparison.
Baseline is the frozen R1 starting-ready scene in the existing sources receipt;
R3 matching an exported PNG did not establish agreement with the author's game.

Audit: all three materials already share the donor base-colour, normal,
roughness and metallic atlases. Cape/mantle use a tabard UV patch, but their
specular is 0.12 versus Body 0.5, and normal strength 0.35 versus Body 1.0.
The prior neutral preview also compressed diffuse variation into near-flat grey.
These measured differences are not evidence of an HDR fault.

material.py preserves the donor diffuse cloth variation, using the same neutral
cloth texture and masked reflectance response for all three sections. Cape and
mantle normal strength now matches the torso, with their explicit cloth UV layer.
Original cross overlays and non-cloth texture texels remain protected. Native
palette RGB is unchanged. Black uses a darker cloth-dye base (0.13 sRGB neutral
versus 0.26 for coloured teams); both variants share the same donor texture,
roughness, normal strength and cloth reflectance. This is a material variant,
not a replacement RGB value for native black. Matching the original PNG alone
was rejected, so this deeper-black result is a new visual candidate, not an
assertion that the author's display has been measured or reproduced.

Render via team_colour_r1/render.py with receipt, fresh scratch output, ready,
and material.py as the optional fourth argument. No source file is overwritten;
the derived material-candidate.blend retains the frozen motion and baked cloth.
Coverage: starting ready pose, eight native facings and three matched close
before/after Cycles views. All-action export and installation remain deferred.
The original installed mask has zero red (no team tint), so there is no measured
extra native black tint to blame for the author's display comparison.

The original bottom row uses the frozen raw R1 render without recolouring.
The installed atlas's first eight ready cells are compared byte-exactly to their
finished originals, with the installed native mask checked for zero tint red.
The close sheet includes original, deep black and red with the same cameras.
Do not infer colour agreement from an unmatched background, crop or display.
Keep source-PNG equivalence, shader equivalence and live appearance acceptance
as separate checks. Dark red has lower luminance than the native grey-black
multiplier; shared RGB parameters alone cannot establish the desired black dye.

## Verified Coverage

64 native colour/facing outputs, eight untouched original comparisons, and
nine close views (red, black and original from front, three-quarter and rear)
were visually inspected. All 64 tint outputs retain their neutral render's
alpha and zero-mask RGB exactly; all sixteen neutral silhouettes match the
original alpha exactly. Black cloth median is 14-19 encoded RGB versus the
original's 23-28 across the eight views. These are measurements of the proposed
render, not acceptance or a measurement of the author's display.

Both saved material candidates use the same recipe and original source hash.
After restoring the common export root to its unrotated reference frame, their
rig pose matrices match exactly (max delta 0); visible mesh vertex/polygon counts
are unchanged. Checking an intentionally rotated facing against an unrotated
pose is not a valid preservation test. Non-cloth diffuse texels are unchanged.
All original ready scenes/PNGs and installed original files remain unchanged.

Current review files in Downloads: Hospitaller_Unified_Cloth_Teams_Original_R4.png
and its _Close.png companion. Candidate blend files and hashed render receipts
are in the fresh scratch output directories. No full-animation atlas was built
or installed. Production integration must support the two cloth-dye texture
variants using the actual remapped renderer colour, not hardcoded player IDs.

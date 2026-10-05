# Templar Appearance R1

PROPOSED private review, 2026-10-05. R4 Hospitaller appearance is approved against
commit 1f32c3b07536adb8411968354b5f4021449a12e1 and its exact reviewed sheets.
See DESIGN.md for the author's decision and new scope.

The unchanged frozen starting-ready source SHA256 is
575d2e49b81e4a36a84ec2a8283eccf17b67831fda8e93b3c40fb5d2a233b2c3.
Use the existing R1 sources.json receipt as the input argument; no absolute
author paths or purchased textures are stored in tracked source.

material.py restores the embedded Templar_Base_color.png white cloth in the
named garment UV region only, retaining donor normal/roughness/metallic maps.
The original atlas's red cross has UV padding stretching its left arm. Recover
the undistorted right half and reflect it to make a square print; keep its
flared donor shape, not the Hospitaller eight-point cross. Remove the original
red printed texels under the new print, then replace the existing fabric-bound
chest and mantle glyph images. No image generator or new mesh is involved.
The approved print mapping, UV layers, geometry and animation remain unchanged.

Both crosses use a neutral light pigment with a cross-only native team mask.
The white tabard, mantle and cape remain untinted. Cloth-only specular is 0.16,
normal strength 1 with explicit cape/mantle Tabard cloth UV, as in R4. Original
non-cloth diffuse texels remain byte-equivalent in the source pixel arrays.
Native palette RGB, including black, is unchanged. The cross responds to light
before the native shader multiplier; its RGB is not a flat UI swatch.

Run team_colour_r1/render.py with sources receipt, fresh output directory,
ready and this material.py as optional recipe. The renderer's new optional
team_signal hook replaces garment tint with print tint; its black mask world
and zero mask dithering prevent nonzero bytes on untinted regions. Both options
are opt-in, so default and R4 mask behaviour remain unchanged. The render-a/b
experiments are preserved but superseded by render-c. Their nominally black
mask pixels contained occasional value 1 from 8-bit dithering, not a measured
large garment-colour leak. The final rear-cape red mask is exactly zero. Never
count transparent RGB background pixels as visible emblem coverage.

compose.py takes candidate ready folder, R4 colour ready folder, R4 black ready
folder, native-palette.json, untouched original ready folder, and output PNG.
It shows all eight teams/eight facings, approved red/black Hospitaller comparisons
and the untouched original bottom row. The close sheet shows Templar red/blue/
black and approved red Hospitaller with matched front/three-quarter/rear cameras.
All use fixed native Cycles lighting, Standard view, no denoise and frozen cloth.

Actual checks: all 64 tinted proofs preserve source alpha and all zero-mask RGB;
eight Templar silhouettes match R4/original exactly; pose matrix delta 0;
original visible geometry counts retained; original source SHA unchanged.
Coverage is one starting-ready frame, eight facings and three close angles.
It does not establish all-animation print deformation or in-game acceptance.
The source's unused rigid-body dependency warnings are inherited; no live Cloth
modifier renders, no simulation is rerun and no source blend is overwritten.

Keep private media in scratch and Downloads. The military-orders CREDITS.md
currently marks the purchased Crusader donor licence UNVERIFIED, local only.
This round acquires/redistributes no third-party asset. Do not publish source
meshes, derived textures or a tester package until provenance is completed.

Runtime candidate 0.1.4 adds a guarded Options Player menu and external preference;
it is not installed and no complete Templar sprite bank exists yet. Build and
offline checks are separate from author appearance approval and live-menu QA.
After approval, freeze/review complete action banks and extend the receipted
installer to include them before installation. Existing 0.1.3 remains untouched.

Offline runtime results: build 0 warnings/errors, 24,584 assertions on net8
including the real original atlas and voice manifests, 24,588 on net481 with
an additional isolated BepInEx enum-config save/reload test. All 70 files in
the installed 0.1.3 receipt retain their recorded hashes. Installer syntax
was parsed, not executed. These are not observations of the new native menu.

R4 optional-hook-off regression: all 16 native beauty/mask PNGs and six other
close before/mask PNGs are pixel-exact. The three close after PNGs have seven
individual RGB-channel differences of one encoded byte total, with exact alpha.
Record those small differences rather than calling all 25 outputs byte-exact;
their cause was not isolated. R4 recipe/source hashes and material parameters
match the approved receipts. regression.py retains per-file comparisons.

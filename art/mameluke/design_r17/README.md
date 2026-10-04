# Mameluke R17 — woven Arabic pattern on padded team cloth

Author request, 2026-10-04: use the latest Downloads Arabic textile on the
padded fabric, add AI-generated cloth texture and a matte rough material map,
and make its colors shades of team color.

Freeze the R16 corrected fist / original downloaded round-shield candidate.
This pass changes one copied material and adds a named FACE attribute on the
existing armor mesh. It does not change coordinates, topology, UVs, weights,
rest bones, poses, equipment attachments, visibility or any other material.
The R15 gold-binding node graph remains intact behind the new cloth branch.

## Bitmap source and physical finish

The user reference is the latest geometric diamond-and-border textile WEBP
in Downloads, not the older floral pattern. Its path/hash and the built-in
image-generation tool provenance are in `generation_receipt.json`. No
downloaded 3D equipment/maps were sent to image generation. An initial
AI pattern interpretation is retained as a discarded exploration, not
used by the final shader. `generation_prompt.txt` records that initial
prompt; **`weave_prompt.txt` is the final texture-generation prompt**.

`textures/arabic_textile_reference.png` is a pixel-identical PNG conversion
of the author's WEBP. The shader samples the textile region and excludes
the image's footer through its UV lookup; the original image is preserved.
This is the actual geometric pattern on the garment, not an AI redrawing.

`textures/woven_cloth_overlay.png` is the selected built-in image-tool
output, copied into this project: a 1254 × 1254 neutral plain woven cloth
detail tile. It has no ornament. It adds only yarn grain, bump and roughness
over the user's pattern. This is a texture asset, not a generated replacement
for the 3D character or its review images.

`textures/arabic_woven_pattern_roughness.png` is a physical data map derived
in Blender from the AI yarn values: `clamp(.94 - .12*luminance, .80, .94)`.
Use **Non-Color** for this roughness image, **sRGB** for pattern/overlay. Actual
map range is recorded in `manifest.json`. Cloth has zero metal/clearcoat,
low specular IOR level (.22), restrained sheen (.06), and 0.3 mm yarn relief
at strength .18 over the retained original quilted normal. Both maps are
packed into the saved scene, together with the pattern image, and are also
available as ordinary PNG files.

## Exact 3D selection and team color

`probe.py` identifies original connected mesh components and their UVs.
`Mameluke_Padded_Fabric_R17` tags the padded collar, upper sleeves and elbow
cuffs (components 5/7/8/9/10), and torso components 0/1. Torso changes are
restricted to the lower padded hem (`source UV v < .645`). The original
metal map (`< .35`) further excludes steel, and the R15 gold-binding mask
is explicitly subtracted so original gold never becomes cloth. Tagging yields 966 eligible
UV faces before the per-pixel metal exclusion. All pants, boots, metal
shoulders, gold bindings, sash, horse equipment and shield are excluded.

The new shader's `SHCDE_Team_Color` RGB control tints every motif shade;
there is no fixed white ornament. Pattern grayscale values remap from .02–.80
to .32–1.05, multiply a subtle .88–1.08 weave factor and then the team color.
Native source UVs stay unchanged; separate lookup nodes use UV × 2 for
the pattern and UV × 8 for yarn detail. The existing source
quilt normal remains in the cloth branch and all source gold/metal links
remain in the original branch. Original atlas images are not painted over.

For a later sprite exporter, use **`Verified padded fabric mask R17`** as
the per-pixel team mask. The full material contains both cloth and metal:
never mark the entire material/team_colour flag as a uniform team area.
The named FACE attribute is an anatomical gate, not a complete pixel mask.
Combine it with the torso UV restriction and original nonmetal mask, as this
shader does. No sprite renderer or installed unit is modified in this pass.

## Reproduce and review

Run from the private worktree with headless Blender only:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r17/probe.py -Tag mameluke_r17_sources
python art/mameluke/design_r17/prepare_reference.py
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r17/build.py -Tag mameluke_r17_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r17/verify.py -Tag mameluke_r17_check
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r17/render.py -Tag mameluke_r17_review
python art/mameluke/design_r17/compose.py
python art/mameluke/design_r17/provenance.py
python art/mameluke/design_r17/backup.py
```

The render uses actual Cycles / production hoplite-b lighting and matched
camera settings for before/after, front/quarter/side/back, full mount,
cloth detail, shader-selection diagnostic and red/blue team-color proof.
Temporary diagnostic/tint changes are never saved back into the candidate.
Composites add only neutral review backgrounds/labels, not painted art.

`verify.py` independently reopens source and candidate, compares all 113
original mesh/UV/weight fingerprints, both poses/rest rigs, visibility,
transforms and unrelated material graphs, and checks that the inherited
metal/gold shader nodes and internal links remain exact. These checks
establish preservation, not visual approval. Author review remains pending.
This is a static material candidate; full actions and game export are later.

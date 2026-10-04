# Mameluke R20 — patterned trousers

Author request: use the latest image in Downloads on the trousers, with the
same white, yellow and team-color treatment as the torso. Source pose is
the frozen R19 natural-left-elbow candidate; no joint change is allowed.

`arabian-fabrics-001.webp` (802×999, Downloads time 2026-10-04 16:52:49)
is the reference. `prepare_texture.py` converts it to a pixel-identical RGB PNG
for Blender; full source/converted hashes are in `texture_source.json`. It is
the actual supplied ornament, not an AI-generated redraw. The shader samples
the upper repeating field; the whole supplied reference remains packed.

The existing torso mesh contains both trouser legs. Original connected
components 36 (left) and 38 (right) from the protected R17 component inventory
are explicitly tagged with `Mameluke_Trouser_Regions_R20`. There are 562 and
441 trouser faces, respectively, and 5,894 excluded faces. Their source
dominant bones include the appropriate thigh/calf. No boots, bracers, helmet,
horse, sash, sleeves or chest plates acquire this pattern.

The original UV islands are normalized separately for each leg in the shader
and share the same pattern scale. Geometry, weights, UVs and custom normals
are not changed. Only the face tag is added and the copied torso-material
slot replaced. The copied shader wraps the entire original R18 surface
branch, preserving its internal nodes/links and original cloth/gold masks.

White motifs become warm ivory `(0.72,0.68,0.58)` and yellow motifs become
muted yellow `(0.52,0.33,0.07)` in linear RGB, matching R18. Color-ratio masks
have smooth edges. Red, green and dark ornament areas become brighter/darker
shades of `SHCDE_Team_Color`; green is explicitly excluded from the yellow
class. The R17 woven overlay, Non-Color matte roughness map and original
textile normal are reused with a 0.3 mm yarn bump. Trousers have metallic=0,
coat=0 and the same cloth sheen/specular settings as the torso.

**Sprite export mask changes:** use `Verified torso and trousers team mask R20`,
the maximum of the original R18 team mask and the new trouser team coverage.
It excludes fixed ivory/yellow accents on both garments. Do not blanket-mask
the whole combined armor/cloth material or all trouser pixels. It remains a
3D material mask, not manually painted sprites.

## Repeat and inspect

Use the bundled Python for `prepare_texture.py`, then run these headlessly
from this repository, one Blender process at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r20/build.py -Tag mameluke_r20_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r20/verify.py -Tag mameluke_r20_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r20/render.py -Tag mameluke_r20_render
```

`verify.py` reopens source and candidate and checks original mesh, UV, weight,
normal, rig pose/rest, object visibility/transform and material state. Only
the explicit trouser face tag and copied material/added shader are allowed.
It validates the unchanged native R19 left-arm constraints. The R19 fist,
elbow and static torso-clearance results remain scoped to that checkpoint;
this material-only change does not constitute animation approval.

Reopened checks passed: 113 original mesh/UV/weight/custom-normal fingerprints,
both rigs' poses/rests, 126 object transforms, visibility and 85 original
material graphs (the replaced slot's graph retained in its copy). All 184
inherited shader nodes and 254 non-output links remain exact. The only added
mesh attribute is the explicit 1,003-face trouser tag; source quilt/normal,
appearance attributes and R19 native constraints are intact.

`render.py` uses actual Cycles materials and production hoplite-b lights for
red/blue mounted views, front/side, trouser detail and anatomical coverage.
The rejected wooden shield is hidden only in these unsaved review scenes.
`compose.py` makes review sheets with Pillow without altering the 3D asset.

Static appearance awaiting author review. The Seljuk/Turk shield remains
unidentified; no replacement, action authoring, sprites or game deployment.
The saved R19 model and verified Downloads archive remain the rollback.
